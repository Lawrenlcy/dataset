# 订单支付流程修复说明

## 问题描述
用户在参团时，如果恰好是让拼团成功的最后一笔订单，订单会自动变成"已成团"状态，跳过用户主动支付环节。

## 问题原因
订单创建时的初始状态是 `PENDING_GROUP`（待成团），当拼团成功时，`update_orders_on_group_success` 函数会将所有 `PENDING_GROUP` 状态的订单更新为 `GROUP_SUCCESS`，包括刚创建的未支付订单。

## 修复方案
将订单创建时的初始状态从 `PENDING_GROUP` 改为 `PENDING_PAYMENT`（待支付）。

### 修改文件
- `backend/app/services/order_service.py`
  - 第103行：`status=OrderStatus.PENDING_PAYMENT`

## 完整订单流程

### 修复后的正确流程：
1. **用户点击"确认参团"**
   - 创建订单，状态 = `PENDING_PAYMENT`（待支付）
   - `current_qty` 增加（下单即占位）
   - 如果达到成团人数，拼团活动状态变为 `SUCCESS`
   - **但订单保持 `PENDING_PAYMENT` 状态**

2. **用户点击"支付"**
   - 订单状态根据拼团状态更新：
     - 如果拼团已成功 → `GROUP_SUCCESS`（已成团）
     - 如果拼团未成功 → `PENDING_GROUP`（待成团）
   - 添加支付信息（`pay_channel`, `pay_reference`）

3. **拼团成功时**
   - `update_orders_on_group_success` 函数只更新 `PENDING_GROUP` 状态的订单
   - **不会影响 `PENDING_PAYMENT` 状态的订单**

4. **后续流程**
   - 团长发货 → `PENDING_PICKUP`（待取件）
   - 用户取件 → `PICKED`（已取件）
   - 交易完成 → `COMPLETED`（交易成功）

## 前端兼容性
前端代码已经正确处理了这个逻辑：
- 通过 `order.status` 显示订单状态
- 通过 `order.pay_channel` 或 `order.pay_reference` 判断是否已支付
- 只有未支付的订单才显示"支付"和"取消"按钮

## 测试建议
1. 创建一个还差1人成团的拼团活动
2. 用户A下单（这笔订单让拼团成功）
3. 验证用户A的订单状态是"待支付"，显示支付按钮
4. 用户A点击支付
5. 验证订单状态变为"已成团"
