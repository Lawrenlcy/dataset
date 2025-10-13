"""重置数据库并导入新数据"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from app.db.session import async_session_factory


async def reset_database():
    """清空并重新初始化数据库"""
    async with async_session_factory() as session:
        print("Deleting old data...")
        
        # 删除所有表数据（按依赖关系逆序）
        tables = [
            'audit_logs',
            'reviews',
            'pickups', 
            'order_items',
            'orders',
            'group_events',
            'inventories',
            'products',
            'categories',
            'leaders',
            'user_levels',
            'users',
        ]
        
        for table in tables:
            await session.execute(text(f"DELETE FROM {table}"))
            print(f"  - Cleared {table}")
        
        # 重置自增ID（SQLite）
        await session.execute(text("DELETE FROM sqlite_sequence"))
        print("  - Reset auto-increment IDs")
        
        await session.commit()
        print("\n✓ Database reset complete!")
        print("\nNext steps:")
        print("1. Run: python scripts/import_seed_data.py")
        print("   OR manually import seed.sql if using MySQL")


if __name__ == "__main__":
    print("WARNING: This will delete ALL data in the database!")
    response = input("Are you sure you want to continue? (yes/no): ")
    
    if response.lower() == 'yes':
        asyncio.run(reset_database())
    else:
        print("Aborted.")
