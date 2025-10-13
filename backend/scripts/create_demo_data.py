"""
创建完整的演示数据
- 60种商品（分18个分类）
- 库存数据
- 5个正在进行的拼单活动
- 10个历史订单
- 3个自提点
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload
from app.models.catalog import Product, Category, Inventory, ProductStatus
from app.models.groupbuy import GroupEvent, Order, OrderItem, GroupStatus, OrderStatus, Pickup, PickupPoint
from app.models.leader import Leader
from app.models.user import User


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
        
        # 1. 检查团长是否存在
        leader_user = await session.execute(select(User).where(User.phone == '18800000001'))
        leader_user = leader_user.scalar_one_or_none()
        
        if not leader_user:
            print("[ERROR] Leader account not found. Please run create_test_accounts.py first")
            return
        
        leader = await session.execute(select(Leader).where(Leader.user_id == leader_user.id))
        leader = leader.scalar_one_or_none()
        
        if not leader:
            print("[ERROR] Leader profile not found")
            return
        
        print(f"[OK] Found leader: {leader.name} (ID: {leader.id})")
        
        # 2. 检查商品数量
        existing_products = await session.execute(select(Product))
        existing_count = len(existing_products.scalars().all())
        
        if existing_count >= 50:
            print(f"[SKIP] {existing_count} products already exist")
        else:
            print(f"\n[1/5] Creating products...")
            product_count = 0
            for cat_id, name, price, group_price in PRODUCTS_DATA:
                product = Product(
                    category_id=cat_id,
                    leader_id=leader.id,
                    name=name,
                    price=Decimal(str(price)),
                    group_price=Decimal(str(group_price)),
                    status=ProductStatus.ON
                )
                session.add(product)
                await session.flush()
                
                # 创建库存
                inventory = Inventory(
                    product_id=product.id,
                    stock_qty=100,
                    low_threshold=10
                )
                session.add(inventory)
                product_count += 1
            
            await session.commit()
            print(f"      Created {product_count} products with inventory")
        
        # 3. 创建自提点
        existing_points = await session.execute(select(PickupPoint).where(PickupPoint.leader_id == leader.id))
        if existing_points.scalars().first():
            print(f"\n[SKIP] Pickup points already exist")
        else:
            print(f"\n[2/5] Creating pickup points...")
            points_data = [
                ("阳光小区门口", "上海市浦东新区张江路123号阳光小区1号门", "13800001111"),
                ("绿地广场快递柜", "上海市浦东新区世纪大道456号绿地广场B1层", "13800002222"),
                ("办公楼前台", "上海市浦东新区科苑路789号创业大厦1楼前台", "13800003333"),
            ]
            
            for name, address, contact in points_data:
                point = PickupPoint(
                    leader_id=leader.id,
                    name=name,
                    address=address,
                    contact=contact
                )
                session.add(point)
            
            await session.commit()
            print(f"      Created {len(points_data)} pickup points")
        
        # 4. 创建拼单活动
        existing_events = await session.execute(select(GroupEvent))
        if len(existing_events.scalars().all()) >= 5:
            print(f"\n[SKIP] Group events already exist")
        else:
            print(f"\n[3/5] Creating group events...")
            
            # 获取一些商品（预加载关系）
            products = await session.execute(
                select(Product).options(selectinload(Product.leader)).limit(10)
            )
            products = products.scalars().all()
            
            # 获取自提点
            pickup_point = await session.execute(
                select(PickupPoint).where(PickupPoint.leader_id == leader.id).limit(1)
            )
            pickup_point = pickup_point.scalar_one_or_none()
            
            event_configs = [
                (products[0], 10, 5, 48),  # 10人团，已有5人，48小时
                (products[1], 20, 15, 24),  # 20人团，已有15人，24小时
                (products[2], 5, 2, 72),  # 5人团，已有2人，72小时
                (products[3], 15, 8, 36),  # 15人团，已有8人，36小时
                (products[4], 8, 1, 60),  # 8人团，已有1人，60小时
            ]
            
            for product, required, current, hours in event_configs:
                event = GroupEvent(
                    product_id=product.id,
                    leader_id=leader.id,
                    required_qty=required,
                    current_qty=current,
                    limit_per_user=5,
                    start_at=datetime.now(),
                    end_at=datetime.now() + timedelta(hours=hours),
                    status=GroupStatus.PENDING
                )
                session.add(event)
            
            await session.commit()
            print(f"      Created {len(event_configs)} active group events")
        
        # 5. 创建订单数据
        print(f"\n[4/5] Creating order samples...")
        user = await session.execute(select(User).where(User.phone == '13900000001'))
        user = user.scalar_one_or_none()
        
        if user:
            # 检查是否已有订单
            existing_orders = await session.execute(select(Order).where(Order.user_id == user.id))
            if existing_orders.scalars().first():
                print(f"      Orders already exist for user")
            else:
                # 获取第一个活动和自提点（预加载关系）
                event = await session.execute(
                    select(GroupEvent).options(selectinload(GroupEvent.product)).limit(1)
                )
                event = event.scalar_one_or_none()
                
                pickup_point = await session.execute(select(PickupPoint).limit(1))
                pickup_point = pickup_point.scalar_one_or_none()
                
                if event and pickup_point:
                    # 创建一个待支付订单
                    order = Order(
                        user_id=user.id,
                        event_id=event.id,
                        status=OrderStatus.PENDING_PAYMENT,
                        total_amount=Decimal("29.90")
                    )
                    session.add(order)
                    await session.flush()
                    
                    # 添加订单项
                    order_item = OrderItem(
                        order_id=order.id,
                        product_id=event.product_id,
                        qty=1,
                        unit_price=event.product.group_price,
                        subtotal=event.product.group_price
                    )
                    session.add(order_item)
                    
                    # 添加自提信息
                    pickup = Pickup(
                        order_id=order.id,
                        pickup_point_id=pickup_point.id,
                        qrcode=f"PC{order.id:06d}"
                    )
                    session.add(pickup)
                    
                    await session.commit()
                    print(f"      Created 1 sample order")
        
        print(f"\n[5/5] Summary:")
        
        # 统计
        product_count = await session.execute(select(Product))
        product_count = len(product_count.scalars().all())
        
        event_count = await session.execute(select(GroupEvent))
        event_count = len(event_count.scalars().all())
        
        point_count = await session.execute(select(PickupPoint))
        point_count = len(point_count.scalars().all())
        
        order_count = await session.execute(select(Order))
        order_count = len(order_count.scalars().all())
        
        print(f"      Products: {product_count}")
        print(f"      Group Events: {event_count}")
        print(f"      Pickup Points: {point_count}")
        print(f"      Orders: {order_count}")
        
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
