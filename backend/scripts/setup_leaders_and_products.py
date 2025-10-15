"""
为4个团长设置名称、自提点和商品
1. 更新团长名称：梁团长、陈团长、杨团长、赵团长
2. 为每个团长生成3个自提点
3. 为每个团长生成20个商品（共80个），商品名称前加团长前缀
"""
import asyncio
import sys
from pathlib import Path
from decimal import Decimal
import random

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload
from app.models.user import User
from app.models.leader import Leader
from app.models.catalog import Product, Category, Inventory, ProductStatus
from app.models.groupbuy import PickupPoint, GroupEvent, Order, OrderStatus, GroupStatus, OrderItem, Pickup
from datetime import datetime, timedelta, timezone

# 团长信息
LEADERS = [
    {"phone": "18800000001", "nickname": "梁团长", "name": "梁团长"},
    {"phone": "18800000002", "nickname": "陈团长", "name": "陈团长"},
    {"phone": "18800000003", "nickname": "杨团长", "name": "杨团长"},
    {"phone": "18800000004", "nickname": "赵团长", "name": "赵团长"},
]

# 各团长的地址（每人3个）- 东南大学九龙湖校区
ADDRESSES = {
    "梁团长": [
        ("梁团长的地址1", "东南大学九龙湖校区 图书馆"),
        ("梁团长的地址2", "东南大学九龙湖校区 行政楼"),
        ("梁团长的地址3", "东南大学九龙湖校区 教学楼一"),
    ],
    "陈团长": [
        ("陈团长的地址1", "东南大学九龙湖校区 教学楼二"),
        ("陈团长的地址2", "东南大学九龙湖校区 计算机科学与工程学院楼"),
        ("陈团长的地址3", "东南大学九龙湖校区 土木工程学院楼"),
    ],
    "杨团长": [
        ("杨团长的地址1", "东南大学九龙湖校区 理学院南楼"),
        ("杨团长的地址2", "东南大学九龙湖校区 创新创业中心"),
        ("杨团长的地址3", "东南大学九龙湖校区 学术交流中心 A 座"),
    ],
    "赵团长": [
        ("赵团长的地址1", "东南大学九龙湖校区 体育馆"),
        ("赵团长的地址2", "东南大学九龙湖校区 学生宿舍 12 栋"),
        ("赵团长的地址3", "东南大学九龙湖校区 科研楼 B 座"),
    ],
}

