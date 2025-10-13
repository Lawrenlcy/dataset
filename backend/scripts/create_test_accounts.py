"""
创建测试账号
- 管理员: 13800000001 / 123456
- 团长: 18800000001 / 123456
- 普通用户: 13900000001 / 123456
"""
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.models.user import User, UserRole
from app.models.leader import Leader, LeaderStatus
from app.core.security import get_password_hash


async def create_test_accounts():
    engine = create_async_engine("sqlite+aiosqlite:///dev.db", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        # 检查账号是否已存在
        from sqlalchemy import select
        existing = await session.execute(select(User).where(User.phone.in_(["13800000001", "18800000001", "13900000001"])))
        if existing.scalars().first():
            print("[SKIP] Test accounts already exist")
            return
        
        # 1. 创建管理员账号
        admin = User(
            phone="13800000001",
            password_hash=get_password_hash("123456"),
            nickname="系统管理员",
            role=UserRole.ADMIN,
            is_active=True
        )
        session.add(admin)
        
        # 2. 创建团长账号
        leader_user = User(
            phone="18800000001",
            password_hash=get_password_hash("123456"),
            nickname="张团长",
            role=UserRole.LEADER,
            is_active=True
        )
        session.add(leader_user)
        await session.flush()
        
        # 创建团长资料（已审核通过）
        leader = Leader(
            user_id=leader_user.id,
            name="张三",
            id_card="320106199001011234",
            status=LeaderStatus.APPROVED,
            bank_account="6222021234567890123",
            commission_rate=5.0,
            verified=True
        )
        session.add(leader)
        
        # 3. 创建普通用户
        user = User(
            phone="13900000001",
            password_hash=get_password_hash("123456"),
            nickname="测试用户",
            role=UserRole.USER,
            is_active=True
        )
        session.add(user)
        
        await session.commit()
        
        print("[OK] Test accounts created successfully")
        print("=" * 50)
        print("Admin:")
        print("  Phone: 13800000001")
        print("  Password: 123456")
        print("  Role: ADMIN")
        print()
        print("Leader:")
        print("  Phone: 18800000001")
        print("  Password: 123456")
        print("  Role: LEADER (APPROVED)")
        print("  Name: Zhang San")
        print("  Commission: 5%")
        print()
        print("User:")
        print("  Phone: 13900000001")
        print("  Password: 123456")
        print("  Role: USER")
        print("=" * 50)
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_test_accounts())
