"""直接查询SQLite数据库检查团购活动的时间设置"""
import sqlite3
from datetime import datetime, timezone

# 连接到SQLite数据库
db_path = "E:\\university\\数据库研讨\\backend\\dev.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 获取前10个团购活动
cursor.execute("""
    SELECT id, start_at, end_at, status, required_qty, current_qty, product_id
    FROM group_events
    LIMIT 10
""")

now = datetime.now(timezone.utc)
print(f"当前时间（UTC）: {now}")
print(f"当前时间（本地）: {datetime.now()}")
print("\n" + "="*80)
print("团购活动时间检查")
print("="*80)

for row in cursor.fetchall():
    event_id, start_at_str, end_at_str, status, required_qty, current_qty, product_id = row
    
    # 解析时间字符串
    start_at = datetime.fromisoformat(start_at_str.replace("Z", "+00:00"))
    end_at = datetime.fromisoformat(end_at_str.replace("Z", "+00:00"))
    
    print(f"\n活动 #{event_id}:")
    print(f"  开始时间: {start_at}")
    print(f"  结束时间: {end_at}")
    print(f"  状态: {status}")
    print(f"  要求数量: {required_qty}, 当前数量: {current_qty}")
    
    # 确保是UTC时间
    if start_at.tzinfo is None:
        start_at = start_at.replace(tzinfo=timezone.utc)
    else:
        start_at = start_at.astimezone(timezone.utc)
        
    if end_at.tzinfo is None:
        end_at = end_at.replace(tzinfo=timezone.utc)
    else:
        end_at = end_at.astimezone(timezone.utc)
    
    # 检查时间范围
    if start_at > now:
        print(f"  [ERROR] 活动还未开始 (start_at > now)")
        print(f"     差值: {(start_at - now).total_seconds() / 3600:.2f} 小时")
    elif end_at < now:
        print(f"  [ERROR] 活动已结束 (end_at < now)")
        print(f"     已过: {(now - end_at).total_seconds() / 3600:.2f} 小时")
    else:
        print(f"  [OK] 活动进行中")

conn.close()
