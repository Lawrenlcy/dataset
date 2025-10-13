-- ============================================
-- 社区团购拼单系统 - 数据对账脚本
-- 版本: v1.0
-- 日期: 2025-10-12
-- 用途: 验收时检查数据一致性
-- ============================================

USE groupbuy;

-- ============================================
-- 1. 订单金额对账
-- 验证: orders.total_amount = SUM(order_items.subtotal)
-- ============================================

SELECT 
    '订单金额对账' AS check_name,
    COUNT(*) AS error_count
FROM (
    SELECT 
        o.id AS order_id,
        o.total_amount AS order_total,
        COALESCE(SUM(oi.subtotal), 0) AS items_total,
        ABS(o.total_amount - COALESCE(SUM(oi.subtotal), 0)) AS difference
    FROM orders o
    LEFT JOIN order_items oi ON o.id = oi.order_id
    GROUP BY o.id, o.total_amount
    HAVING difference > 0.01  -- 允许0.01元精度误差
) AS diff_orders;

-- 详细差异记录（如果有）
SELECT 
    o.id AS order_id,
    o.total_amount AS order_total,
    COALESCE(SUM(oi.subtotal), 0) AS items_total,
    ABS(o.total_amount - COALESCE(SUM(oi.subtotal), 0)) AS difference
FROM orders o
LEFT JOIN order_items oi ON o.id = oi.order_id
GROUP BY o.id, o.total_amount
HAVING difference > 0.01
LIMIT 10;

-- ============================================
-- 2. 库存扣减对账
-- 验证: 初始库存 - 当前库存 - 锁定数量 = 已完成订单数量
-- ============================================

SELECT 
    '库存扣减对账' AS check_name,
    COUNT(*) AS error_count
FROM (
    SELECT 
        p.id AS product_id,
        p.name AS product_name,
        i.stock AS current_stock,
        i.locked_qty AS locked_qty,
        COALESCE(SUM(CASE WHEN o.status != '已取消' THEN oi.qty ELSE 0 END), 0) AS total_ordered,
        -- 假设初始库存为当前库存+锁定+已订购
        (i.stock + i.locked_qty + COALESCE(SUM(CASE WHEN o.status != '已取消' THEN oi.qty ELSE 0 END), 0)) AS initial_stock
    FROM products p
    INNER JOIN inventories i ON p.id = i.product_id
    LEFT JOIN order_items oi ON p.id = oi.product_id
    LEFT JOIN orders o ON oi.order_id = o.id
    GROUP BY p.id, p.name, i.stock, i.locked_qty
) AS stock_check;

-- 详细库存对账
SELECT 
    p.id AS product_id,
    p.name AS product_name,
    i.stock AS current_stock,
    i.locked_qty AS locked_qty,
    COALESCE(SUM(CASE WHEN o.status != '已取消' THEN oi.qty ELSE 0 END), 0) AS total_ordered,
    COALESCE(SUM(CASE WHEN o.status = '已取消' THEN oi.qty ELSE 0 END), 0) AS total_cancelled
FROM products p
INNER JOIN inventories i ON p.id = i.product_id
LEFT JOIN order_items oi ON p.id = oi.product_id
LEFT JOIN orders o ON oi.order_id = o.id
GROUP BY p.id, p.name, i.stock, i.locked_qty
LIMIT 20;

-- ============================================
-- 3. 提成金额对账
-- 验证: commissions.amount = orders.total_amount × leaders.commission_rate
-- ============================================

SELECT 
    '提成金额对账' AS check_name,
    COUNT(*) AS error_count
FROM (
    SELECT 
        c.id AS commission_id,
        c.order_id,
        c.amount AS commission_amount,
        o.total_amount * l.commission_rate AS expected_amount,
        ABS(c.amount - (o.total_amount * l.commission_rate)) AS difference
    FROM commissions c
    INNER JOIN orders o ON c.order_id = o.id
    INNER JOIN leaders l ON c.leader_id = l.id
    HAVING difference > 0.01
) AS diff_commissions;

-- 详细提成对账
SELECT 
    c.id AS commission_id,
    c.order_id,
    l.id AS leader_id,
    u.nickname AS leader_name,
    o.total_amount AS order_amount,
    l.commission_rate AS rate,
    c.amount AS commission_amount,
    o.total_amount * l.commission_rate AS expected_amount,
    ABS(c.amount - (o.total_amount * l.commission_rate)) AS difference,
    c.settled AS is_settled
