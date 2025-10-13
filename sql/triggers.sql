-- ============================================
-- 社区团购拼单系统 - 触发器定义
-- 版本: v1.0
-- 日期: 2025-10-12
-- ============================================

USE groupbuy;

DELIMITER $$

-- ============================================
-- 触发器1: 自动成团检测
-- 当group_events的current_qty达到或超过required_qty时
-- 自动将status更新为'已成团'
-- ============================================

DROP TRIGGER IF EXISTS `trg_group_event_check_success`$$

CREATE TRIGGER `trg_group_event_check_success`
AFTER UPDATE ON `group_events`
FOR EACH ROW
BEGIN
    -- 如果当前人数达到要求且状态还是待成团，则自动更新为已成团
    IF NEW.current_qty >= NEW.required_qty AND OLD.status = '待成团' AND NEW.status = '待成团' THEN
        UPDATE `group_events`
        SET `status` = '已成团'
        WHERE `id` = NEW.id;
        
        -- 同步更新关联订单状态
        UPDATE `orders`
        SET `status` = '已成团'
        WHERE `event_id` = NEW.id AND `status` = '待成团';
        
        -- 记录审计日志
        INSERT INTO `audit_logs` (`actor_id`, `action`, `entity`, `entity_id`, `payload`)
        VALUES (NULL, 'auto_group_success', 'group_event', NEW.id, 
                JSON_OBJECT('current_qty', NEW.current_qty, 'required_qty', NEW.required_qty));
    END IF;
END$$

-- ============================================
-- 触发器2: 库存低预警
-- 当库存stock低于low_threshold时自动生成预警记录
-- ============================================

DROP TRIGGER IF EXISTS `trg_inventory_low_stock_alert`$$

CREATE TRIGGER `trg_inventory_low_stock_alert`
AFTER UPDATE ON `inventories`
FOR EACH ROW
BEGIN
    DECLARE alert_exists INT DEFAULT 0;
    
    -- 检查是否库存降低到阈值以下，且旧值在阈值以上（避免重复预警）
    IF NEW.stock < NEW.low_threshold AND OLD.stock >= OLD.low_threshold THEN
        -- 检查是否已存在未处理的预警
        SELECT COUNT(*) INTO alert_exists
        FROM `alerts`
        WHERE `product_id` = NEW.product_id 
          AND `type` = 'stock_low' 
          AND `handled` = FALSE;
        
        -- 如果不存在未处理预警，则创建新预警
        IF alert_exists = 0 THEN
            INSERT INTO `alerts` (`product_id`, `type`, `message`, `handled`)
            VALUES (
                NEW.product_id,
                'stock_low',
                CONCAT('商品库存不足，当前库存:', NEW.stock, '，预警阈值:', NEW.low_threshold),
                FALSE
            );
            
            -- 记录审计日志
            INSERT INTO `audit_logs` (`actor_id`, `action`, `entity`, `entity_id`, `payload`)
            VALUES (NULL, 'auto_low_stock_alert', 'inventory', NEW.id,
                    JSON_OBJECT('stock', NEW.stock, 'threshold', NEW.low_threshold));
        END IF;
    END IF;
END$$

-- ============================================
-- 触发器3: 自提后自动生成提成
-- 当pickups表的picked_at首次被更新（从NULL变为非NULL）时
-- 自动为团长生成提成记录
-- ============================================

DROP TRIGGER IF EXISTS `trg_pickup_generate_commission`$$

