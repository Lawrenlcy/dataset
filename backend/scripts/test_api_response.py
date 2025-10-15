"""测试 API 返回的拼团活动数据"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload
from app.models.groupbuy import GroupEvent, GroupStatus
import json


async def test_api():
    db_path = Path(__file__).parent.parent / "dev.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        print("=" * 70)
        print("测试 API 返回的拼团活动数据")
        print("=" * 70)
        
        # 模拟 API 查询
        result = await session.execute(
            select(GroupEvent)
            .options(
                selectinload(GroupEvent.product),
                selectinload(GroupEvent.leader)
            )
        )
        events = result.scalars().all()
        
        print(f"\n共有 {len(events)} 个拼团活动:\n")
        
        for event in events:
            print(f"活动 #{event.id}:")
            print(f"  商品: {event.product.name if event.product else 'N/A'}")
            print(f"  状态 (数据库): {event.status}")
            print(f"  状态 (枚举值): {event.status.value if hasattr(event.status, 'value') else event.status}")
            print(f"  状态类型: {type(event.status)}")
            print(f"  要求人数: {event.required_qty}")
            print(f"  当前人数: {event.current_qty}")
            
            # 测试不同的比较方式
            print(f"  event.status == '已成团': {event.status == '已成团'}")
            print(f"  event.status == 'SUCCESS': {event.status == 'SUCCESS'}")
            print(f"  event.status == GroupStatus.SUCCESS: {event.status == GroupStatus.SUCCESS}")
            print(f"  str(event.status): {str(event.status)}")
            print()
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(test_api())