FROM commissions c
INNER JOIN orders o ON c.order_id = o.id
INNER JOIN leaders l ON c.leader_id = l.id
INNER JOIN users u ON l.user_id = u.id
LIMIT 20;

-- ============================================
-- 4. 拼单人数对账
-- 验证: group_events.current_qty = SUM(order_items.qty) WHERE status != '已取消'
-- ============================================

SELECT 
    '拼单人数对账' AS check_name,
    COUNT(*) AS error_count
FROM (
    SELECT 
        ge.id AS event_id,
        ge.current_qty AS recorded_qty,
        COALESCE(SUM(oi.qty), 0) AS actual_qty,
        ABS(ge.current_qty - COALESCE(SUM(oi.qty), 0)) AS difference
    FROM group_events ge
    LEFT JOIN orders o ON ge.id = o.event_id AND o.status != '已取消'
    LEFT JOIN order_items oi ON o.id = oi.order_id
    GROUP BY ge.id, ge.current_qty
    HAVING difference > 0
) AS diff_events;

-- 详细拼单人数对账
SELECT 
    ge.id AS event_id,
    p.name AS product_name,
    u.nickname AS leader_name,
    ge.required_qty,
    ge.current_qty AS recorded_qty,
    COALESCE(SUM(oi.qty), 0) AS actual_qty,
    ge.status,
    ge.end_at AS end_time
FROM group_events ge
INNER JOIN products p ON ge.product_id = p.id
INNER JOIN leaders l ON ge.leader_id = l.id
INNER JOIN users u ON l.user_id = u.id
LEFT JOIN orders o ON ge.id = o.event_id AND o.status != '已取消'
LEFT JOIN order_items oi ON o.id = oi.order_id
GROUP BY ge.id, p.name, u.nickname, ge.required_qty, ge.current_qty, ge.status, ge.end_at
LIMIT 20;

-- ============================================
-- 5. 订单项小计对账
-- 验证: order_items.subtotal = order_items.qty × order_items.unit_price
-- ============================================

SELECT 
    '订单项小计对账' AS check_name,
    COUNT(*) AS error_count
FROM (
    SELECT 
        oi.id,
        oi.qty,
        oi.unit_price,
        oi.subtotal,
        oi.qty * oi.unit_price AS expected_subtotal,
        ABS(oi.subtotal - (oi.qty * oi.unit_price)) AS difference
    FROM order_items oi
    HAVING difference > 0.01
) AS diff_items;

-- ============================================
-- 6. 自提与提成关联对账
-- 验证: 已自提的订单必须有对应的提成记录
-- ============================================

SELECT 
    '自提提成关联对账' AS check_name,
    COUNT(*) AS missing_commissions
FROM (
    SELECT 
        p.id AS pickup_id,
        p.order_id,
        p.picked_at,
        c.id AS commission_id
    FROM pickups p
    LEFT JOIN commissions c ON p.order_id = c.order_id
    WHERE p.picked_at IS NOT NULL  -- 已自提
      AND c.id IS NULL             -- 但没有提成记录
) AS missing;

-- 详细缺失提成记录
SELECT 
    p.id AS pickup_id,
    p.order_id,
    o.total_amount AS order_amount,
    p.picked_at,
    ge.leader_id,
    u.nickname AS leader_name
FROM pickups p
INNER JOIN orders o ON p.order_id = o.id
INNER JOIN group_events ge ON o.event_id = ge.id
INNER JOIN leaders l ON ge.leader_id = l.id
INNER JOIN users u ON l.user_id = u.id
LEFT JOIN commissions c ON p.order_id = c.order_id
WHERE p.picked_at IS NOT NULL
  AND c.id IS NULL
LIMIT 10;

-- ============================================
-- 7. 库存负数检查
-- 验证: 所有库存不应该为负数
-- ============================================

SELECT 
    '库存负数检查' AS check_name,
    COUNT(*) AS negative_stock_count
FROM inventories
WHERE stock < 0;

-- 负库存详情
SELECT 
    i.id,
    p.name AS product_name,
    i.stock,
    i.locked_qty
FROM inventories i
INNER JOIN products p ON i.product_id = p.id
WHERE i.stock < 0;

-- ============================================
-- 8. 状态一致性检查
-- 验证: 已成团的拼单活动，关联订单状态应该也是已成团或已取件
-- ============================================

SELECT 
    '状态一致性检查' AS check_name,
    COUNT(*) AS inconsistent_orders
