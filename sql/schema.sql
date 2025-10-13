-- ============================================
-- 社区团购拼单系统 - 数据库表结构定义
-- 版本: v1.0
-- 日期: 2025-10-12
-- 编码: utf8mb4
-- 引擎: InnoDB
-- ============================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- 删除已存在的表（按依赖关系逆序删除）
DROP TABLE IF EXISTS `audit_logs`;
DROP TABLE IF EXISTS `alerts`;
DROP TABLE IF EXISTS `reviews`;
DROP TABLE IF EXISTS `commissions`;
DROP TABLE IF EXISTS `pickups`;
DROP TABLE IF EXISTS `pickup_points`;
DROP TABLE IF EXISTS `order_items`;
DROP TABLE IF EXISTS `orders`;
DROP TABLE IF EXISTS `group_events`;
DROP TABLE IF EXISTS `inventories`;
DROP TABLE IF EXISTS `products`;
DROP TABLE IF EXISTS `categories`;
DROP TABLE IF EXISTS `user_levels`;
DROP TABLE IF EXISTS `level_rules`;
DROP TABLE IF EXISTS `leaders`;
DROP TABLE IF EXISTS `users`;

-- ============================================
-- 用户相关表
-- ============================================

-- 用户表
CREATE TABLE `users` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `phone` VARCHAR(20) NOT NULL UNIQUE COMMENT '手机号，唯一标识',
  `password_hash` VARCHAR(255) NOT NULL COMMENT '密码哈希值（加盐）',
  `nickname` VARCHAR(50) DEFAULT NULL COMMENT '用户昵称',
  `role` ENUM('admin', 'leader', 'user') NOT NULL DEFAULT 'user' COMMENT '角色：管理员/团长/普通用户',
  `is_active` BOOLEAN NOT NULL DEFAULT TRUE COMMENT '账号是否激活',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  INDEX `idx_phone` (`phone`),
  INDEX `idx_role` (`role`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 团长表
CREATE TABLE `leaders` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NOT NULL UNIQUE COMMENT '关联用户ID',
  `real_name` VARCHAR(50) DEFAULT NULL COMMENT '真实姓名',
  `id_card` VARCHAR(20) DEFAULT NULL COMMENT '身份证号',
  `verified` BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否认证',
  `commission_rate` DECIMAL(5, 4) NOT NULL DEFAULT 0.0500 COMMENT '提成比例（默认5%）',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE,
  INDEX `idx_verified` (`verified`),
  CONSTRAINT `chk_commission_rate` CHECK (`commission_rate` >= 0 AND `commission_rate` <= 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='团长表';

-- 等级规则表
CREATE TABLE `level_rules` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(30) NOT NULL COMMENT '等级名称',
  `min_orders` INT NOT NULL DEFAULT 0 COMMENT '最低订单数',
  `discount_rate` DECIMAL(5, 4) NOT NULL DEFAULT 1.0000 COMMENT '折扣率（1.0=无折扣，0.95=95折）',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  INDEX `idx_min_orders` (`min_orders`),
  CONSTRAINT `chk_discount_rate` CHECK (`discount_rate` > 0 AND `discount_rate` <= 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户等级规则表';

-- 用户等级关联表
CREATE TABLE `user_levels` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NOT NULL COMMENT '用户ID',
  `level_id` INT NOT NULL COMMENT '等级ID',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`level_id`) REFERENCES `level_rules`(`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_user_level` (`user_id`, `level_id`),
  INDEX `idx_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户等级关联表';

-- ============================================
-- 商品与分类
-- ============================================

-- 分类表（支持多级）
CREATE TABLE `categories` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `parent_id` INT DEFAULT NULL COMMENT '父分类ID，NULL表示顶级分类',
  `name` VARCHAR(50) NOT NULL COMMENT '分类名称',
  `sort` INT NOT NULL DEFAULT 0 COMMENT '排序权重',
  `is_active` BOOLEAN NOT NULL DEFAULT TRUE COMMENT '是否激活',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`parent_id`) REFERENCES `categories`(`id`) ON DELETE SET NULL,
  INDEX `idx_parent_id` (`parent_id`),
  INDEX `idx_sort` (`sort`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='商品分类表';

-- 商品表
CREATE TABLE `products` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `category_id` INT DEFAULT NULL COMMENT '分类ID',
  `name` VARCHAR(100) NOT NULL COMMENT '商品名称',
  `cover_url` VARCHAR(255) DEFAULT NULL COMMENT '封面图片URL',
  `price` DECIMAL(10, 2) NOT NULL COMMENT '原价',
  `group_price` DECIMAL(10, 2) NOT NULL COMMENT '拼团价',
  `status` ENUM('on', 'off') NOT NULL DEFAULT 'on' COMMENT '商品状态：上架/下架',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`category_id`) REFERENCES `categories`(`id`) ON DELETE SET NULL,
  INDEX `idx_category_id` (`category_id`),
  INDEX `idx_status` (`status`),
  CONSTRAINT `chk_price_positive` CHECK (`price` >= 0),
  CONSTRAINT `chk_group_price_positive` CHECK (`group_price` >= 0),
  CONSTRAINT `chk_group_price_le_price` CHECK (`group_price` <= `price`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='商品表';

-- 库存表
CREATE TABLE `inventories` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `product_id` INT NOT NULL UNIQUE COMMENT '商品ID，一对一关系',
  `stock` INT NOT NULL DEFAULT 0 COMMENT '当前库存',
  `low_threshold` INT NOT NULL DEFAULT 10 COMMENT '低库存阈值',
  `locked_qty` INT NOT NULL DEFAULT 0 COMMENT '锁定数量（待支付订单）',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`product_id`) REFERENCES `products`(`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_product_id` (`product_id`),
  CONSTRAINT `chk_stock_non_negative` CHECK (`stock` >= 0),
  CONSTRAINT `chk_locked_qty_non_negative` CHECK (`locked_qty` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='商品库存表';

-- ============================================
-- 拼单与订单
-- ============================================

-- 拼单活动表
CREATE TABLE `group_events` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `leader_id` INT NOT NULL COMMENT '团长ID',
  `product_id` INT NOT NULL COMMENT '商品ID',
  `required_qty` INT NOT NULL COMMENT '成团所需人数',
  `current_qty` INT NOT NULL DEFAULT 0 COMMENT '当前已参团人数',
  `limit_per_user` INT NOT NULL DEFAULT 5 COMMENT '每人限购数量',
  `start_at` TIMESTAMP NOT NULL COMMENT '活动开始时间',
  `end_at` TIMESTAMP NOT NULL COMMENT '活动截止时间',
  `status` ENUM('待成团', '已成团', '已失效') NOT NULL DEFAULT '待成团' COMMENT '拼单状态',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`leader_id`) REFERENCES `leaders`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`product_id`) REFERENCES `products`(`id`) ON DELETE CASCADE,
  INDEX `idx_leader_id` (`leader_id`),
  INDEX `idx_product_id` (`product_id`),
  INDEX `idx_status_end_at` (`status`, `end_at`),
  CONSTRAINT `chk_required_qty_positive` CHECK (`required_qty` > 0),
  CONSTRAINT `chk_current_qty_non_negative` CHECK (`current_qty` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='拼单活动表';

-- 订单表
CREATE TABLE `orders` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NOT NULL COMMENT '用户ID',
  `event_id` INT NOT NULL COMMENT '拼单活动ID',
  `status` ENUM('待成团', '已成团', '已取件', '已取消') NOT NULL DEFAULT '待成团' COMMENT '订单状态',
  `total_amount` DECIMAL(10, 2) NOT NULL COMMENT '订单总金额',
  `pay_channel` VARCHAR(20) DEFAULT NULL COMMENT '支付渠道',
  `pay_reference` VARCHAR(64) DEFAULT NULL COMMENT '支付流水号',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`event_id`) REFERENCES `group_events`(`id`) ON DELETE CASCADE,
  INDEX `idx_user_id` (`user_id`),
  INDEX `idx_event_id` (`event_id`),
  INDEX `idx_status_created_at` (`status`, `created_at`),
  CONSTRAINT `chk_total_amount_positive` CHECK (`total_amount` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='订单表';

-- 订单项表
CREATE TABLE `order_items` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `order_id` INT NOT NULL COMMENT '订单ID',
  `product_id` INT NOT NULL COMMENT '商品ID',
  `qty` INT NOT NULL COMMENT '购买数量',
  `unit_price` DECIMAL(10, 2) NOT NULL COMMENT '单价',
  `subtotal` DECIMAL(10, 2) NOT NULL COMMENT '小计',
  PRIMARY KEY (`id`),
  FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`product_id`) REFERENCES `products`(`id`) ON DELETE CASCADE,
  INDEX `idx_order_id` (`order_id`),
  CONSTRAINT `chk_qty_positive` CHECK (`qty` > 0),
  CONSTRAINT `chk_unit_price_positive` CHECK (`unit_price` >= 0),
  CONSTRAINT `chk_subtotal_positive` CHECK (`subtotal` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='订单项表';

-- ============================================
-- 自提与结算
-- ============================================

-- 自提点表
CREATE TABLE `pickup_points` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(80) NOT NULL COMMENT '自提点名称',
  `address` VARCHAR(255) NOT NULL COMMENT '地址',
  `contact` VARCHAR(30) DEFAULT NULL COMMENT '联系方式',
  `leader_id` INT DEFAULT NULL COMMENT '负责团长ID',
  PRIMARY KEY (`id`),
  FOREIGN KEY (`leader_id`) REFERENCES `leaders`(`id`) ON DELETE SET NULL,
  INDEX `idx_leader_id` (`leader_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='自提点表';

-- 自提记录表
CREATE TABLE `pickups` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `order_id` INT NOT NULL UNIQUE COMMENT '订单ID，一对一关系',
  `qrcode` VARCHAR(64) NOT NULL COMMENT '取件二维码',
  `picked_at` TIMESTAMP NULL DEFAULT NULL COMMENT '取件时间',
  `pickup_point_id` INT DEFAULT NULL COMMENT '自提点ID',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`pickup_point_id`) REFERENCES `pickup_points`(`id`) ON DELETE SET NULL,
  UNIQUE KEY `uk_order_id` (`order_id`),
  INDEX `idx_qrcode` (`qrcode`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='自提记录表';

-- 提成表
CREATE TABLE `commissions` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `leader_id` INT NOT NULL COMMENT '团长ID',
  `order_id` INT NOT NULL UNIQUE COMMENT '订单ID，一对一关系',
  `amount` DECIMAL(10, 2) NOT NULL COMMENT '提成金额',
  `settled` BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否已结算',
  `settled_at` TIMESTAMP NULL DEFAULT NULL COMMENT '结算时间',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`leader_id`) REFERENCES `leaders`(`id`) ON DELETE CASCADE,
  FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`) ON DELETE CASCADE,
  UNIQUE KEY `uk_order_id` (`order_id`),
  INDEX `idx_leader_id` (`leader_id`),
  INDEX `idx_settled` (`settled`),
  CONSTRAINT `chk_amount_non_negative` CHECK (`amount` >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='提成表';

-- ============================================
-- 评价与预警
-- ============================================

-- 评价表
CREATE TABLE `reviews` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `order_id` INT NOT NULL COMMENT '订单ID',
  `target_type` ENUM('product', 'leader') NOT NULL COMMENT '评价对象类型',
  `target_id` INT NOT NULL COMMENT '评价对象ID',
  `rating` INT NOT NULL COMMENT '评分（1-5星）',
  `content` VARCHAR(500) DEFAULT NULL COMMENT '评价内容',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`order_id`) REFERENCES `orders`(`id`) ON DELETE CASCADE,
  INDEX `idx_order_id` (`order_id`),
  INDEX `idx_target` (`target_type`, `target_id`),
  CONSTRAINT `chk_rating_range` CHECK (`rating` >= 1 AND `rating` <= 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='评价表';

-- 预警表
CREATE TABLE `alerts` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `product_id` INT DEFAULT NULL COMMENT '商品ID（如果是库存预警）',
  `type` ENUM('stock_low', 'timeout', 'custom') NOT NULL COMMENT '预警类型',
  `message` VARCHAR(255) NOT NULL COMMENT '预警信息',
  `handled` BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否已处理',
  `handled_at` TIMESTAMP NULL DEFAULT NULL COMMENT '处理时间',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`product_id`) REFERENCES `products`(`id`) ON DELETE SET NULL,
  INDEX `idx_product_id` (`product_id`),
  INDEX `idx_handled` (`handled`),
  INDEX `idx_type` (`type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='预警表';

-- ============================================
-- 审计日志
-- ============================================

-- 审计日志表
CREATE TABLE `audit_logs` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `actor_id` INT DEFAULT NULL COMMENT '操作者ID',
  `action` VARCHAR(50) NOT NULL COMMENT '操作类型',
  `entity` VARCHAR(50) NOT NULL COMMENT '操作实体',
  `entity_id` INT NOT NULL COMMENT '实体ID',
  `payload` JSON DEFAULT NULL COMMENT '操作数据（JSON格式）',
  `created_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`actor_id`) REFERENCES `users`(`id`) ON DELETE SET NULL,
  INDEX `idx_actor_id` (`actor_id`),
  INDEX `idx_entity` (`entity`, `entity_id`),
  INDEX `idx_created_at` (`created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='审计日志表';

SET FOREIGN_KEY_CHECKS = 1;

-- ============================================
-- 数据库统计信息
-- ============================================
-- 总表数：15张
-- 关系型表：users, leaders, categories, products, inventories
--           group_events, orders, order_items, pickup_points, pickups
--           commissions, reviews, alerts, user_levels, level_rules, audit_logs
-- 外键约束：完整的参照完整性
-- 索引：性能优化索引（status, created_at等）
-- 约束：CHECK约束保证数据合法性
-- ============================================
