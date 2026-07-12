"""Agent 管理 API。"""
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, get_db
from app.schemas.agent import (
    AgentConfigCreate,
    AgentConfigResponse,
    AgentConfigUpdate,
)
from app.schemas.response import APIResponse
from app.services.agent_service import AgentService

router = APIRouter(prefix="/agents")


@router.post("", response_model=APIResponse[AgentConfigResponse])
async def create_agent(
    data: AgentConfigCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = AgentService(db, current_user)
    agent = await svc.create(data.model_dump())
    return APIResponse.success(data=agent)


@router.get("", response_model=APIResponse[list[AgentConfigResponse]])
async def list_agents(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = AgentService(db, current_user)
    agents = await svc.list_all()
    return APIResponse.success(data=agents)


@router.get("/{agent_id}", response_model=APIResponse[AgentConfigResponse])
async def get_agent(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = AgentService(db, current_user)
    agent = await svc.get_by_id(agent_id)
    return APIResponse.success(data=agent)


@router.put("/{agent_id}", response_model=APIResponse[AgentConfigResponse])
async def update_agent(
    agent_id: UUID,
    data: AgentConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = AgentService(db, current_user)
    agent = await svc.update(agent_id, data.model_dump(exclude_unset=True))
    return APIResponse.success(data=agent)


@router.delete("/{agent_id}", response_model=APIResponse)
async def delete_agent(
    agent_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = AgentService(db, current_user)
    await svc.delete(agent_id)
    return APIResponse.success(message="已删除")
