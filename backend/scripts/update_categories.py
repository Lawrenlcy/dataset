"""更新商品品类为指定的10个"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.models.catalog import Category


# 指定的10个品类
CATEGORIES = [
    "水果鲜花",
    "蔬菜豆制品",
    "肉禽蛋",
    "海鲜水产",
    "乳品烘培",
    "熟食快手菜",
    "冻品面点",
    "酒水饮料",
    "休闲零食",
    "粮油调味",
]


async def update_categories():
    db_path = Path(__file__).parent.parent / "dev.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        print("=" * 70)
        print("更新商品品类")
        print("=" * 70)
        
        # 1. 删除所有现有品类
        print("\n[步骤 1/2] 清除现有品类...")
        await session.execute(delete(Category))
        await session.commit()
        print("  [OK] 已清除")
        
        # 2. 创建新的品类
        print("\n[步骤 2/2] 创建新品类...")
        for i, name in enumerate(CATEGORIES, 1):
            category = Category(
                name=name,
                sort=i * 10,
                is_active=True
            )
            session.add(category)
            print(f"  [OK] {i}. {name}")
        
        await session.commit()
        
        print("\n" + "=" * 70)
        print("品类更新完成！")
        print("=" * 70)
        
        # 验证
        result = await session.execute(select(Category).order_by(Category.id))
        categories = result.scalars().all()
        
        print(f"\n共有 {len(categories)} 个品类:")
        for cat in categories:
            print(f"  ID={cat.id}: {cat.name}")
        
        print("\n" + "=" * 70)
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(update_categories())
