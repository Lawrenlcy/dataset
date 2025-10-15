"""
创建完整的演示数据
- 60种商品（分18个分类）
- 库存数据（含低库存预警）
- 10个拼单活动（活跃+历史）
- 本周多笔订单数据
- 3个自提点
- 待审核的团长申请
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload
from app.models.catalog import Product, Category, Inventory, ProductStatus
from app.models.groupbuy import GroupEvent, Order, OrderItem, GroupStatus, OrderStatus, Pickup, PickupPoint, Alert, AlertType
from app.models.leader import Leader, LeaderStatus
from app.models.user import User, UserRole
from app.core.security import get_password_hash
import random


# 商品数据（分类ID, 商品名, 价格, 团购价）
PRODUCTS_DATA = [
    # 生鲜果蔬 (6-7)
    (6, '烟台红富士苹果 5斤装', 39.90, 29.90),
    (6, '海南金煌芒果 3斤', 45.00, 35.00),
    (6, '新疆阿克苏苹果 10斤', 68.00, 55.00),
    (6, '越南进口红心火龙果 4个装', 32.80, 25.80),
    (6, '智利进口车厘子 1kg', 128.00, 98.00),
    (6, '云南沃柑 3斤装', 28.00, 22.00),
    (6, '山东大樱桃 500g', 48.00, 38.00),
    (6, '新疆哈密瓜 1个约2kg', 35.00, 28.00),
    
    (7, '有机西红柿 500g', 12.80, 9.80),
    (7, '新鲜黄瓜 1kg', 8.50, 6.50),
    (7, '农家土豆 5斤', 15.00, 12.00),
    (7, '有机生菜 2颗', 9.90, 7.90),
    (7, '精选西兰花 500g', 11.50, 8.50),
    (7, '山东白菜 1颗', 8.00, 6.00),
    (7, '胡萝卜 1kg', 9.00, 7.00),
    
    # 肉禽蛋品 (8-10)
    (8, '五花肉 500g', 28.00, 22.00),
    (8, '精品猪前腿肉 1kg', 52.00, 42.00),
    (8, '新鲜排骨 1kg', 68.00, 55.00),
    (8, '牛腩 500g', 48.00, 38.00),
    (8, '牛肉卷 500g', 52.00, 42.00),
    
    (9, '土鸡全鸡 1只约1.5kg', 88.00, 68.00),
    (9, '鸡翅中 500g', 32.00, 25.00),
    (9, '鸭腿 1kg', 38.00, 29.00),
    (9, '鸡胸肉 1kg', 35.00, 28.00),
    (9, '鸡腿 1kg', 32.00, 25.00),
    
    (10, '新鲜草鸡蛋 30枚', 38.00, 29.90),
    (10, '土鸡蛋 20枚礼盒装', 56.00, 45.00),
    (10, '鹌鹑蛋 50枚', 18.00, 14.50),
    
    # 粮油调味 (11-13)
    (11, '五常大米 5kg', 65.00, 52.00),
    (11, '东北珍珠米 10kg', 88.00, 72.00),
    (11, '泰国香米 5kg', 78.00, 62.00),
    (11, '面粉 5kg', 35.00, 28.00),
    (11, '挂面 1kg', 18.00, 14.00),
    
    (12, '金龙鱼食用油 5L', 88.00, 72.00),
    (12, '鲁花花生油 5L', 158.00, 128.00),
    (12, '橄榄油 750ml', 98.00, 78.00),
    (12, '玉米油 5L', 75.00, 60.00),
    
    (13, '海天酱油 500ml', 12.50, 9.90),
    (13, '老干妈香辣酱 280g', 8.80, 6.80),
    (13, '太太乐鸡精 200g', 15.00, 11.80),
    
    # 日用百货 (14-15)
    (14, '维达抽纸 3提装', 42.00, 32.00),
    (14, '心相印卷纸 27卷', 58.00, 45.00),
    (14, '清风湿巾 80抽×5包', 35.00, 27.00),
    
    (15, '奥妙洗衣液 3kg', 68.00, 52.00),
    (15, '威露士消毒液 1L', 28.00, 22.00),
    (15, '舒肤佳香皂 5块装', 22.00, 17.00),
    
    # 休闲零食 (16-18)
    (16, '三只松鼠每日坚果 30袋', 128.00, 98.00),
    (16, '百草味碧根果 500g', 58.00, 45.00),
    (16, '良品铺子夏威夷果 200g', 48.00, 38.00),
    
    (17, '费列罗巧克力 16粒装', 68.00, 55.00),
    (17, '德芙丝滑牛奶巧克力 252g', 42.00, 32.00),
    (17, '旺旺大礼包', 88.00, 68.00),
    
    (18, '三牛饼干礼盒', 52.00, 39.90),
    (18, '奥利奥原味饼干 466g', 28.00, 22.00),
    (18, '达能王子饼干 360g', 25.00, 19.00),
]


async def create_demo_data():
    engine = create_async_engine("sqlite+aiosqlite:///dev.db", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        print("=" * 60)
        print("Creating Demo Data...")
        print("=" * 60)
        
        # 1. 获取已有的已审核团长（梁、陈、杨、赵）
        print(f"\n[1/8] Loading existing approved leaders...")
        
        # 获取所有已审核的团长
        leaders_result = await session.execute(
            select(Leader)
            .where(Leader.status == LeaderStatus.APPROVED)
            .options(selectinload(Leader.user))
        )
        approved_leaders = list(leaders_result.scalars().all())
        
        if len(approved_leaders) == 0:
            print("[ERROR] No approved leaders found. Please run setup_leaders_and_products.py first")
            return
        
        print(f"      Found {len(approved_leaders)} approved leaders:")
        for leader in approved_leaders:
            print(f"        - {leader.name} (ID: {leader.id})")
        
        # 2. 检查商品数量
        existing_products = await session.execute(select(Product))
        existing_count = len(existing_products.scalars().all())
        
        if existing_count >= 50:
            print(f"[SKIP] {existing_count} products already exist")
        else:
            print(f"\n[2/8] Creating products...")
            product_count = 0
            low_stock_products = []
            
            for idx, (cat_id, name, price, group_price) in enumerate(PRODUCTS_DATA):
                # 随机分配给不同的团长
                selected_leader = random.choice(approved_leaders)
                
                product = Product(
                    category_id=cat_id,
                    leader_id=selected_leader.id,
                    name=name,
                    price=Decimal(str(price)),
                    group_price=Decimal(str(group_price)),
                    status=ProductStatus.ON
                )
                session.add(product)
                await session.flush()
                
                # 创建库存，部分商品设置低库存以触发预警
                # 每5个商品中有1个是低库存
                if idx % 5 == 0:
                    stock_qty = random.randint(3, 8)
                    low_threshold = 10
                    low_stock_products.append((product.id, product.name, stock_qty, low_threshold))
                else:
                    stock_qty = random.randint(50, 150)
                    low_threshold = 20
                
                inventory = Inventory(
                    product_id=product.id,
                    stock_qty=stock_qty,
                    low_threshold=low_threshold
                )
                session.add(inventory)
                product_count += 1
            
            await session.commit()
            print(f"      Created {product_count} products with inventory")
            print(f"      Low stock items: {len(low_stock_products)}")
            
            # 创建库存预警
            print(f"\n[3/8] Creating low stock alerts...")
            for product_id, product_name, stock, threshold in low_stock_products:
                alert = Alert(
                    product_id=product_id,
                    type=AlertType.STOCK_LOW,
                    message=f"当前库存 {stock} 件，低于阈值 {threshold} 件",
                    handled=False
                )
                session.add(alert)
            
            await session.commit()
            print(f"      Created {len(low_stock_products)} stock alerts")
        
        # 3. 创建自提点（为每个团长创建）
        print(f"\n[4/8] Creating pickup points...")
        pickup_points = []
        for leader in approved_leaders:
            existing_points = await session.execute(
                select(PickupPoint).where(PickupPoint.leader_id == leader.id)
            )
            if existing_points.scalars().first():
                # 获取已有的自提点
                points = await session.execute(
                    select(PickupPoint).where(PickupPoint.leader_id == leader.id)
                )
                pickup_points.extend(points.scalars().all())
            else:
                # 为团长创建自提点
                points_data = [
                    (f"{leader.name}小区门口", f"上海市浦东新区张江路{leader.id}23号小区1号门"),
                    (f"{leader.name}快递柜", f"上海市浦东新区世纪大道{leader.id}56号广场B1层"),
                ]
                
                for name, address in points_data:
                    point = PickupPoint(
                        leader_id=leader.id,
                        name=name,
                        address=address
                    )
                    session.add(point)
                    await session.flush()
                    pickup_points.append(point)
        
        await session.commit()
        print(f"      Created pickup points for {len(approved_leaders)} leaders")
        
        # 4. 创建拼单活动
        existing_events = await session.execute(select(GroupEvent))
        if len(existing_events.scalars().all()) >= 10:
            print(f"\n[SKIP] Group events already exist")
        else:
            print(f"\n[5/8] Creating group events...")
            
            # 获取一些商品（预加载关系）
            products = await session.execute(
                select(Product).options(selectinload(Product.leader)).limit(20)
            )
            products = products.scalars().all()
            
            now = datetime.now(timezone.utc)
            
            # 活跃的拼单活动（今天和本周）
            active_event_configs = [
                (products[0], 10, 6, 48, 0),      # 10人团，已有6人，48小时后结束，今天创建
                (products[1], 20, 18, 24, 0),     # 20人团，已有18人，24小时后结束，今天创建
                (products[2], 5, 3, 72, 1),       # 5人团，已有3人，72小时后结束，昨天创建
                (products[3], 15, 10, 36, 2),     # 15人团，已有10人，36小时后结束，前天创建
                (products[4], 8, 2, 60, 3),       # 8人团，已有2人，60小时后结束，3天前创建
            ]
            
            # 已完成的拼单活动（本周早些时候）
            completed_event_configs = [
                (products[5], 10, 12, -48, 4),    # 已成团，4天前
                (products[6], 15, 18, -36, 5),    # 已成团，5天前
                (products[7], 8, 10, -24, 6),     # 已成团，6天前
                (products[8], 20, 22, -12, 3),    # 已成团，3天前
                (products[9], 5, 7, -60, 5),      # 已成团，5天前
            ]
            
            for product, required, current, hours, days_ago in active_event_configs:
                created_at = now - timedelta(days=days_ago)
                # 使用商品对应的团长
                event = GroupEvent(
                    product_id=product.id,
                    leader_id=product.leader_id,
                    required_qty=required,
                    current_qty=current,
                    limit_per_user=5,
                    start_at=created_at,
                    end_at=created_at + timedelta(hours=hours),
                    status=GroupStatus.PENDING,
                    created_at=created_at,
                    updated_at=created_at
                )
                session.add(event)
            
            for product, required, current, hours, days_ago in completed_event_configs:
                created_at = now - timedelta(days=days_ago)
                end_at = created_at + timedelta(hours=abs(hours))
                # 使用商品对应的团长
                event = GroupEvent(
                    product_id=product.id,
                    leader_id=product.leader_id,
                    required_qty=required,
                    current_qty=current,
                    limit_per_user=5,
                    start_at=created_at,
                    end_at=end_at,
                    status=GroupStatus.SUCCESS,
                    created_at=created_at,
                    updated_at=end_at
                )
                session.add(event)
            
            await session.commit()
            print(f"      Created {len(active_event_configs)} active events")
            print(f"      Created {len(completed_event_configs)} completed events")
        
        # 5. 创建订单数据
        print(f"\n[6/8] Creating order samples...")
        user = await session.execute(select(User).where(User.phone == '13900000001'))
        user = user.scalar_one_or_none()
        
        if user and pickup_points:
            # 检查是否已有订单
            existing_orders = await session.execute(select(Order).where(Order.user_id == user.id))
            if existing_orders.scalars().first():
                print(f"      Orders already exist for user")
            else:
                # 获取所有拼单活动（包括已完成的）
                all_events = await session.execute(
                    select(GroupEvent).options(selectinload(GroupEvent.product))
                )
                all_events = all_events.scalars().all()
                
                if all_events:
                    orders_created = 0
                    
                    # 为已完成的拼单活动创建订单（模拟已支付）
                    for event in all_events:
                        if event.status == GroupStatus.SUCCESS:
                            # 随机选择数量（1-3）
                            qty = random.randint(1, 3)
                            total = event.product.group_price * qty
                            
                            order = Order(
                                user_id=user.id,
                                event_id=event.id,
                                status=OrderStatus.PAID,
                                total_amount=total,
                                created_at=event.created_at + timedelta(hours=random.randint(1, 12)),
                                updated_at=event.created_at + timedelta(hours=random.randint(1, 12))
                            )
                            session.add(order)
                            await session.flush()
                            
                            # 添加订单项
                            order_item = OrderItem(
                                order_id=order.id,
                                product_id=event.product_id,
                                qty=qty,
                                unit_price=event.product.group_price,
                                subtotal=total
                            )
                            session.add(order_item)
                            
                            # 添加自提信息
                            pickup = Pickup(
                                order_id=order.id,
                                pickup_point_id=random.choice(pickup_points).id,
                                qrcode=f"PC{order.id:06d}"
                            )
                            session.add(pickup)
                            orders_created += 1
                    
                    # 为活跃的拼单活动创建一个待支付订单
                    active_event = next((e for e in all_events if e.status == GroupStatus.PENDING), None)
                    if active_event:
                        order = Order(
                            user_id=user.id,
                            event_id=active_event.id,
                            status=OrderStatus.PENDING_PAYMENT,
                            total_amount=active_event.product.group_price
                        )
                        session.add(order)
                        await session.flush()
                        
                        order_item = OrderItem(
                            order_id=order.id,
                            product_id=active_event.product_id,
                            qty=1,
                            unit_price=active_event.product.group_price,
                            subtotal=active_event.product.group_price
                        )
                        session.add(order_item)
                        
                        pickup = Pickup(
                            order_id=order.id,
                            pickup_point_id=pickup_points[0].id,
                            qrcode=f"PC{order.id:06d}"
                        )
                        session.add(pickup)
                        orders_created += 1
                    
                    await session.commit()
                    print(f"      Created {orders_created} orders")
        
        # 6. 创建待审核的团长申请
        print(f"\n[7/8] Creating pending leader applications...")
        # 创建几个测试用户来申请成为团长（简化版，只需要姓名）
        test_users_data = [
            ('15800000001', '王小明'),
            ('15800000002', '李华'),
            ('15800000003', '张伟'),
        ]
        
        applications_created = 0
        for phone, name in test_users_data:
            # 检查用户是否存在
            existing_user = await session.execute(select(User).where(User.phone == phone))
            test_user = existing_user.scalar_one_or_none()
            
            if not test_user:
                # 创建用户
                test_user = User(
                    phone=phone,
                    password_hash=get_password_hash("123456"),
                    nickname=name,
                    role=UserRole.USER
                )
                session.add(test_user)
                await session.flush()
            
            # 检查是否已有团长申请
            existing_leader = await session.execute(select(Leader).where(Leader.user_id == test_user.id))
            if not existing_leader.scalar_one_or_none():
                # 创建团长申请（简化版）
                leader_app = Leader(
                    user_id=test_user.id,
                    name=name,
                    id_card="000000000000000000",  # 默认值
                    bank_account=None,  # 可后续完善
                    status=LeaderStatus.PENDING
                )
                session.add(leader_app)
                applications_created += 1
        
        await session.commit()
        print(f"      Created {applications_created} pending applications")
        
        print(f"\n[8/8] Summary:")
        
        # 统计
        product_count = await session.execute(select(Product))
        product_count = len(product_count.scalars().all())
        
        event_count = await session.execute(select(GroupEvent))
        event_count = len(event_count.scalars().all())
        
        active_event_count = await session.execute(select(GroupEvent).where(GroupEvent.status == GroupStatus.PENDING))
        active_event_count = len(active_event_count.scalars().all())
        
        point_count = await session.execute(select(PickupPoint))
        point_count = len(point_count.scalars().all())
        
        order_count = await session.execute(select(Order))
        order_count = len(order_count.scalars().all())
        
        alert_count = await session.execute(select(Alert).where(Alert.handled == False))
        alert_count = len(alert_count.scalars().all())
        
        pending_leader_count = await session.execute(select(Leader).where(Leader.status == LeaderStatus.PENDING))
        pending_leader_count = len(pending_leader_count.scalars().all())
        
        print(f"      Products: {product_count}")
        print(f"      Group Events: {event_count} ({active_event_count} active)")
        print(f"      Pickup Points: {point_count}")
        print(f"      Orders: {order_count}")
        print(f"      Stock Alerts: {alert_count}")
        print(f"      Pending Leader Applications: {pending_leader_count}")
        
        print("\n" + "=" * 60)
        print("[SUCCESS] Demo data created successfully!")
        print("=" * 60)
        print("\nYou can now:")
        print("  - Visit http://localhost:3000/leader")
        print("  - Login with: 18800000001 / 123456")
        print("  - Or visit http://localhost:3000/user")
        print("  - Login with: 13900000001 / 123456")
        print("=" * 60)
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_demo_data())
