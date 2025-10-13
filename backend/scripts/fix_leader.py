"""修复团长账号的leader记录"""
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from app.db.session import async_session_factory
from app.models.user import User, UserRole
from app.models.leader import Leader


async def fix_leader():
    async with async_session_factory() as session:
        # 查找手机号为18800000001的用户
        result = await session.execute(
            select(User).where(User.phone == "18800000001")
        )
        user = result.scalar_one_or_none()
        
        if not user:
            print("User 18800000001 not found, creating...")
            from passlib.context import CryptContext
            pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
            
            user = User(
                phone="18800000001",
                password_hash=pwd_context.hash("123456"),
                nickname="测试团长",
                role=UserRole.LEADER,
                is_active=True
            )
            session.add(user)
            await session.flush()
            print(f"Created user with ID: {user.id}")
        else:
            print(f"Found user: ID={user.id}, Role={user.role}")
            
            # 更新role为LEADER
            if user.role != UserRole.LEADER:
                user.role = UserRole.LEADER
                print(f"Updated user role to LEADER")
        
        # 检查是否有leader记录
        leader_result = await session.execute(
            select(Leader).where(Leader.user_id == user.id)
        )
        leader = leader_result.scalar_one_or_none()
        
        if not leader:
            print("Leader profile not found, creating...")
            leader = Leader(
                user_id=user.id,
                id_card="320106199001011234",
                verified=True
            )
            session.add(leader)
            print("Created leader profile")
        else:
            print(f"Leader profile exists: ID={leader.id}, Verified={leader.verified}")
            if not leader.verified:
                leader.verified = True
                print("Updated leader to verified")
        
        await session.commit()
        print("\n✓ Leader account ready!")
        print(f"  Phone: 18800000001")
        print(f"  Password: 123456")
        print(f"  User ID: {user.id}")
        print(f"  Leader ID: {leader.id if leader else 'N/A'}")


if __name__ == "__main__":
    asyncio.run(fix_leader())