# 商品数据（按品类分类）- 10个品类
PRODUCTS_BY_CATEGORY = {
    "水果鲜花": [  # category_id=1
        ("烟台红富士苹果 5斤装", 39.90, 29.90),
        ("海南金煌芒果 3斤", 45.00, 35.00),
        ("新疆阿克苏苹果 10斤", 68.00, 55.00),
        ("云南玫瑰鲜花 10支装", 88.00, 68.00),
        ("智利车厘子 1kg", 98.00, 78.00),
    ],
    "蔬菜豆制品": [  # category_id=2
        ("有机西红柿 500g", 12.80, 9.80),
        ("新鲜黄瓜 1kg", 8.50, 6.50),
        ("农家土豆 5斤", 15.00, 12.00),
        ("有机菠菜 500g", 9.80, 7.80),
        ("优质豆腐 500g", 6.80, 5.50),
    ],
    "肉禽蛋": [  # category_id=3
        ("五花肉 500g", 28.00, 22.00),
        ("鸡翅中 500g", 32.00, 25.00),
        ("猪前腿肉 1kg", 52.00, 42.00),
        ("新鲜草鸡蛋 30枚", 38.00, 29.90),
        ("优质鸭蛋 20枚", 32.00, 25.00),
    ],
    "海鲜水产": [  # category_id=4
        ("鲜活基围虾 500g", 58.00, 45.00),
        ("挪威三文鱼 300g", 68.00, 52.00),
        ("舟山带鱼 500g", 42.00, 32.00),
        ("新鲜花蛤 1kg", 28.00, 22.00),
    ],
    "乳品烘培": [  # category_id=5
        ("蒙牛纯牛奶 250ml×12", 48.00, 38.00),
        ("伊利酸奶 100g×12", 35.00, 28.00),
        ("安佳黄油 227g", 35.00, 28.00),
        ("法式羊角面包 6个装", 28.00, 22.00),
        ("全麦吐司 500g", 18.00, 14.00),
    ],
    "熟食快手菜": [  # category_id=6
        ("盐水鸭 半只", 35.00, 28.00),
        ("酱牛肉 200g", 42.00, 32.00),
        ("梅菜扣肉 300g", 28.00, 22.00),
        ("手撕鸡 半只", 32.00, 25.00),
    ],
    "冻品面点": [  # category_id=7
        ("速冻水饺 500g", 18.00, 14.00),
        ("手工馒头 10个", 12.00, 9.00),
        ("速冻汤圆 500g", 15.00, 12.00),
        ("手抓饼 10片", 22.00, 18.00),
    ],
    "酒水饮料": [  # category_id=8
        ("青岛啤酒 330ml×12", 48.00, 38.00),
        ("可口可乐 330ml×24", 52.00, 42.00),
        ("农夫山泉 550ml×12", 28.00, 22.00),
        ("红牛功能饮料 250ml×6", 38.00, 29.90),
    ],
    "休闲零食": [  # category_id=9
        ("三只松鼠每日坚果 30袋", 128.00, 98.00),
        ("百草味碧根果 500g", 58.00, 45.00),
        ("旺旺大礼包", 88.00, 68.00),
        ("奥利奥饼干 466g", 28.00, 22.00),
    ],
    "粮油调味": [  # category_id=10
        ("五常大米 5kg", 65.00, 52.00),
        ("金龙鱼食用油 5L", 88.00, 72.00),
        ("海天酱油 500ml", 12.50, 9.90),
        ("老干妈香辣酱 280g", 8.80, 6.80),
    ],
}


