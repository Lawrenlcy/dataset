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
    db_path = Path(__file__).parent.parent / "dev.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        # 检查已存在的账号
        from sqlalchemy import select
        check_phones = ["13800000001", "18800000001", "18800000002", "18800000003", "18800000004", "13900000001"]
        existing = await session.execute(select(User).where(User.phone.in_(check_phones)))
        existing_phones = {user.phone for user in existing.scalars().all()}
        
        # 1. 创建管理员账号
        if "13800000001" not in existing_phones:
            admin = User(
                phone="13800000001",
                password_hash=get_password_hash("123456"),
                nickname="系统管理员",
                role=UserRole.ADMIN,
                is_active=True
            )
            session.add(admin)
            print("[CREATE] Admin account: 13800000001")
        else:
            print("[SKIP] Admin account already exists")
        
        # 2. 创建4个团长账号
        leader_data = [
            ("18800000001", "张团长", "张三", "320106199001011234"),
            ("18800000002", "李团长", "李四", "320106199002021234"),
            ("18800000003", "王团长", "王五", "320106199003031234"),
            ("18800000004", "赵团长", "赵六", "320106199004041234"),
        ]
        
        for phone, nickname, name, id_card in leader_data:
            if phone not in existing_phones:
                leader_user = User(
                    phone=phone,
                    password_hash=get_password_hash("123456"),
                    nickname=nickname,
                    role=UserRole.LEADER,
                    is_active=True
                )
                session.add(leader_user)
                await session.flush()
                
                # 创建团长资料（已审核通过）
                leader = Leader(
                    user_id=leader_user.id,
                    name=name,
                    id_card=id_card,
                    status=LeaderStatus.APPROVED,
                    bank_account=f"622202{id_card[6:]}",
                    commission_rate=5.0,
                    verified=True
                )
                session.add(leader)
                print(f"[CREATE] Leader account: {phone} ({nickname})")
            else:
                print(f"[SKIP] Leader account {phone} already exists")
        
        # 3. 创建普通用户
        if "13900000001" not in existing_phones:
            user = User(
                phone="13900000001",
                password_hash=get_password_hash("123456"),
                nickname="测试用户",
                role=UserRole.USER,
                is_active=True
            )
            session.add(user)
            print("[CREATE] User account: 13900000001")
        else:
            print("[SKIP] User account already exists")
        
        await session.commit()
        
        print("[OK] Test accounts created successfully")
        print("=" * 50)
        print("Admin:")
        print("  Phone: 13800000001")
        print("  Password: 123456")
        print("  Role: ADMIN")
        print()
        print("Leaders (All APPROVED):")
        for phone, nickname, name, _ in leader_data:
            print(f"  {nickname} ({name})")
            print(f"    Phone: {phone}")
            print(f"    Password: 123456")
        print()
        print("User:")
        print("  Phone: 13900000001")
        print("  Password: 123456")
        print("  Role: USER")
        print("=" * 50)
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_test_accounts())
