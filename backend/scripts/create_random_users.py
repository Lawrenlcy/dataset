"""
创建50个随机普通用户并为他们生成拼团订单
- 用户号码段: 18900000001 至 18900000050
- 密码: 123456
- 订单分配策略: 每个商品要么差2~3个成团，要么没人拼
"""
import asyncio
import sys
import random
from pathlib import Path
from datetime import datetime
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload
from app.models.user import User, UserRole
from app.models.groupbuy import GroupEvent, Order, OrderItem, OrderStatus, Pickup, PickupPoint
from app.models.catalog import Product
from app.core.security import get_password_hash


async def create_random_users():
    db_path = Path(__file__).parent.parent / "dev.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        print("=" * 70)
        print("创建50个随机用户并生成拼团订单")
        print("=" * 70)
        
        # 1. 创建50个普通用户 (18900000001 - 18900000050)
        print("\n[步骤 1/4] 创建50个普通用户...")
        created_users = []
        
        for i in range(1, 51):  # 1到50，共50个用户
            phone = f"189000000{i:02d}"
            
            # 检查用户是否已存在
            existing = await session.execute(select(User).where(User.phone == phone))
            existing_user = existing.scalar_one_or_none()
            if existing_user:
                print(f"  [SKIP] 用户 {phone} 已存在")
                created_users.append(existing_user)
                continue
            
            # 创建新用户
            user = User(
                phone=phone,
                password_hash=get_password_hash("123456"),
                nickname=f"用户{i:02d}",
                role=UserRole.USER,
                is_active=True
            )
            session.add(user)
            await session.flush()
            created_users.append(user)
            
            if i % 10 == 0:
                print(f"  已创建 {i} 个用户...")
        
        await session.commit()
        print(f"  [完成] 共 {len(created_users)} 个用户")
        
        # 2. 获取所有拼团活动
        print("\n[步骤 2/4] 获取拼团活动...")
        result = await session.execute(
            select(GroupEvent)
            .options(selectinload(GroupEvent.product))
            .where(GroupEvent.status == 'PENDING')
        )
        group_events = result.scalars().all()
        print(f"  找到 {len(group_events)} 个进行中的拼团活动")
        
        if not group_events:
            print("  [错误] 没有找到拼团活动，请先运行 create_demo_data.py")
            return
        
        # 3. 获取自提点
        result = await session.execute(select(PickupPoint).limit(1))
        pickup_point = result.scalar_one_or_none()
        
        if not pickup_point:
            print("  [错误] 没有找到自提点，请先运行 create_demo_data.py")
            return
        
        # 4. 清除现有的拼团订单（保留测试账号的订单）
        print("\n[步骤 3/4] 清理并重建拼团数据...")
        test_phones = ['13900000001', '13800000001']
        test_users = await session.execute(
            select(User).where(User.phone.in_(test_phones))
        )
        test_user_ids = [u.id for u in test_users.scalars().all()]
        
        # 删除非测试用户的订单
        await session.execute(
            select(Order)
            .where(Order.user_id.notin_(test_user_ids) if test_user_ids else True)
        )
        result = await session.execute(
            select(Order).where(Order.user_id.notin_(test_user_ids) if test_user_ids else True)
        )
        old_orders = result.scalars().all()
        for order in old_orders:
            await session.delete(order)
        
        # 重置所有拼团活动的进度为0
        for event in group_events:
            event.current_qty = 0
        
        await session.commit()
        print("  [完成] 清理完成")
        
        # 5. 为拼团活动分配订单（策略：要么差2~3个成团，要么没人拼）
        print("\n[步骤 4/4] 为拼团活动分配订单...")
        total_orders = 0
        event_participant_count = {event.id: 0 for event in group_events}
        user_order_count = {user.id: 0 for user in created_users}
        
        # 将活动随机打乱
        shuffled_events = list(group_events)
        random.shuffle(shuffled_events)
        
        # 预先为每个活动确定目标参与人数（要么0，要么差2~3个）
        event_targets = {}
        for event in shuffled_events:
            # 50%的活动有订单，50%没有订单
            if random.random() < 0.5:
                shortage = random.randint(2, 3)
                event_targets[event.id] = max(1, event.required_qty - shortage)
            else:
                event_targets[event.id] = 0
        
        active_count = sum(1 for t in event_targets.values() if t > 0)
        empty_count = sum(1 for t in event_targets.values() if t == 0)
        print(f"  活动分配: {active_count}个有订单, {empty_count}个无订单")
        
        # 为每个需要订单的活动分配用户
        all_users = list(created_users)
        
        for event in shuffled_events:
            target_qty = event_targets[event.id]
            
            if target_qty == 0:
                continue
            
            # 随机打乱用户列表，从中选择参与者
            random.shuffle(all_users)
            
            participants = 0
            for user in all_users:
                if participants >= target_qty:
                    break
                
                # 限制每个用户最多参与3个活动
                if user_order_count[user.id] >= 3:
                    continue
                
                # 创建订单
                qty = 1  # 每个用户买1件
                order_status = OrderStatus.PENDING_GROUP
                
                order = Order(
                    user_id=user.id,
                    event_id=event.id,
                    status=order_status,
                    total_amount=event.product.group_price * qty,
                    pay_channel='wechat',
                    pay_reference=f'WX{datetime.now().strftime("%Y%m%d%H%M%S")}{random.randint(1000, 9999)}'
                )
                session.add(order)
                await session.flush()
                
                # 添加订单项
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=event.product_id,
                    qty=qty,
                    unit_price=event.product.group_price,
                    subtotal=event.product.group_price * qty
                )
                session.add(order_item)
                
                # 添加自提信息
                pickup = Pickup(
                    order_id=order.id,
                    pickup_point_id=pickup_point.id,
                    qrcode=f"PC{order.id:06d}"
                )
                session.add(pickup)
                
                participants += 1
                user_order_count[user.id] += 1
                total_orders += 1
            
            event_participant_count[event.id] = participants
            shortage = event.required_qty - participants
            print(f"  活动#{event.id}: 需要{event.required_qty}人, 分配{participants}人, 差{shortage}人成团")
        
        # 6. 更新拼团活动的当前参与人数
        for event in group_events:
            event.current_qty = event_participant_count[event.id]
        
        await session.commit()
        
        print(f"  [完成] 共创建 {total_orders} 个订单")
        
        # 7. 显示统计信息
        print("\n" + "=" * 70)
        print("数据生成完成！统计信息：")
        print("=" * 70)
        
        print(f"\n用户总数: {len(created_users)}")
        print(f"订单总数: {total_orders}")
        print(f"\n每个拼团活动的参与情况:")
        
        for event in group_events:
            participant_count = event_participant_count[event.id]
            print(f"  - 活动#{event.id}: {event.product.name}")
            print(f"    要求人数: {event.required_qty} | 当前人数: {participant_count} | "
                  f"完成度: {participant_count/event.required_qty*100:.1f}%")
        
        print("\n" + "=" * 70)
        print("[成功] 所有数据生成完成！")
        print("=" * 70)
        print("\n您现在可以:")
        print("  1. 运行 check_data.py 验证数据")
        print("  2. 使用任意账号登录测试:")
        print("     - 号码: 18900000001 ~ 18900000050")
        print("     - 密码: 123456")
        print("=" * 70)
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_random_users())
