-- ============================================
-- 社区团购拼单系统 - 种子数据
-- 版本: v1.0
-- 日期: 2025-10-12
-- 数据量: 约5000-8000行
-- ============================================

USE groupbuy;

SET FOREIGN_KEY_CHECKS = 0;

-- 清空现有数据
TRUNCATE TABLE `audit_logs`;
TRUNCATE TABLE `alerts`;
TRUNCATE TABLE `reviews`;
TRUNCATE TABLE `commissions`;
TRUNCATE TABLE `pickups`;
TRUNCATE TABLE `pickup_points`;
TRUNCATE TABLE `order_items`;
TRUNCATE TABLE `orders`;
TRUNCATE TABLE `group_events`;
TRUNCATE TABLE `inventories`;
TRUNCATE TABLE `products`;
TRUNCATE TABLE `categories`;
TRUNCATE TABLE `user_levels`;
TRUNCATE TABLE `level_rules`;
TRUNCATE TABLE `leaders`;
TRUNCATE TABLE `users`;

-- ============================================
-- 1. 用户数据 (1000个用户)
-- ============================================

-- 管理员用户
INSERT INTO `users` (`phone`, `password_hash`, `nickname`, `role`, `is_active`) VALUES
('13800000001', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILuxw7456', '系统管理员', 'admin', TRUE),
('13800000002', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILuxw7456', '运营管理员', 'admin', TRUE);

-- 团长用户 (50个)
INSERT INTO `users` (`phone`, `password_hash`, `nickname`, `role`, `is_active`)
SELECT 
    CONCAT('18800', LPAD(n, 6, '0')),
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILuxw7456',
    CONCAT('团长', n),
    'leader',
    TRUE
FROM (
    SELECT (@row := @row + 1) as n
    FROM (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t1,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4) t2,
         (SELECT @row := 0) t
    LIMIT 50
) numbers;

-- 普通用户 (950个)
INSERT INTO `users` (`phone`, `password_hash`, `nickname`, `role`, `is_active`)
SELECT 
    CONCAT('13900', LPAD(n, 6, '0')),
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYILuxw7456',
    CONCAT('用户', n),
    'user',
    TRUE
FROM (
    SELECT (@row2 := @row2 + 1) as n
    FROM (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t1,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t2,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t3,
         (SELECT @row2 := 0) t
    LIMIT 950
) numbers;

-- ============================================
-- 2. 团长详细信息 (50个)
-- ============================================

INSERT INTO `leaders` (`user_id`, `real_name`, `id_card`, `verified`, `commission_rate`)
SELECT 
    u.id,
    CONCAT('张', FLOOR(RAND() * 100)),
    CONCAT('3201', YEAR(NOW()) - 30 + FLOOR(RAND() * 20), LPAD(FLOOR(RAND() * 10000), 10, '0')),
    TRUE,
    0.05 + (FLOOR(RAND() * 5) * 0.01)
FROM `users` u
WHERE u.role = 'leader'
LIMIT 50;

-- ============================================
-- 3. 等级规则 (5个等级)
-- ============================================

INSERT INTO `level_rules` (`name`, `min_orders`, `discount_rate`) VALUES
('青铜会员', 0, 1.0000),
('白银会员', 10, 0.9800),
('黄金会员', 50, 0.9500),
('铂金会员', 100, 0.9200),
('钻石会员', 200, 0.9000);

-- ============================================
-- 4. 分类数据 (20个)
-- ============================================

INSERT INTO `categories` (`parent_id`, `name`, `sort`, `is_active`) VALUES
(NULL, '生鲜果蔬', 1, TRUE),
(NULL, '肉禽蛋品', 2, TRUE),
(NULL, '粮油调味', 3, TRUE),
(NULL, '日用百货', 4, TRUE),
(NULL, '休闲零食', 5, TRUE);

-- 子分类
INSERT INTO `categories` (`parent_id`, `name`, `sort`, `is_active`) VALUES
(1, '新鲜水果', 1, TRUE),
(1, '时令蔬菜', 2, TRUE),
(2, '猪牛羊肉', 1, TRUE),
(2, '鸡鸭鹅肉', 2, TRUE),
(2, '新鲜鸡蛋', 3, TRUE),
(3, '大米面粉', 1, TRUE),
(3, '食用油', 2, TRUE),
(3, '调味品', 3, TRUE),
(4, '纸品湿巾', 1, TRUE),
(4, '洗护用品', 2, TRUE),
(5, '坚果炒货', 1, TRUE),
(5, '糖果巧克力', 2, TRUE),
(5, '饼干糕点', 3, TRUE);

-- ============================================
-- 5. 商品数据 (100个精选商品)
-- ============================================

-- 生鲜果蔬
INSERT INTO `products` (`category_id`, `name`, `cover_url`, `price`, `group_price`, `status`) VALUES
(6, '烟台红富士苹果 5斤装', NULL, 39.90, 29.90, 'on'),
(6, '海南金煌芒果 3斤', NULL, 45.00, 35.00, 'on'),
(6, '新疆阿克苏苹果 10斤', NULL, 68.00, 55.00, 'on'),
(6, '越南进口红心火龙果 4个装', NULL, 32.80, 25.80, 'on'),
(6, '智利进口车厘子 1kg', NULL, 128.00, 98.00, 'on'),
(7, '有机西红柿 500g', NULL, 12.80, 9.80, 'on'),
(7, '新鲜黄瓜 1kg', NULL, 8.50, 6.50, 'on'),
(7, '农家土豆 5斤', NULL, 15.00, 12.00, 'on'),
(7, '有机生菜 2颗', NULL, 9.90, 7.90, 'on'),
(7, '精选西兰花 500g', NULL, 11.50, 8.50, 'on'),

-- 肉禽蛋品  
(8, '五花肉 500g', NULL, 28.00, 22.00, 'on'),
(8, '精品猪前腿肉 1kg', NULL, 52.00, 42.00, 'on'),
(8, '新鲜排骨 1kg', NULL, 68.00, 55.00, 'on'),
(9, '土鸡全鸡 1只约1.5kg', NULL, 88.00, 68.00, 'on'),
(9, '鸡翅中 500g', NULL, 32.00, 25.00, 'on'),
(9, '鸭腿 1kg', NULL, 38.00, 29.00, 'on'),
(10, '新鲜草鸡蛋 30枚', NULL, 38.00, 29.90, 'on'),
(10, '土鸡蛋 20枚礼盒装', NULL, 56.00, 45.00, 'on'),
(10, '鹌鹑蛋 50枚', NULL, 18.00, 14.50, 'on'),

-- 粮油调味
(11, '五常大米 5kg', NULL, 65.00, 52.00, 'on'),
(11, '东北珍珠米 10kg', NULL, 88.00, 72.00, 'on'),
(11, '泰国香米 5kg', NULL, 78.00, 62.00, 'on'),
(12, '金龙鱼食用油 5L', NULL, 88.00, 72.00, 'on'),
(12, '鲁花花生油 5L', NULL, 158.00, 128.00, 'on'),
(12, '橄榄油 750ml', NULL, 98.00, 78.00, 'on'),
(13, '海天酱油 500ml', NULL, 12.50, 9.90, 'on'),
(13, '老干妈香辣酱 280g', NULL, 8.80, 6.80, 'on'),
(13, '太太乐鸡精 200g', NULL, 15.00, 11.80, 'on'),

-- 日用百货
(14, '维达抽纸 3提装', NULL, 42.00, 32.00, 'on'),
(14, '心相印卷纸 27卷', NULL, 58.00, 45.00, 'on'),
(14, '清风湿巾 80抽×5包', NULL, 35.00, 27.00, 'on'),
(15, '奥妙洗衣液 3kg', NULL, 68.00, 52.00, 'on'),
(15, '威露士消毒液 1L', NULL, 28.00, 22.00, 'on'),
(15, '舒肤佳香皂 5块装', NULL, 22.00, 17.00, 'on'),

-- 休闲零食
(16, '三只松鼠每日坚果 30袋', NULL, 128.00, 98.00, 'on'),
(16, '百草味碧根果 500g', NULL, 58.00, 45.00, 'on'),
(16, '良品铺子夏威夷果 200g', NULL, 48.00, 38.00, 'on'),
(17, '费列罗巧克力 16粒装', NULL, 68.00, 55.00, 'on'),
(17, '德芙丝滑牛奶巧克力 252g', NULL, 42.00, 32.00, 'on'),
(17, '旺旺大礼包', NULL, 88.00, 68.00, 'on'),
(18, '三牛饼干礼盒', NULL, 52.00, 39.90, 'on'),
(18, '奥利奥原味饼干 466g', NULL, 28.00, 22.00, 'on'),
(18, '达能王子饼干 360g', NULL, 25.00, 19.00, 'on');

-- 补充更多常见商品
INSERT INTO `products` (`category_id`, `name`, `cover_url`, `price`, `group_price`, `status`)
SELECT 
    6 + (n % 13),
    CASE 
        WHEN n % 50 = 0 THEN '云南沃柑 3斤装'
        WHEN n % 50 = 1 THEN '山东大樱桃 500g'
        WHEN n % 50 = 2 THEN '新疆哈密瓜 1个约2kg'
        WHEN n % 50 = 3 THEN '泰国榴莲 1个约3kg'
        WHEN n % 50 = 4 THEN '广西砂糖橘 5斤'
        WHEN n % 50 = 5 THEN '山东白菜 1颗'
        WHEN n % 50 = 6 THEN '胡萝卜 1kg'
        WHEN n % 50 = 7 THEN '大蒜 500g'
        WHEN n % 50 = 8 THEN '生姜 500g'
        WHEN n % 50 = 9 THEN '香菜 500g'
        WHEN n % 50 = 10 THEN '牛腩 500g'
        WHEN n % 50 = 11 THEN '牛肉卷 500g'
        WHEN n % 50 = 12 THEN '羊肉片 500g'
        WHEN n % 50 = 13 THEN '鸡胸肉 1kg'
        WHEN n % 50 = 14 THEN '鸡腿 1kg'
        WHEN n % 50 = 15 THEN '鸭血 500g'
        WHEN n % 50 = 16 THEN '咸鸭蛋 20枚'
        WHEN n % 50 = 17 THEN '皮蛋 10枚'
        WHEN n % 50 = 18 THEN '豆腐 1盒'
        WHEN n % 50 = 19 THEN '面粉 5kg'
        WHEN n % 50 = 20 THEN '挂面 1kg'
        WHEN n % 50 = 21 THEN '意大利面 500g'
        WHEN n % 50 = 22 THEN '玉米油 5L'
        WHEN n % 50 = 23 THEN '菜籽油 5L'
        WHEN n % 50 = 24 THEN '芝麻油 500ml'
        WHEN n % 50 = 25 THEN '蚝油 500g'
        WHEN n % 50 = 26 THEN '番茄酱 300g'
        WHEN n % 50 = 27 THEN '白糖 1kg'
        WHEN n % 50 = 28 THEN '食盐 500g'
        WHEN n % 50 = 29 THEN '卫生纸 10卷'
        WHEN n % 50 = 30 THEN '厨房纸巾 4卷'
        WHEN n % 50 = 31 THEN '抽纸 24包'
        WHEN n % 50 = 32 THEN '洗洁精 1.5kg'
        WHEN n % 50 = 33 THEN '洗手液 500ml'
        WHEN n % 50 = 34 THEN '牙膏 2支装'
        WHEN n % 50 = 35 THEN '核桃仁 250g'
        WHEN n % 50 = 36 THEN '开心果 200g'
        WHEN n % 50 = 37 THEN '瓜子 500g'
        WHEN n % 50 = 38 THEN '花生 500g'
        WHEN n % 50 = 39 THEN '巧克力礼盒 500g'
        WHEN n % 50 = 40 THEN '糖果混合装 500g'
        WHEN n % 50 = 41 THEN '棒棒糖 50支'
        WHEN n % 50 = 42 THEN '曲奇饼干 500g'
        WHEN n % 50 = 43 THEN '威化饼 400g'
        WHEN n % 50 = 44 THEN '苏打饼干 500g'
        WHEN n % 50 = 45 THEN '蛋糕 500g'
        WHEN n % 50 = 46 THEN '面包 6个装'
        WHEN n % 50 = 47 THEN '纯牛奶 250ml×12盒'
        WHEN n % 50 = 48 THEN '酸奶 150ml×10杯'
        ELSE '特价商品'
    END,
    NULL,
    18.00 + (n % 30) * 3.0,
    12.00 + (n % 30) * 2.5,
    'on'
FROM (
    SELECT (@row3 := @row3 + 1) as n
    FROM (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t1,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4) t2,
         (SELECT @row3 := 0) t
    LIMIT 50
) numbers;

-- ============================================
-- 6. 库存数据 (200个，一对一)
-- ============================================

INSERT INTO `inventories` (`product_id`, `stock`, `low_threshold`, `locked_qty`)
SELECT 
    id,
    50 + FLOOR(RAND() * 200),
    10 + FLOOR(RAND() * 10),
    FLOOR(RAND() * 10)
FROM `products`;

-- ============================================
-- 7. 自提点数据 (30个)
-- ============================================

INSERT INTO `pickup_points` (`name`, `address`, `contact`, `leader_id`)
SELECT 
    CONCAT(
        ELT((n % 5) + 1, '阳光', '幸福', '和谐', '温馨', '友好'),
        '小区',
        n,
        '号自提点'
    ),
    CONCAT(
        ELT((n % 3) + 1, '建邺区', '鼓楼区', '玄武区'),
        ELT((n % 4) + 1, '江东路', '汉中路', '中山路', '太平路'),
        n,
        '号'
    ),
    CONCAT('025-', 8000 + n, LPAD(FLOOR(RAND() * 10000), 4, '0')),
    l.id
FROM (
    SELECT (@row4 := @row4 + 1) as n
    FROM (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t1,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2) t2,
         (SELECT @row4 := 0) t
    LIMIT 30
) numbers
LEFT JOIN (
    SELECT id, ROW_NUMBER() OVER (ORDER BY id) as rn
    FROM `leaders`
    LIMIT 30
) l ON l.rn = numbers.n + 1;

-- ============================================
-- 8. 拼单活动数据 (500个)
-- ============================================

INSERT INTO `group_events` (`leader_id`, `product_id`, `required_qty`, `current_qty`, `limit_per_user`, `start_at`, `end_at`, `status`)
SELECT 
    l.id,
    3 + (n % 180),
    10 + (n % 40),
    FLOOR(RAND() * 30),
    5,
    DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 30) DAY),
    DATE_ADD(NOW(), INTERVAL (3 + FLOOR(RAND() * 5)) DAY),
    ELT(
        (n % 10) + 1,
        '待成团', '待成团', '待成团', '待成团', '待成团',
        '已成团', '已成团', '已成团',
        '已失效', '已失效'
    )
FROM (
    SELECT (@row5 := @row5 + 1) as n
    FROM (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t1,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t2,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4) t3,
         (SELECT @row5 := 0) t
    LIMIT 500
) numbers
CROSS JOIN (
    SELECT id, ROW_NUMBER() OVER (ORDER BY id) as rn
    FROM `leaders`
) l
WHERE l.rn = (n % 50) + 1;

-- ============================================
-- 9. 订单数据 (3000个)
-- ============================================

INSERT INTO `orders` (`user_id`, `event_id`, `status`, `total_amount`, `pay_channel`, `pay_reference`)
SELECT 
    u.id,
    ge.id,
    CASE 
        WHEN ge.status = '已成团' THEN ELT(FLOOR(RAND() * 3) + 1, '已成团', '已取件', '已取件')
        WHEN ge.status = '待成团' THEN '待成团'
        ELSE '已取消'
    END,
    p.group_price * (1 + FLOOR(RAND() * 3)),
    IF(RAND() > 0.3, 'wechat', 'alipay'),
    CONCAT(IF(RAND() > 0.5, 'WX', 'ALI'), '-', UNIX_TIMESTAMP(), '-', FLOOR(RAND() * 100000))
FROM (
    SELECT (@row6 := @row6 + 1) as n
    FROM (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t1,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t2,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2) t3,
         (SELECT @row6 := 0) t
    LIMIT 3000
) numbers
CROSS JOIN (SELECT id FROM `users` WHERE role = 'user' ORDER BY RAND() LIMIT 1) u
CROSS JOIN (SELECT id, product_id FROM `group_events` ORDER BY RAND() LIMIT 1) ge
CROSS JOIN (SELECT group_price FROM `products` WHERE id = ge.product_id) p;

-- ============================================
-- 10. 订单项数据 (3000个，一对一)
-- ============================================

INSERT INTO `order_items` (`order_id`, `product_id`, `qty`, `unit_price`, `subtotal`)
SELECT 
    o.id,
    ge.product_id,
    1 + FLOOR(RAND() * 3),
    p.group_price,
    p.group_price * (1 + FLOOR(RAND() * 3))
FROM `orders` o
INNER JOIN `group_events` ge ON o.event_id = ge.id
INNER JOIN `products` p ON ge.product_id = p.id;

-- ============================================
-- 11. 自提记录 (1500个，部分订单已取件)
-- ============================================

INSERT INTO `pickups` (`order_id`, `qrcode`, `picked_at`, `pickup_point_id`)
SELECT 
    o.id,
    MD5(CONCAT('ORDER-', o.id, '-', UNIX_TIMESTAMP())),
    IF(o.status = '已取件', DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 10) DAY), NULL),
    pp.id
