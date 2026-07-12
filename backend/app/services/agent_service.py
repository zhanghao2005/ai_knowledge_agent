"""Agent 配置业务逻辑层。"""
import logging
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.core.config import settings
from app.core.exceptions import ForbiddenException, NotFoundException, ValidationException
from app.core.permissions import Role
from app.models.db.agent import AgentConfig

logger = logging.getLogger(__name__)


class AgentService:
    """Agent 配置管理服务 — 部门级数据隔离"""

    def __init__(self, db: AsyncSession, current_user: CurrentUser | None = None):
        self.db = db
        self.user = current_user

    @property
    def _is_admin(self) -> bool:
        return self.user is not None and self.user.role == Role.ADMIN.value

    async def create(self, data: dict) -> AgentConfig:
        existing = await self.db.execute(
            select(AgentConfig).where(AgentConfig.name == data["name"])
        )
        if existing.scalar():
            raise ValidationException(message=f"Agent 名称已存在: {data['name']}")

        agent = AgentConfig(
            **data,
            user_id=self.user.id if self.user and self.user.is_authenticated else None,
            department_id=None if self._is_admin else (
                self.user.department_id if self.user and self.user.is_authenticated else None
            ),
        )
        self.db.add(agent)
        await self.db.commit()
        await self.db.refresh(agent)
        logger.info("Agent 已创建 | id=%s | name=%s | dept=%s", agent.id, agent.name, agent.department_id)
        return agent

    async def list_all(self) -> list[AgentConfig]:
        stmt = select(AgentConfig).order_by(AgentConfig.updated_at.desc())
        if self.user and self.user.is_authenticated and settings.MULTI_TENANT_ENABLED:
            if self._is_admin:
                # admin 可查看所有 Agent（与 KnowledgeBaseService 行为一致）
                pass
            elif self.user.department_id:
                stmt = stmt.where(or_(
                    AgentConfig.department_id == self.user.department_id,
                    AgentConfig.department_id.is_(None),
                ))
            else:
                stmt = stmt.where(AgentConfig.department_id.is_(None))
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, agent_id: UUID) -> AgentConfig:
        agent = await self.db.get(AgentConfig, agent_id)
        if agent is None:
            raise NotFoundException(message=f"Agent 不存在: {agent_id}")
        self._check_ownership(agent)
        return agent

    async def get_by_name(self, name: str) -> AgentConfig:
        result = await self.db.execute(
            select(AgentConfig).where(AgentConfig.name == name)
        )
        agent = result.scalar()
        if agent is None:
            raise NotFoundException(message=f"Agent 不存在: {name}")
        self._check_ownership(agent)
        return agent

    async def update(self, agent_id: UUID, data: dict) -> AgentConfig:
        agent = await self.get_by_id(agent_id)
        for key, value in data.items():
            if value is not None:
                setattr(agent, key, value)
        await self.db.commit()
        await self.db.refresh(agent)
        logger.info("Agent 已更新 | id=%s", agent_id)
        return agent

    async def delete(self, agent_id: UUID) -> None:
        agent = await self.get_by_id(agent_id)
        await self.db.delete(agent)
        await self.db.commit()
        logger.info("Agent 已删除 | id=%s", agent_id)

    async def get_active_by_type(
        self, agent_type: str, department_id: UUID | None = None
    ) -> AgentConfig | None:
        """获取指定类型的启用 Agent 合并结果，含部门隔离。

        department_id=None（admin）→ 仅全局 Agent；
        传具体 department_id → 本部门 + 全局 Agent 合并。

        合并规则：system_prompt 拼接、tools 合并去重、其他字段取部门 Agent 优先。
        """
        stmt = (
            select(AgentConfig)
            .where(AgentConfig.agent_type == agent_type, AgentConfig.is_active == True)
            .order_by(AgentConfig.department_id.is_(None).asc(), AgentConfig.updated_at.desc())
        )
        if settings.MULTI_TENANT_ENABLED:
            if department_id:
                stmt = stmt.where(or_(
                    AgentConfig.department_id == department_id,
                    AgentConfig.department_id.is_(None),
                ))
            else:
                stmt = stmt.where(AgentConfig.department_id.is_(None))
        result = await self.db.execute(stmt)
        agents = result.scalars().all()
        if not agents:
            return None

        # 合并 system_prompt — 部门 Agent 优先，全局 Agent 补充
        dept_prompts = [a.system_prompt for a in agents if a.department_id and a.system_prompt]
        global_prompts = [a.system_prompt for a in agents if not a.department_id and a.system_prompt]
        all_prompts = dept_prompts + global_prompts

        if len(dept_prompts) > 0 and len(global_prompts) > 0:
            # 同时存在部门 Agent 和全局 Agent 时，构建多身份提示
            dept_text = "\n\n".join(dept_prompts)
            global_text = "\n\n".join(global_prompts)
            merged_prompt = (
                f"{dept_text}\n\n"
                f"---\n\n"
                f"## 补充身份\n"
                f"当问题不涉及部门内部事务时，你也可以使用以下身份回应：\n\n"
                f"{global_text}\n\n"
                f"---\n\n"
                f"注意：对于明确涉及部门角色的问题（如\"部长\"、\"你们部门\"等），必须优先使用第一个身份回答。"
            )
        elif all_prompts:
            merged_prompt = "\n\n".join(all_prompts)
        else:
            merged_prompt = None

        # 合并 tools（去重）
        all_tools: list = []
        for a in agents:
            if a.tools:
                for t in a.tools:
                    if t not in all_tools:
                        all_tools.append(t)

        merged = agents[0]
        merged.system_prompt = merged_prompt
        merged.tools = all_tools
        return merged

    def _check_ownership(self, obj) -> None:
        if not self.user or not self.user.is_authenticated:
            return
        if not settings.MULTI_TENANT_ENABLED:
            return
        if self._is_admin:
            return
        # 全局 Agent（admin 创建的）— 所有用户可见
        if obj.department_id is None:
            return
        # 部门级校验
        if self.user.department_id and obj.department_id is not None:
            if obj.department_id != self.user.department_id:
                raise ForbiddenException(message="无权访问其他部门的 Agent")
            return
        # 无部门的用户回退到个人级校验
        if obj.user_id is not None and obj.user_id != self.user.id:
            raise ForbiddenException(message="无权访问该资源")
