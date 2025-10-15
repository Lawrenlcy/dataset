"""
修复数据库中团购活动的时间：将本地时间转换为UTC时间
北京时间 = UTC+8，所以需要减去8小时
"""
import sqlite3
from datetime import datetime, timezone, timedelta

# 连接到SQLite数据库
db_path = "E:\\university\\数据库研讨\\backend\\dev.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 获取所有团购活动
cursor.execute("SELECT id, start_at, end_at FROM group_events")
events = cursor.fetchall()

print(f"找到 {len(events)} 个团购活动")
print("\n开始修复时间...")

# 北京时间比UTC快8小时，所以要减去8小时
utc_offset = timedelta(hours=8)
fixed_count = 0

for event_id, start_at_str, end_at_str in events:
    # 解析时间字符串
    start_at = datetime.fromisoformat(start_at_str.replace("Z", "+00:00"))
    end_at = datetime.fromisoformat(end_at_str.replace("Z", "+00:00"))
    
    # 如果时间没有时区信息，假设是本地时间（北京时间），转换为UTC
    if start_at.tzinfo is None:
        # 本地时间减去8小时得到UTC时间
        start_at_utc = start_at - utc_offset
        end_at_utc = end_at - utc_offset
    else:
        # 如果已有时区信息，转换为UTC
        start_at_utc = start_at.astimezone(timezone.utc).replace(tzinfo=None)
        end_at_utc = end_at.astimezone(timezone.utc).replace(tzinfo=None)
    
    # 更新数据库（SQLite存储为无时区的字符串）
    cursor.execute(
        "UPDATE group_events SET start_at = ?, end_at = ? WHERE id = ?",
        (start_at_utc.isoformat(), end_at_utc.isoformat(), event_id)
    )
    fixed_count += 1
    
    print(f"活动 #{event_id}: {start_at.isoformat()} -> {start_at_utc.isoformat()}")

# 提交更改
conn.commit()
print(f"\n✓ 成功修复 {fixed_count} 个团购活动的时间")

# 验证修复结果
print("\n验证修复结果（前5个活动）：")
cursor.execute("SELECT id, start_at, end_at FROM group_events LIMIT 5")
for row in cursor.fetchall():
    event_id, start_at_str, end_at_str = row
    print(f"  活动 #{event_id}: {start_at_str} ~ {end_at_str}")

conn.close()
