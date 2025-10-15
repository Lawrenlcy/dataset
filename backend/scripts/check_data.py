"""检查数据库中的用户和拼团数据"""
import sqlite3
from pathlib import Path

db_path = Path(__file__).parent.parent / "dev.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=" * 60)
print("数据库数据检查报告")
print("=" * 60)

# 先查看所有表名
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()
print(f"\n数据库中的表: {[t[0] for t in tables]}\n")

# 1. 检查用户总数
cursor.execute('SELECT COUNT(*) FROM users')
total_users = cursor.fetchone()[0]
print(f"\n1. 用户总数: {total_users}")

# 2. 检查18800号段的用户
cursor.execute('''
    SELECT phone, nickname, role 
    FROM users 
    WHERE phone LIKE "18800%" 
    ORDER BY phone
''')
users_18800 = cursor.fetchall()
print(f"\n2. 号段 18800000010-18800000060 的用户数: {len(users_18800)}")
if users_18800:
    print("   前10个用户:")
    for phone, nickname, role in users_18800[:10]:
        print(f"   - {phone} | {nickname} | {role}")
    if len(users_18800) > 10:
        print(f"   ... 还有 {len(users_18800) - 10} 个用户")

# 3. 检查拼团活动
cursor.execute('''
    SELECT ge.id, p.name, ge.required_qty, ge.current_qty, ge.status
    FROM group_events ge
    JOIN products p ON ge.product_id = p.id
''')
events = cursor.fetchall()
print(f"\n3. 拼团活动总数: {len(events)}")
if events:
    print("   活动详情:")
    for event_id, product_name, required, current, status in events:
        print(f"   - 活动#{event_id}: {product_name}")
        print(f"     要求: {required}人 | 当前: {current}人 | 状态: {status}")

# 4. 检查订单和订单项
cursor.execute('''
    SELECT COUNT(*) FROM orders
''')
total_orders = cursor.fetchone()[0]
print(f"\n4. 订单总数: {total_orders}")

# 5. 检查每个拼团活动的参与用户
cursor.execute('''
    SELECT ge.id, p.name, ge.current_qty, COUNT(DISTINCT o.user_id) as user_count
    FROM group_events ge
    JOIN products p ON ge.product_id = p.id
    LEFT JOIN orders o ON ge.id = o.event_id
    GROUP BY ge.id
''')
event_users = cursor.fetchall()
print(f"\n5. 每个拼团活动的实际参与用户数:")
if event_users:
    for event_id, product_name, current_qty, user_count in event_users:
        status = "[OK]" if user_count > 0 and current_qty > 0 else "[WARN]"
        print(f"   {status} 活动#{event_id}: {product_name}")
        print(f"     声明进度: {current_qty}人 | 实际参与用户: {user_count}人")
        if current_qty > 0 and user_count == 0:
            print(f"     [WARNING] 有进度但无实际用户！")

# 6. 检查订单详情
cursor.execute('''
    SELECT o.id, u.phone, u.nickname, ge.id as event_id, p.name, o.status
    FROM orders o
    JOIN users u ON o.user_id = u.id
    LEFT JOIN group_events ge ON o.event_id = ge.id
    LEFT JOIN products p ON ge.product_id = p.id
    ORDER BY o.id DESC
    LIMIT 20
''')
orders = cursor.fetchall()
if orders:
    print(f"\n6. 最近的20个订单:")
    for order_id, phone, nickname, event_id, product, status in orders:
        print(f"   - 订单#{order_id}: {phone} ({nickname})")
        if event_id:
            print(f"     拼团活动#{event_id}: {product} | {status}")
        else:
            print(f"     无关联拼团活动 | {status}")

print("\n" + "=" * 60)
print("检查完成")
print("=" * 60)

conn.close()
