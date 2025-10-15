"""检查团购活动的时间设置"""
import sys
from pathlib import Path

# 添加项目根目录到路径
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

import asyncio
from datetime import datetime, timezone
from sqlalchemy import select
from app.db.session import async_session_factory
from app.models.groupbuy import GroupEvent


async def check_event_times():
    async with async_session_factory() as session:
        # 获取前10个活动
        result = await session.execute(
            select(GroupEvent).limit(10)
        )
        events = result.scalars().all()
        
        now = datetime.now(timezone.utc)
        print(f"当前时间（UTC）: {now}")
        print(f"当前时间（本地）: {datetime.now()}")
        print("\n" + "="*80)
        print("团购活动时间检查")
        print("="*80)
        
        for event in events:
            print(f"\n活动 #{event.id}:")
            print(f"  开始时间: {event.start_at} (tzinfo={event.start_at.tzinfo})")
            print(f"  结束时间: {event.end_at} (tzinfo={event.end_at.tzinfo})")
            print(f"  状态: {event.status}")
            
            # 检查时间比较
            if event.start_at.tzinfo is None:
                start_at = event.start_at.replace(tzinfo=timezone.utc)
            else:
                start_at = event.start_at.astimezone(timezone.utc)
                
            if event.end_at.tzinfo is None:
                end_at = event.end_at.replace(tzinfo=timezone.utc)
            else:
                end_at = event.end_at.astimezone(timezone.utc)
            
            print(f"  开始时间（UTC）: {start_at}")
            print(f"  结束时间（UTC）: {end_at}")
            
            if start_at > now:
                print(f"  ❌ 活动还未开始 (start_at > now)")
            elif end_at < now:
                print(f"  ❌ 活动已结束 (end_at < now)")
            else:
                print(f"  ✅ 活动进行中")

if __name__ == "__main__":
    asyncio.run(check_event_times())