async def setup_leaders_and_products():
    db_path = Path(__file__).parent.parent / "dev.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        print("=" * 70)
        print("设置团长、自提点和商品数据")
        print("=" * 70)
        
        # 1. 更新团长信息
        print("\n[步骤 1/5] 更新团长信息...")
        for leader_info in LEADERS:
            user = await session.execute(
                select(User).where(User.phone == leader_info["phone"])
            )
            user = user.scalar_one_or_none()
            
            if user:
                user.nickname = leader_info["nickname"]
                
                leader = await session.execute(
                    select(Leader).where(Leader.user_id == user.id)
                )
                leader = leader.scalar_one_or_none()
                
                if leader:
                    leader.name = leader_info["name"]
                    print(f"  [OK] 更新: {leader_info['phone']} -> {leader_info['name']}")
        
        await session.commit()
        
        # 2. 清除现有自提点
        print("\n[步骤 2/5] 清除现有自提点...")
        await session.execute(delete(PickupPoint))
        await session.commit()
        print("  [OK] 已清除")
        
        # 3. 为每个团长创建3个自提点
        print("\n[步骤 3/5] 创建自提点...")
        for leader_info in LEADERS:
            user = await session.execute(
                select(User).where(User.phone == leader_info["phone"])
            )
            user = user.scalar_one_or_none()
            
            if user:
                leader = await session.execute(
                    select(Leader).where(Leader.user_id == user.id)
                )
                leader = leader.scalar_one_or_none()
                
                if leader:
                    leader_name = leader_info["name"]
                    addresses = ADDRESSES[leader_name]
                    
                    for name, address in addresses:
                        point = PickupPoint(
                            leader_id=leader.id,
                            name=name,
                            address=address
                        )
                        session.add(point)
                    
                    print(f"  [OK] 为 {leader_name} 创建了 {len(addresses)} 个自提点")
        
        await session.commit()
        
        # 4. 清除现有商品和拼团活动
        print("\n[步骤 4/5] 清除现有商品和拼团活动...")
        await session.execute(delete(GroupEvent))
        await session.execute(delete(Inventory))
        await session.execute(delete(Product))
        await session.commit()
        print("  [OK] 已清除")
        
        # 5. 为每个团长创建20个商品
        print("\n[步骤 5/5] 创建商品...")
        
        # 获取品类映射
        categories = await session.execute(select(Category))
        categories = categories.scalars().all()
        category_map = {cat.name: cat.id for cat in categories}
        
        # 准备商品池
        all_products = []
        for category_name, products in PRODUCTS_BY_CATEGORY.items():
            for product_data in products:
                all_products.append((category_name, product_data))
        
        # 为每个团长创建20个商品
        for leader_info in LEADERS:
            user = await session.execute(
                select(User).where(User.phone == leader_info["phone"])
            )
            user = user.scalar_one_or_none()
            
            if user:
                leader = await session.execute(
                    select(Leader).where(Leader.user_id == user.id)
                )
                leader = leader.scalar_one_or_none()
                
                if leader:
                    leader_name = leader_info["name"]
                    
                    # 随机选择20个商品
                    selected = random.sample(all_products, 20)
                    
                    for category_name, (product_name, price, group_price) in selected:
                        # 商品名称前加团长前缀
                        full_name = f"#{leader_name} {product_name}"
                        
                        # 获取品类ID
                        category_id = category_map.get(category_name)
                        if not category_id:
                            # 如果品类不存在，使用默认品类
                            category_id = 6
                        
                        product = Product(
                            category_id=category_id,
                            leader_id=leader.id,
                            name=full_name,
                            price=Decimal(str(price)),
                            group_price=Decimal(str(group_price)),
                            status=ProductStatus.ON
                        )
                        session.add(product)
                        await session.flush()
                        
                        # 创建库存
                        inventory = Inventory(
                            product_id=product.id,
                            stock=100,
                            low_threshold=10
                        )
                        session.add(inventory)
                    
                    print(f"  [OK] 为 {leader_name} 创建了 20 个商品")
        
        await session.commit()
        
        # 6. 为每个团长创建拼团活动和测试订单
        print("\n[步骤 6/6] 创建拼团活动和测试订单...")
        
        # 获取所有团长
        leaders_result = await session.execute(
            select(Leader).options(selectinload(Leader.user))
        )
        all_leaders = leaders_result.scalars().all()
        
        # 获取测试用户（18800000010-18800000059）
        test_users_result = await session.execute(
            select(User).where(User.phone >= '18800000010', User.phone <= '18800000059')
        )
        test_users = test_users_result.scalars().all()
        
        if len(test_users) == 0:
            print("  [警告] 没有找到测试用户，跳过订单创建")
        else:
            print(f"  找到 {len(test_users)} 个测试用户")
            
            for leader in all_leaders:
                # 获取该团长的商品（为大部分商品创建活动，留2-3个没有活动）
                result = await session.execute(
                    select(Product).where(Product.leader_id == leader.id)
                )
                leader_products = result.scalars().all()
                
                # 为大部分商品创建活动（80%的商品有活动）
                products_with_events = random.sample(leader_products, min(16, len(leader_products)))
                
                if not leader_products:
                    continue
                
                # 获取该团长的自提点
                result = await session.execute(
                    select(PickupPoint).where(PickupPoint.leader_id == leader.id)
                )
                leader_points = result.scalars().all()
                
                if not leader_points:
                    continue
                
                # 为选中的商品创建拼团活动
                for i, product in enumerate(products_with_events):
                    # 随机设置拼团要求人数
                    required_qty = random.choice([5, 8, 10, 12, 15])
                    
                    # 创建拼团活动
                    event = GroupEvent(
                        leader_id=leader.id,
                        product_id=product.id,
                        required_qty=required_qty,
                        current_qty=0,
                        limit_per_user=3,
                        status=GroupStatus.PENDING,
                        start_at=datetime.now(timezone.utc),
                        end_at=datetime.now(timezone.utc) + timedelta(days=7)
                    )
                    session.add(event)
                    await session.flush()
                    
                    # 为该活动创建订单（随机选择用户）
                    # 随机决定订单数量：有些快满了，有些刚开始，有些已满
                    order_strategy = random.choice(['almost_full', 'just_started', 'full', 'medium'])
                    
                    if order_strategy == 'almost_full':
                        # 快满团：已有80-95%的订单
                        num_orders = int(required_qty * random.uniform(0.8, 0.95))
                    elif order_strategy == 'just_started':
                        # 刚开始：只有20-40%的订单
                        num_orders = int(required_qty * random.uniform(0.2, 0.4))
                    elif order_strategy == 'full':
                        # 已满团：订单数>=要求人数
                        num_orders = required_qty + random.randint(0, 3)
                    else:  # medium
                        # 中等进度：50-70%的订单
                        num_orders = int(required_qty * random.uniform(0.5, 0.7))
                    
                    num_orders = max(1, min(num_orders, len(test_users)))
                    selected_users = random.sample(test_users, num_orders)
                    
                    for j, user in enumerate(selected_users):
                        qty = 1  # 每个订单1件，简化计算
                        amount = float(product.group_price) * qty
                        pickup_point = random.choice(leader_points)
                        
                        # 85%的订单已支付，15%待支付
                        is_paid = random.random() < 0.85
                        
                        if is_paid:
                            # 已支付订单
                            pay_channel = random.choice(['wechat', 'alipay'])
                            order = Order(
                                user_id=user.id,
                                event_id=event.id,
                                total_amount=Decimal(str(amount)),
                                status=OrderStatus.PENDING_GROUP,
                                pay_channel=pay_channel,
                                pay_reference=f'{pay_channel.upper()}{random.randint(100000, 999999)}'
                            )
                            event.current_qty += qty
                        else:
                            # 待支付订单
                            order = Order(
                                user_id=user.id,
                                event_id=event.id,
                                total_amount=Decimal(str(amount)),
                                status=OrderStatus.PENDING_PAYMENT,
                                pay_channel=None,
                                pay_reference=None
                            )
                        
                        session.add(order)
                        await session.flush()
                        
                        # 创建订单项
                        order_item = OrderItem(
                            order_id=order.id,
                            product_id=product.id,
                            qty=qty,
                            unit_price=product.group_price,
                            subtotal=Decimal(str(amount))
                        )
                        session.add(order_item)
                        
                        # 创建取货信息
                        import hashlib
                        qrcode = hashlib.md5(f"{order.id}-{user.id}".encode()).hexdigest()[:16]
                        pickup = Pickup(
                            order_id=order.id,
                            qrcode=qrcode,
                            pickup_point_id=pickup_point.id
                        )
                        session.add(pickup)
                    
                
                print(f"  [OK] 为 {leader.name} 创建了 {len(products_with_events)} 个活动（共{len(leader_products)}个商品）")
        
        await session.commit()
        
        print("\n" + "=" * 70)
        print("设置完成！")
        print("=" * 70)
        
        # 统计
        leader_count = len(LEADERS)
        point_count = await session.execute(select(PickupPoint))
        point_count = len(point_count.scalars().all())
        product_count = await session.execute(select(Product))
        product_count = len(product_count.scalars().all())
        event_count = await session.execute(select(GroupEvent))
        event_count = len(event_count.scalars().all())
        order_count = await session.execute(select(Order))
        order_count = len(order_count.scalars().all())
        
        print(f"\n统计信息:")
        print(f"  - 团长数: {leader_count}")
        print(f"  - 自提点总数: {point_count} (每团长3个)")
        print(f"  - 商品总数: {product_count} (每团长20个)")
        print(f"  - 拼团活动: {event_count}")
        print(f"  - 测试订单: {order_count}")
        
        print("\n" + "=" * 70)
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(setup_leaders_and_products())