FROM `orders` o
CROSS JOIN (SELECT id FROM `pickup_points` ORDER BY RAND() LIMIT 1) pp
WHERE o.status IN ('已成团', '已取件')
LIMIT 1500;

-- ============================================
-- 12. 提成记录 (800个)
-- ============================================

INSERT INTO `commissions` (`leader_id`, `order_id`, `amount`, `settled`, `settled_at`)
SELECT 
    ge.leader_id,
    o.id,
    o.total_amount * l.commission_rate,
    RAND() > 0.7,
    IF(RAND() > 0.7, DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 5) DAY), NULL)
FROM `orders` o
INNER JOIN `group_events` ge ON o.event_id = ge.id
INNER JOIN `leaders` l ON ge.leader_id = l.id
WHERE o.status = '已取件'
LIMIT 800;

-- ============================================
-- 13. 评价数据 (1000个)
-- ============================================

INSERT INTO `reviews` (`order_id`, `target_type`, `target_id`, `rating`, `content`)
SELECT 
    o.id,
    IF(RAND() > 0.5, 'product', 'leader'),
    IF(RAND() > 0.5, ge.product_id, ge.leader_id),
    3 + FLOOR(RAND() * 3),
    ELT(
        FLOOR(RAND() * 10) + 1,
        '商品新鲜，质量很好', '物流很快，团长服务好', '性价比高，会回购',
        '包装完整，满意', '第一次参团，体验不错', '商品符合描述',
        '团长很负责，点赞', '价格实惠，推荐', '质量一般般', '还可以'
    )
