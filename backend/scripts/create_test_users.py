"""
创建测试用户脚本
用于快速创建管理员和团长测试账号
"""
import asyncio
import sys
from pathlib import Path

backend_path = Path(__file__).parent.parent
sys.path.insert(0, str(backend_path))

from app.db.session import async_session_factory
from app.models.user import User, UserRole
from app.models.leader import Leader
from app.core.security import get_password_hash


async def create_test_users():
    """创建测试用户"""
    async with async_session_factory() as session:
        # 1. 创建管理员
        admin = User(
            phone="13800000001",
            password_hash=get_password_hash("123456"),
            nickname="系统管理员",
            role=UserRole.ADMIN,
            is_active=True
        )
        session.add(admin)
        
        # 2. 创建团长用户
        leader_user = User(
            phone="18800000001",
            password_hash=get_password_hash("123456"),
            nickname="测试团长",
            role=UserRole.LEADER,
            is_active=True
        )
        session.add(leader_user)
        
        # 3. 创建普通用户
        normal_user = User(
            phone="13900000001",
            password_hash=get_password_hash("123456"),
            nickname="测试用户",
            role=UserRole.USER,
            is_active=True
        )
        session.add(normal_user)
        
        await session.flush()
        
        # 4. 为团长创建leader记录
        leader_profile = Leader(
            user_id=leader_user.id,
            id_card="320106199001011234",
            verified=True
        )
        session.add(leader_profile)
        
        await session.commit()
        
        print("[OK] Test users created successfully!")
        print()
        print("Admin account:")
        print(f"  Phone: {admin.phone}")
        print(f"  Password: 123456")
        print()
        print("Leader account:")
        print(f"  Phone: {leader_user.phone}")
        print(f"  Password: 123456")
        print()
        print("User account:")
        print(f"  Phone: {normal_user.phone}")
        print(f"  Password: 123456")


if __name__ == "__main__":
    print("Creating test users...")
    asyncio.run(create_test_users())
