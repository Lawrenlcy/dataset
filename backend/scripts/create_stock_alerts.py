"""
创建库存预警数据
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.models.catalog import Product, Inventory
from app.models.groupbuy import Alert, AlertType


async def create_stock_alerts():
    engine = create_async_engine("sqlite+aiosqlite:///dev.db", echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with Session() as session:
        print("=" * 60)
        print("Creating Stock Alerts...")
        print("=" * 60)
        
        # 查找所有库存低于阈值的商品
        result = await session.execute(
            select(Product, Inventory)
            .join(Inventory, Product.id == Inventory.product_id)
        )
        
        all_items = result.all()
        
        # 过滤出库存低于阈值的商品
        low_stock_items = [(p, i) for p, i in all_items if i.stock < i.low_threshold]
        
        if not low_stock_items:
            print("\nNo low stock items found. Creating some manually...")
            
            # 随机选择一些商品并降低库存
            products = await session.execute(select(Product).limit(10))
            products = products.scalars().all()
            
            low_stock_items = []
            for i, product in enumerate(products):
                if i % 3 == 0:  # 每3个商品中有1个低库存
                    inventory = await session.execute(
                        select(Inventory).where(Inventory.product_id == product.id)
                    )
                    inventory = inventory.scalar_one_or_none()
                    
                    if inventory:
                        # 设置低库存
                        inventory.stock = 5
                        inventory.low_threshold = 10
                        low_stock_items.append((product, inventory))
            
            await session.commit()
            print(f"Updated {len(low_stock_items)} products to low stock")
        
        # 删除旧的库存预警
        old_alerts = await session.execute(
            select(Alert).where(Alert.type == AlertType.STOCK_LOW)
        )
        for alert in old_alerts.scalars().all():
            await session.delete(alert)
        await session.commit()
        
        # 创建新的库存预警
        alerts_created = 0
        for product, inventory in low_stock_items:
            alert = Alert(
                product_id=product.id,
                type=AlertType.STOCK_LOW,
                message=f"当前库存 {inventory.stock} 件，低于阈值 {inventory.low_threshold} 件",
                handled=False
            )
            session.add(alert)
            alerts_created += 1
        
        await session.commit()
        
        print(f"\n[SUCCESS] Created {alerts_created} stock alerts")
        print("=" * 60)
        
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(create_stock_alerts())
