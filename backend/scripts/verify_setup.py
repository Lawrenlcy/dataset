"""验证团长、自提点和商品设置"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import selectinload
from app.models.user import User
from app.models.leader import Leader
from app.models.catalog import Product, Category
from app.models.groupbuy import PickupPoint


async def verify():
    db_path = Path(__file__).parent.parent / "dev.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        print("=" * 70)
        print("验证团长、自提点和商品设置")
        print("=" * 70)
        
        # 1. 验证团长
        print("\n[1] 团长信息:")
        result = await session.execute(
            select(Leader)
            .options(selectinload(Leader.user))
            .order_by(Leader.id)
        )
        leaders = result.scalars().all()
        
        for leader in leaders:
            print(f"  - {leader.name} (手机: {leader.user.phone})")
        
        print(f"\n  共 {len(leaders)} 个团长")
        
        # 2. 验证自提点
        print("\n[2] 自提点信息:")
        for leader in leaders:
            result = await session.execute(
                select(PickupPoint)
                .where(PickupPoint.leader_id == leader.id)
                .order_by(PickupPoint.id)
            )
            points = result.scalars().all()
            
            print(f"\n  {leader.name}:")
            for point in points:
                print(f"    - {point.name}")
                print(f"      {point.address}")
            
            if len(points) != 3:
                print(f"    [警告] 应该有3个自提点，实际有{len(points)}个")
        
        # 3. 验证商品
        print("\n[3] 商品信息:")
        
        # 获取品类
        result = await session.execute(select(Category))
        categories = result.scalars().all()
        category_map = {cat.id: cat.name for cat in categories}
        
        for leader in leaders:
            result = await session.execute(
                select(Product)
                .where(Product.leader_id == leader.id)
                .order_by(Product.id)
            )
            products = result.scalars().all()
            
            print(f"\n  {leader.name}:")
            print(f"    商品总数: {len(products)}")
            
            # 按品类统计
            category_count = {}
            for product in products:
                cat_name = category_map.get(product.category_id, "未分类")
                category_count[cat_name] = category_count.get(cat_name, 0) + 1
                
                # 验证商品名称前缀
                if not product.name.startswith(f"#{leader.name}"):
                    print(f"    [警告] 商品 '{product.name}' 缺少团长前缀")
            
            print(f"    品类分布:")
            for cat_name, count in sorted(category_count.items()):
                print(f"      - {cat_name}: {count}个")
            
            if len(products) != 20:
                print(f"    [警告] 应该有20个商品，实际有{len(products)}个")
        
        # 4. 总结
        print("\n" + "=" * 70)
        print("验证总结")
        print("=" * 70)
        
        total_points = await session.execute(select(PickupPoint))
        total_points = len(total_points.scalars().all())
        
        total_products = await session.execute(select(Product))
        total_products = len(total_products.scalars().all())
        
        print(f"\n  团长总数: {len(leaders)}")
        print(f"  自提点总数: {total_points} (预期: 12)")
        print(f"  商品总数: {total_products} (预期: 80)")
        
        if len(leaders) == 4 and total_points == 12 and total_products == 80:
            print("\n  [OK] 所有数据验证通过！")
        else:
            print("\n  [警告] 数据数量与预期不符")
        
        print("\n" + "=" * 70)
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(verify())
