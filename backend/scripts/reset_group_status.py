"""重置拼团活动和订单状态，以便重新测试"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.models.groupbuy import GroupEvent, Order, OrderStatus, GroupStatus


async def reset_status():
    db_path = Path(__file__).parent.parent / "dev.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        print("=" * 70)
        print("重置拼团活动和订单状态")
        print("=" * 70)
        
        # 1. 将所有已成团的活动重置为待成团
        result = await session.execute(
            select(GroupEvent).where(GroupEvent.status == GroupStatus.SUCCESS)
        )
        events = result.scalars().all()
        
        print(f"\n找到 {len(events)} 个已成团的活动")
        for event in events:
            event.status = GroupStatus.PENDING
            print(f"  活动#{event.id} 状态重置为 PENDING")
        
        # 2. 将所有已成团的订单重置为待成团
        result = await session.execute(
            select(Order).where(Order.status == OrderStatus.GROUP_SUCCESS)
        )
        orders = result.scalars().all()
        
        print(f"\n找到 {len(orders)} 个已成团的订单")
        for order in orders:
            order.status = OrderStatus.PENDING_GROUP
            print(f"  订单#{order.id} 状态重置为 PENDING_GROUP")
        
        await session.commit()
        
        print("\n" + "=" * 70)
        print("重置完成！")
        print("=" * 70)
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(reset_status())
