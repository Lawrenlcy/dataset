"""测试参团功能"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import datetime, timezone
from sqlalchemy import select
from app.db.session import async_session_factory
from app.models.groupbuy import GroupEvent, Order
from app.models.user import User
from app.services.order_service import create_group_order, OrderCreationError


async def test_join_group():
    async with async_session_factory() as session:
        # 获取第一个活动
        result = await session.execute(select(GroupEvent).limit(1))
        event = result.scalar_one_or_none()
        
        if not event:
            print("没有找到团购活动")
            return
        
        print(f"测试活动: #{event.id}")
        print(f"  开始时间: {event.start_at}")
        print(f"  结束时间: {event.end_at}")
        print(f"  状态: {event.status}")
        
        # 获取第一个用户
        result = await session.execute(select(User).limit(1))
        user = result.scalar_one_or_none()
        
        if not user:
            print("没有找到用户")
            return
        
        print(f"\n测试用户: #{user.id} - {user.nickname}")
        
        # 尝试参团
        try:
            now = datetime.now(timezone.utc)
            print(f"\n当前UTC时间: {now}")
            print(f"开始参团...")
            
            order = await create_group_order(
                session,
                user_id=user.id,
                event_id=event.id,
                qty=1,
            )
            
            await session.commit()
            print(f"\n✓ 参团成功!")
            print(f"  订单ID: {order.id}")
            print(f"  订单状态: {order.status}")
            print(f"  订单金额: {order.total_amount}")
            
        except OrderCreationError as e:
            print(f"\n✗ 参团失败: {e}")
        except Exception as e:
            print(f"\n✗ 发生错误: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_join_group())
