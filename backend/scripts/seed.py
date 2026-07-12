"""初始化种子数据 — 创建小浩公司的部门和管理员账号。

用法:
    cd backend
    python -m scripts.seed
"""
import asyncio
import uuid

from sqlalchemy import select

from app.core.config import settings
from app.core.database import async_session
from app.core.security import hash_password
from app.models.db.user import Company, Department, User


async def seed():
    """创建初始数据（幂等：已存在则跳过）。"""
    async with async_session() as db:
        # ── 1. 创建小浩公司 ──
        result = await db.execute(
            select(Company).where(Company.code == "xiaohao")
        )
        company = result.scalar()
        if not company:
            company = Company(name="小浩公司", code="xiaohao")
            db.add(company)
            await db.flush()
            print(f"[OK] 公司已创建: {company.name} (id={company.id})")
        else:
            print(f"[SKIP] 公司已存在: {company.name}")

        # ── 2. 创建默认部门 ──
        dept_names = ["技术部", "市场部", "人事部", "财务部", "总经办"]
        departments: list[Department] = []

        for name in dept_names:
            result = await db.execute(
                select(Department).where(
                    Department.name == name,
                    Department.company_id == company.id,
                )
            )
            dept = result.scalar()
            if not dept:
                dept = Department(name=name, company_id=company.id)
                db.add(dept)
                await db.flush()
                print(f"[OK] 部门已创建: {name} (id={dept.id})")
            else:
                print(f"[SKIP] 部门已存在: {name}")
            departments.append(dept)

        # ── 3. 创建管理员账号 ──
        result = await db.execute(
            select(User).where(User.username == "admin")
        )
        admin = result.scalar()
        if not admin:
            admin = User(
                username="admin",
                email="admin@xiaohao.com",
                hashed_password=hash_password("admin123"),
                role="admin",
                is_active=True,
                company_id=company.id,
                department_id=departments[0].id,  # 挂在技术部
            )
            db.add(admin)
            await db.flush()
            print(f"[OK] 管理员已创建: admin/admin123 (id={admin.id})")
        else:
            print(f"[SKIP] 管理员已存在: {admin.username}")

        # ── 4. 创建一个测试部门管理员 ──
        result = await db.execute(
            select(User).where(User.username == "dept_admin")
        )
        dept_admin = result.scalar()
        if not dept_admin:
            dept_admin = User(
                username="dept_admin",
                email="dept_admin@xiaohao.com",
                hashed_password=hash_password("dept123"),
                role="department_admin",
                is_active=True,
                company_id=company.id,
                department_id=departments[0].id,  # 技术部管理员
            )
            db.add(dept_admin)
            await db.flush()
            print(f"[OK] 部门管理员已创建: dept_admin/dept123 (技术部)")
        else:
            print(f"[SKIP] 部门管理员已存在: {dept_admin.username}")

        await db.commit()
        print("\n种子数据初始化完成！")
        print("=" * 50)
        print("公司: 小浩公司 (code: xiaohao)")
        print("部门: 技术部 | 市场部 | 人事部 | 财务部 | 总经办")
        print("管理员: admin / admin123")
        print("部门管理员: dept_admin / dept123 (技术部)")
        print("=" * 50)


if __name__ == "__main__":
    asyncio.run(seed())