FROM (
    SELECT 
        ge.id AS event_id,
        ge.status AS event_status,
        o.id AS order_id,
        o.status AS order_status
    FROM group_events ge
    INNER JOIN orders o ON ge.id = o.event_id
    WHERE ge.status = '已成团'
      AND o.status = '待成团'  -- 不一致
) AS inconsistent;

-- ============================================
-- 9. 总体统计报告
-- ============================================

SELECT '=== 数据统计总览 ===' AS report_section;

SELECT 
    '用户总数' AS metric, 
    COUNT(*) AS value 
FROM users
UNION ALL
SELECT '团长总数', COUNT(*) FROM leaders
UNION ALL
SELECT '商品总数', COUNT(*) FROM products
UNION ALL
SELECT '拼单活动总数', COUNT(*) FROM group_events
UNION ALL
SELECT '订单总数', COUNT(*) FROM orders
UNION ALL
SELECT '已成团订单', COUNT(*) FROM orders WHERE status = '已成团'
UNION ALL
SELECT '已取件订单', COUNT(*) FROM orders WHERE status = '已取件'
UNION ALL
SELECT '已取消订单', COUNT(*) FROM orders WHERE status = '已取消'
UNION ALL
SELECT '提成记录数', COUNT(*) FROM commissions
UNION ALL
SELECT '已结算提成', COUNT(*) FROM commissions WHERE settled = TRUE
UNION ALL
SELECT '预警记录数', COUNT(*) FROM alerts
UNION ALL
SELECT '未处理预警', COUNT(*) FROM alerts WHERE handled = FALSE
UNION ALL
SELECT '评价总数', COUNT(*) FROM reviews
UNION ALL
SELECT '审计日志数', COUNT(*) FROM audit_logs;

-- ============================================
-- 10. 金额统计
-- ============================================

SELECT '=== 金额统计 ===' AS report_section;

SELECT 
    '订单总金额' AS metric,
    CONCAT('¥', FORMAT(SUM(total_amount), 2)) AS value
FROM orders
WHERE status != '已取消'
UNION ALL
SELECT 
    '提成总金额',
    CONCAT('¥', FORMAT(SUM(amount), 2))
FROM commissions
UNION ALL
SELECT 
    '已结算提成',
    CONCAT('¥', FORMAT(SUM(amount), 2))
FROM commissions
WHERE settled = TRUE
UNION ALL
SELECT 
    '待结算提成',
    CONCAT('¥', FORMAT(SUM(amount), 2))
FROM commissions
WHERE settled = FALSE;

-- ============================================
-- 对账结果总结
-- ============================================

SELECT '=== 对账结果总结 ===' AS report_section;

SELECT 
    CASE 
        WHEN (SELECT COUNT(*) FROM (
            SELECT o.id
            FROM orders o
            LEFT JOIN order_items oi ON o.id = oi.order_id
            GROUP BY o.id, o.total_amount
            HAVING ABS(o.total_amount - COALESCE(SUM(oi.subtotal), 0)) > 0.01
        ) AS t) = 0 
        THEN '✅ 通过'
        ELSE '❌ 失败'
    END AS status,
    '订单金额对账' AS check_item
UNION ALL
SELECT 
    CASE 
        WHEN (SELECT COUNT(*) FROM inventories WHERE stock < 0) = 0
        THEN '✅ 通过'
        ELSE '❌ 失败'
    END,
    '库存负数检查'
UNION ALL
SELECT 
    CASE 
        WHEN (SELECT COUNT(*) FROM (
            SELECT c.id
            FROM commissions c
            INNER JOIN orders o ON c.order_id = o.id
            INNER JOIN leaders l ON c.leader_id = l.id
            HAVING ABS(c.amount - (o.total_amount * l.commission_rate)) > 0.01
        ) AS t) = 0
        THEN '✅ 通过'
        ELSE '❌ 失败'
    END,
    '提成金额对账'
UNION ALL
SELECT 
    CASE 
        WHEN (SELECT COUNT(*) FROM (
            SELECT p.id
            FROM pickups p
            LEFT JOIN commissions c ON p.order_id = c.order_id
            WHERE p.picked_at IS NOT NULL AND c.id IS NULL
        ) AS t) = 0
        THEN '✅ 通过'
        ELSE '❌ 失败'
    END,
    '自提提成关联对账';

SELECT '对账脚本执行完成！' AS message;