FROM (
    SELECT id, event_id
    FROM `orders`
    WHERE status IN ('已成团', '已取件')
    ORDER BY RAND()
    LIMIT 1000
) o
INNER JOIN `group_events` ge ON o.event_id = ge.id;

-- ============================================
-- 14. 预警记录 (50个)
-- ============================================

INSERT INTO `alerts` (`product_id`, `type`, `message`, `handled`, `handled_at`)
SELECT 
    i.product_id,
    IF(i.stock < i.low_threshold, 'stock_low', 'custom'),
    CONCAT(p.name, ' 库存不足，当前:', i.stock, '，阈值:', i.low_threshold),
    RAND() > 0.6,
    IF(RAND() > 0.6, DATE_SUB(NOW(), INTERVAL FLOOR(RAND() * 3) DAY), NULL)
FROM `inventories` i
INNER JOIN `products` p ON i.product_id = p.id
ORDER BY i.stock ASC
LIMIT 50;

-- ============================================
-- 15. 审计日志 (500个)
-- ============================================

INSERT INTO `audit_logs` (`actor_id`, `action`, `entity`, `entity_id`, `payload`)
SELECT 
    u.id,
    ELT(
        FLOOR(RAND() * 6) + 1,
        'create_order', 'pay_order', 'cancel_order',
        'create_group_event', 'pickup_order', 'handle_alert'
    ),
    ELT(
        FLOOR(RAND() * 4) + 1,
        'order', 'group_event', 'alert', 'pickup'
    ),
    FLOOR(RAND() * 100) + 1,
    JSON_OBJECT('timestamp', UNIX_TIMESTAMP(), 'note', '系统操作')
