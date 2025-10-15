"""
自动更新拼满团的订单状态（基于已支付订单数量）
- 检查所有拼团活动
- 统计该活动下已支付订单数量
- 如果已支付订单数 >= required_qty，则认为已拼满
- 将该活动下所有 PENDING_GROUP 且已支付的订单更新为 GROUP_SUCCESS（已成团）
- 同时更新拼团活动状态为 SUCCESS（已成团）
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload
from app.models.groupbuy import GroupEvent, Order, OrderStatus, GroupStatus


async def update_group_status():
    db_path = Path(__file__).parent.parent / "dev.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        print("=" * 70)
        print("更新拼满团的订单状态（基于已支付订单数）")
        print("=" * 70)
        
        # 1. 获取所有进行中的拼团活动
        result = await session.execute(
            select(GroupEvent)
            .options(selectinload(GroupEvent.product))
            .where(GroupEvent.status == GroupStatus.PENDING)
        )
        events = result.scalars().all()
        
        print(f"\n找到 {len(events)} 个进行中的拼团活动")
        
        updated_events = 0
        updated_orders = 0
        
        # 2. 检查每个活动是否已拼满（基于已支付订单数）
        for event in events:
            print(f"\n检查活动#{event.id}: {event.product.name}")
            print(f"  要求人数: {event.required_qty}")
            
            # 统计该活动下已支付的订单数量（pay_channel 不为空表示已支付）
            paid_result = await session.execute(
                select(func.count(Order.id))
                .where(Order.event_id == event.id)
                .where(Order.pay_channel.isnot(None))
                .where(Order.status.in_([OrderStatus.PENDING_GROUP, OrderStatus.PENDING_PAYMENT]))
            )
            paid_count = paid_result.scalar()
            
            print(f"  已支付订单数: {paid_count}")
            
            if paid_count >= event.required_qty:
                print(f"  [OK] 已拼满！")
                
                # 更新活动状态为已成团
                event.status = GroupStatus.SUCCESS
                updated_events += 1
                
                # 获取该活动下所有已支付且状态为待成团的订单
                result = await session.execute(
                    select(Order)
                    .where(Order.event_id == event.id)
                    .where(Order.status == OrderStatus.PENDING_GROUP)
                    .where(Order.pay_channel.isnot(None))  # 只更新已支付的订单
                )
                pending_orders = result.scalars().all()
                
                print(f"  找到 {len(pending_orders)} 个已支付的待成团订单")
                
                # 更新所有已支付订单状态为已成团
                for order in pending_orders:
                    order.status = OrderStatus.GROUP_SUCCESS
                    updated_orders += 1
                    print(f"    - 订单#{order.id} 已更新为 '已成团'")
            else:
                remaining = event.required_qty - paid_count
                print(f"  [PENDING] 还差 {remaining} 个已支付订单")
        
        # 3. 提交更改
        await session.commit()
        
        print("\n" + "=" * 70)
        print("更新完成！")
        print("=" * 70)
        print(f"\n更新统计:")
        print(f"  - 拼团活动更新: {updated_events} 个")
        print(f"  - 订单状态更新: {updated_orders} 个")
        print("\n" + "=" * 70)
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(update_group_status())
