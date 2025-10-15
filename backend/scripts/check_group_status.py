"""检查拼团活动状态和订单支付情况"""
import sqlite3
from pathlib import Path

db_path = Path(__file__).parent.parent / "dev.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=" * 70)
print("拼团活动状态检查")
print("=" * 70)

# 检查所有拼团活动
cursor.execute('''
    SELECT id, product_id, required_qty, current_qty, status
    FROM group_events
    ORDER BY id
''')
events = cursor.fetchall()

print(f"\n共有 {len(events)} 个拼团活动:\n")

for event_id, product_id, required, current, status in events:
    # 获取商品名称
    cursor.execute('SELECT name FROM products WHERE id = ?', (product_id,))
    product_result = cursor.fetchone()
    product_name = product_result[0] if product_result else '未知商品'
    
    # 获取该活动的所有订单
    cursor.execute('''
        SELECT id, user_id, status, pay_channel, total_amount
        FROM orders
        WHERE event_id = ?
        ORDER BY id
    ''', (event_id,))
    orders = cursor.fetchall()
    
    # 统计已支付订单数量
    paid_orders = [o for o in orders if o[3]]  # pay_channel 不为空表示已支付
    paid_count = len(paid_orders)
    
    print(f"活动 #{event_id}: {product_name}")
    print(f"  状态: {status}")
    print(f"  要求人数: {required}")
    print(f"  current_qty: {current}")
    print(f"  订单总数: {len(orders)}")
    print(f"  已支付订单数: {paid_count}")
    
    if paid_count >= required:
        print(f"  [OK] 已支付订单数达标，应为'已成团'状态")
    else:
        print(f"  [WARN] 已支付订单数不足 (差 {required - paid_count} 个)")
    
    # 显示订单详情
    if orders:
        print(f"  订单详情:")
        for order_id, user_id, order_status, pay_channel, amount in orders[:5]:
            paid_mark = "[PAID]" if pay_channel else "[UNPAID]"
            print(f"    {paid_mark} 订单#{order_id} - 用户{user_id} - {order_status} - {amount}元")
        if len(orders) > 5:
            print(f"    ... 还有 {len(orders) - 5} 个订单")
    print()

print("=" * 70)
conn.close()