CREATE TRIGGER `trg_pickup_generate_commission`
AFTER UPDATE ON `pickups`
FOR EACH ROW
BEGIN
    DECLARE v_leader_id INT;
    DECLARE v_commission_rate DECIMAL(5, 4);
    DECLARE v_order_amount DECIMAL(10, 2);
    DECLARE v_commission_amount DECIMAL(10, 2);
    DECLARE commission_exists INT DEFAULT 0;
    
    -- 检查是否是首次取件（从NULL变为非NULL）
    IF OLD.picked_at IS NULL AND NEW.picked_at IS NOT NULL THEN
        -- 获取订单相关信息
        SELECT 
            ge.leader_id,
            l.commission_rate,
            o.total_amount
        INTO
            v_leader_id,
            v_commission_rate,
            v_order_amount
        FROM `orders` o
        INNER JOIN `group_events` ge ON o.event_id = ge.id
        INNER JOIN `leaders` l ON ge.leader_id = l.id
        WHERE o.id = NEW.order_id;
        
        -- 检查该订单是否已有提成记录（防止重复）
        SELECT COUNT(*) INTO commission_exists
        FROM `commissions`
        WHERE `order_id` = NEW.order_id;
        
        -- 如果不存在提成记录，则创建
        IF commission_exists = 0 THEN
            -- 计算提成金额
            SET v_commission_amount = v_order_amount * v_commission_rate;
            
            -- 插入提成记录
            INSERT INTO `commissions` (`leader_id`, `order_id`, `amount`, `settled`)
            VALUES (v_leader_id, NEW.order_id, v_commission_amount, FALSE);
            
            -- 更新订单状态为已取件
            UPDATE `orders`
            SET `status` = '已取件'
            WHERE `id` = NEW.order_id;
            
            -- 记录审计日志
            INSERT INTO `audit_logs` (`actor_id`, `action`, `entity`, `entity_id`, `payload`)
            VALUES (NULL, 'auto_generate_commission', 'commission', LAST_INSERT_ID(),
                    JSON_OBJECT(
                        'leader_id', v_leader_id,
                        'order_id', NEW.order_id,
                        'amount', v_commission_amount,
                        'rate', v_commission_rate
                    ));
        END IF;
    END IF;
END$$

-- ============================================
-- 触发器4: 订单取消时回滚库存
-- 当订单状态变更为'已取消'时，回滚锁定的库存
-- ============================================

DROP TRIGGER IF EXISTS `trg_order_cancel_rollback_inventory`$$

CREATE TRIGGER `trg_order_cancel_rollback_inventory`
AFTER UPDATE ON `orders`
FOR EACH ROW
BEGIN
    DECLARE v_product_id INT;
    DECLARE v_qty INT;
    
    -- 检查订单是否从非取消状态变为已取消
    IF OLD.status != '已取消' AND NEW.status = '已取消' THEN
        -- 获取订单中的商品和数量
        SELECT oi.product_id, oi.qty
        INTO v_product_id, v_qty
        FROM `order_items` oi
        WHERE oi.order_id = NEW.id
        LIMIT 1; -- 简化处理，假设一个订单只有一个商品
        
        -- 回滚库存（减少锁定数量，增加可用库存）
        UPDATE `inventories`
        SET 
            `locked_qty` = `locked_qty` - v_qty,
            `stock` = `stock` + v_qty
        WHERE `product_id` = v_product_id;
        
        -- 减少拼单活动的当前人数
        UPDATE `group_events`
        SET `current_qty` = `current_qty` - v_qty
        WHERE `id` = NEW.event_id;
        
        -- 记录审计日志
        INSERT INTO `audit_logs` (`actor_id`, `action`, `entity`, `entity_id`, `payload`)
        VALUES (NEW.user_id, 'order_cancelled_rollback', 'order', NEW.id,
                JSON_OBJECT('product_id', v_product_id, 'qty', v_qty));
    END IF;
END$$

-- ============================================
-- 触发器5: 订单创建时扣减库存
-- 当新订单创建时，自动扣减库存并锁定
-- ============================================

DROP TRIGGER IF EXISTS `trg_order_create_deduct_inventory`$$

CREATE TRIGGER `trg_order_create_deduct_inventory`
AFTER INSERT ON `order_items`
FOR EACH ROW
BEGIN
    -- 扣减可用库存，增加锁定数量
    UPDATE `inventories`
    SET 
        `stock` = `stock` - NEW.qty,
        `locked_qty` = `locked_qty` + NEW.qty
    WHERE `product_id` = NEW.product_id;
    
    -- 增加拼单活动的当前人数
    UPDATE `group_events` ge
    INNER JOIN `orders` o ON ge.id = o.event_id
    SET ge.`current_qty` = ge.`current_qty` + NEW.qty
    WHERE o.id = NEW.order_id;
END$$

DELIMITER ;

-- ============================================
-- 触发器总结
-- ============================================
-- 1. trg_group_event_check_success: 自动成团检测
-- 2. trg_inventory_low_stock_alert: 库存低预警
-- 3. trg_pickup_generate_commission: 自提后生成提成
-- 4. trg_order_cancel_rollback_inventory: 订单取消回滚库存
-- 5. trg_order_create_deduct_inventory: 订单创建扣减库存
-- ============================================