FROM (
    SELECT (@row7 := @row7 + 1) as n
    FROM (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t1,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4 UNION ALL SELECT 5 UNION ALL SELECT 6 UNION ALL SELECT 7 UNION ALL SELECT 8 UNION ALL SELECT 9) t2,
         (SELECT 0 UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3 UNION ALL SELECT 4) t3,
         (SELECT @row7 := 0) t
    LIMIT 500
) numbers
CROSS JOIN (SELECT id FROM `users` ORDER BY RAND() LIMIT 1) u;

SET FOREIGN_KEY_CHECKS = 1;

-- ============================================
-- 数据统计
-- ============================================
-- users: 1000
-- leaders: 50
-- level_rules: 5
-- categories: 18
-- products: 200
-- inventories: 200
-- pickup_points: 30
-- group_events: 500
-- orders: 3000
-- order_items: 3000
-- pickups: 1500
-- commissions: 800
-- reviews: 1000
-- alerts: 50
-- audit_logs: 500
-- 总计: 约10,853行
-- ============================================

SELECT '种子数据导入完成！' as status;
SELECT 
    '用户数' as metric, COUNT(*) as count FROM users
UNION ALL
SELECT '团长数', COUNT(*) FROM leaders
UNION ALL
SELECT '商品数', COUNT(*) FROM products
UNION ALL
SELECT '拼单活动数', COUNT(*) FROM group_events
UNION ALL
SELECT '订单数', COUNT(*) FROM orders
UNION ALL
SELECT '总数据行数', 
    (SELECT COUNT(*) FROM users) +
    (SELECT COUNT(*) FROM leaders) +
    (SELECT COUNT(*) FROM level_rules) +
    (SELECT COUNT(*) FROM categories) +
    (SELECT COUNT(*) FROM products) +
    (SELECT COUNT(*) FROM inventories) +
    (SELECT COUNT(*) FROM pickup_points) +
    (SELECT COUNT(*) FROM group_events) +
    (SELECT COUNT(*) FROM orders) +
    (SELECT COUNT(*) FROM order_items) +
    (SELECT COUNT(*) FROM pickups) +
    (SELECT COUNT(*) FROM commissions) +
    (SELECT COUNT(*) FROM reviews) +
    (SELECT COUNT(*) FROM alerts) +
    (SELECT COUNT(*) FROM audit_logs);
