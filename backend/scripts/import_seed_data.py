"""导入seed.sql数据（仅SQLite适用）"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from app.db.session import async_session_factory
from app.models.catalog import Product, Category, Inventory, ProductStatus


# 精选商品数据
PRODUCTS_DATA = [
    # 生鲜果蔬
    (6, '烟台红富士苹果 5斤装', 39.90, 29.90, 'on'),
    (6, '海南金煌芒果 3斤', 45.00, 35.00, 'on'),
    (6, '新疆阿克苏苹果 10斤', 68.00, 55.00, 'on'),
    (6, '越南进口红心火龙果 4个装', 32.80, 25.80, 'on'),
    (6, '智利进口车厘子 1kg', 128.00, 98.00, 'on'),
    (7, '有机西红柿 500g', 12.80, 9.80, 'on'),
    (7, '新鲜黄瓜 1kg', 8.50, 6.50, 'on'),
    (7, '农家土豆 5斤', 15.00, 12.00, 'on'),
    (7, '有机生菜 2颗', 9.90, 7.90, 'on'),
    (7, '精选西兰花 500g', 11.50, 8.50, 'on'),
    
    # 肉禽蛋品
    (8, '五花肉 500g', 28.00, 22.00, 'on'),
    (8, '精品猪前腿肉 1kg', 52.00, 42.00, 'on'),
    (8, '新鲜排骨 1kg', 68.00, 55.00, 'on'),
    (9, '土鸡全鸡 1只约1.5kg', 88.00, 68.00, 'on'),
    (9, '鸡翅中 500g', 32.00, 25.00, 'on'),
    (9, '鸭腿 1kg', 38.00, 29.00, 'on'),
    (10, '新鲜草鸡蛋 30枚', 38.00, 29.90, 'on'),
    (10, '土鸡蛋 20枚礼盒装', 56.00, 45.00, 'on'),
    (10, '鹌鹑蛋 50枚', 18.00, 14.50, 'on'),
    
    # 粮油调味
    (11, '五常大米 5kg', 65.00, 52.00, 'on'),
    (11, '东北珍珠米 10kg', 88.00, 72.00, 'on'),
    (11, '泰国香米 5kg', 78.00, 62.00, 'on'),
    (12, '金龙鱼食用油 5L', 88.00, 72.00, 'on'),
    (12, '鲁花花生油 5L', 158.00, 128.00, 'on'),
    (12, '橄榄油 750ml', 98.00, 78.00, 'on'),
    (13, '海天酱油 500ml', 12.50, 9.90, 'on'),
    (13, '老干妈香辣酱 280g', 8.80, 6.80, 'on'),
    (13, '太太乐鸡精 200g', 15.00, 11.80, 'on'),
    
    # 日用百货
    (14, '维达抽纸 3提装', 42.00, 32.00, 'on'),
    (14, '心相印卷纸 27卷', 58.00, 45.00, 'on'),
    (14, '清风湿巾 80抽×5包', 35.00, 27.00, 'on'),
    (15, '奥妙洗衣液 3kg', 68.00, 52.00, 'on'),
    (15, '威露士消毒液 1L', 28.00, 22.00, 'on'),
    (15, '舒肤佳香皂 5块装', 22.00, 17.00, 'on'),
    
    # 休闲零食
    (16, '三只松鼠每日坚果 30袋', 128.00, 98.00, 'on'),
    (16, '百草味碧根果 500g', 58.00, 45.00, 'on'),
    (16, '良品铺子夏威夷果 200g', 48.00, 38.00, 'on'),
    (17, '费列罗巧克力 16粒装', 68.00, 55.00, 'on'),
    (17, '德芙丝滑牛奶巧克力 252g', 42.00, 32.00, 'on'),
    (17, '旺旺大礼包', 88.00, 68.00, 'on'),
    (18, '三牛饼干礼盒', 52.00, 39.90, 'on'),
    (18, '奥利奥原味饼干 466g', 28.00, 22.00, 'on'),
    (18, '达能王子饼干 360g', 25.00, 19.00, 'on'),
    
    # 补充商品
    (6, '云南沃柑 3斤装', 28.00, 22.00, 'on'),
    (6, '山东大樱桃 500g', 48.00, 38.00, 'on'),
    (6, '新疆哈密瓜 1个约2kg', 35.00, 28.00, 'on'),
    (7, '山东白菜 1颗', 8.00, 6.00, 'on'),
    (7, '胡萝卜 1kg', 9.00, 7.00, 'on'),
    (8, '牛腩 500g', 48.00, 38.00, 'on'),
    (8, '牛肉卷 500g', 52.00, 42.00, 'on'),
    (9, '鸡胸肉 1kg', 35.00, 28.00, 'on'),
    (9, '鸡腿 1kg', 32.00, 25.00, 'on'),
    (11, '面粉 5kg', 35.00, 28.00, 'on'),
    (11, '挂面 1kg', 18.00, 14.00, 'on'),
    (12, '玉米油 5L', 75.00, 60.00, 'on'),
    (12, '菜籽油 5L', 68.00, 55.00, 'on'),
    (16, '核桃仁 250g', 35.00, 28.00, 'on'),
    (16, '开心果 200g', 42.00, 32.00, 'on'),
    (17, '巧克力礼盒 500g', 88.00, 68.00, 'on'),
    (18, '曲奇饼干 500g', 38.00, 28.00, 'on'),
]


async def import_seed_data():
    """导入种子数据"""
    async with async_session_factory() as session:
        # 先清空旧数据
        print("Clearing old data...")
        tables = ['inventories', 'products', 'categories']
        for table in tables:
            await session.execute(text(f"DELETE FROM {table}"))
        print("  - Old data cleared")
        
        print("\nImporting categories...")
        
        # 导入分类
        categories = [
            (1, '生鲜', None, 1, True),
            (2, '食品', None, 2, True),
            (3, '日用', None, 3, True),
            (4, '水果', 1, 1, True),
            (5, '蔬菜', 1, 2, True),
            (6, '水果精选', 4, 1, True),
            (7, '蔬菜精选', 5, 1, True),
            (8, '猪肉', 1, 3, True),
            (9, '禽类', 1, 4, True),
            (10, '蛋品', 1, 5, True),
            (11, '米面', 2, 1, True),
            (12, '食用油', 2, 2, True),
            (13, '调味品', 2, 3, True),
            (14, '纸品', 3, 1, True),
            (15, '清洁', 3, 2, True),
            (16, '坚果', 2, 4, True),
            (17, '巧克力', 2, 5, True),
            (18, '饼干糕点', 2, 6, True),
        ]
        
        for cat_id, name, parent_id, sort, is_active in categories:
            await session.execute(text(
                "INSERT INTO categories (id, name, parent_id, sort, is_active) "
                "VALUES (:id, :name, :parent_id, :sort, :is_active)"
            ), {"id": cat_id, "name": name, "parent_id": parent_id, "sort": sort, "is_active": is_active})
        
        print(f"  - Imported {len(categories)} categories")
        
        # 导入商品
        print("Importing products...")
        for category_id, name, price, group_price, status in PRODUCTS_DATA:
            # 使用ORM模型创建商品
            product = Product(
                category_id=category_id,
                name=name,
                price=price,
                group_price=group_price,
                status=ProductStatus(status)
            )
            session.add(product)
            await session.flush()  # 获取product.id
            
            # 创建库存记录
            inventory = Inventory(
                product_id=product.id,
                stock=100,
                low_threshold=10,
                locked_qty=0
            )
            session.add(inventory)
        
        print(f"  - Imported {len(PRODUCTS_DATA)} products")
        print(f"  - Created {len(PRODUCTS_DATA)} inventory records")
        
        await session.commit()
        print("\n[OK] Seed data imported successfully!")
        print("\nProducts imported:")
        print("- Fresh Fruits & Vegetables: 15")
        print("- Meat & Eggs: 9")
        print("- Grains & Oils: 9")
        print("- Daily Supplies: 6")
        print("- Snacks: 9")
        print("- Others: 12")
        print(f"Total: {len(PRODUCTS_DATA)} products")


if __name__ == "__main__":
    asyncio.run(import_seed_data())
