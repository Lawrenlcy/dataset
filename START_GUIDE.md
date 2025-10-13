# 🚀 系统启动和问题修复指南

**最后更新**: 2025-10-12

---

## ✅ 已修复的问题

### 1. 后端500错误
**问题**: 
- `GET /api/v1/group-events` - 500错误
- `GET /api/v1/group-events/{id}/orders` - 500错误

**原因**:
- 关联查询权限检查中使用了`current_user.leader`，但这个关系可能未加载
- 需要显式查询leader记录

**修复**:
```python
# 修改前
if not current_user.leader or current_user.leader.id != event.leader_id:

# 修改后
leader = await get_leader_by_user_id(session, current_user.id)
if not leader or leader.id != event.leader_id:
```

### 2. 虚拟环境问题
**问题**: uvicorn从全局Python环境运行，缺少依赖

**修复**: 使用虚拟环境的Python明确运行

---

## 🎯 正确的启动流程（5分钟）

### 步骤1: 启动后端

打开PowerShell/终端：

```bash
cd "E:\university\数据库研讨\backend"
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

**预期输出**:
```
INFO:     Uvicorn running on http://127.0.0.1:8001 (Press CTRL+C to quit)
INFO:     Started reloader process [xxxxx] using WatchFiles
INFO:     Started server process [xxxxx]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

✅ **验证**: 访问 http://localhost:8001/docs 应该看到API文档

---

### 步骤2: 启动前端

打开新的PowerShell/终端：

```bash
cd "E:\university\数据库研讨\frontend"
npm run dev
```

**预期输出**:
```
VITE v5.4.20  ready in 379 ms
➜  Local:   http://localhost:3000/
```

✅ **验证**: 访问 http://localhost:3000/user 应该看到用户中心

---

## 🧪 功能测试清单

### 测试1: 用户端（http://localhost:3000/user）

- [ ] 页面正常加载，看到拼单列表
- [ ] 可以注册新用户
- [ ] 可以登录
- [ ] 可以参团
- [ ] 可以打开支付模态框
- [ ] 可以支付订单
- [ ] 可以取消订单
- [ ] 剩余名额显示正确数字

### 测试2: 团长端（http://localhost:3000/leader）

- [ ] 登录: `18800000001` / `123456`
- [ ] 点击"创建活动"
- [ ] 点击搜索框，显示所有商品列表
- [ ] 输入"苹果"，过滤显示苹果商品
- [ ] 选择商品，显示"✓ 已选择"
- [ ] 设置成团人数和时长
- [ ] 确认创建成功
- [ ] 在"我的活动"看到新创建的活动
- [ ] 显示实时进度（X/Y人，还差Z人）
- [ ] 显示预计收益
- [ ] 点击"🔄 刷新数据"正常工作
- [ ] 有参团用户时显示参与人员列表

### 测试3: 管理员端（http://localhost:3000/admin）

- [ ] 登录: `13800000001` / `123456`
- [ ] 显示KPI数据
- [ ] 显示拼单活动列表
- [ ] 显示库存预警
- [ ] "返回用户中心"按钮正常

---

## 🔧 常见问题排查

### 问题1: 后端启动失败 "No module named 'sqlalchemy'"

**原因**: 没有使用虚拟环境

**解决**:
```bash
# 不要用：uvicorn app.main:app
# 要用：
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

---

### 问题2: 前端显示"剩余 份"（没有数字）

**原因**: 后端返回的数据结构中没有`remaining_qty`字段

**解决**: 已修复，现在前端计算 `required_qty - current_qty`

---

### 问题3: 点击按钮没反应

**可能原因**:
1. 后端没有启动
2. 用户没有登录
3. 前端console有错误

**排查步骤**:
```bash
# 1. 检查后端是否运行
curl http://localhost:8001/docs
# 应该返回HTML

# 2. 检查前端console（F12）
# 查看是否有红色错误信息

# 3. 检查网络请求（F12 → Network）
# 看是否有500或401错误
```

---

### 问题4: 团长创建商品失败

**已修复**: 
- 商品搜索组件现在支持点击显示所有商品
- 权限检查已修复

**测试**:
1. 登录团长账号
2. 点击"创建活动"
3. 点击搜索框 → 应该显示60种商品
4. 输入关键字 → 实时过滤
5. 输入不存在的商品名 → 显示"新建商品"按钮

---

### 问题5: API返回500错误

**检查后端日志**:

后端终端会显示详细错误，例如：
```
ERROR:    Exception in ASGI application
Traceback (most recent call last):
  ...
```

**常见500错误原因**:
1. 数据库连接失败
2. 关联查询失败（已修复）
3. 权限检查错误（已修复）
4. 数据验证失败

---

## 📊 系统状态检查

### 快速健康检查

```bash
# 1. 检查后端
curl http://localhost:8001/docs
# 应该返回Swagger UI

# 2. 检查前端
curl http://localhost:3000
# 应该返回HTML

# 3. 检查数据库
cd backend
.venv\Scripts\python.exe -c "import sqlite3; conn = sqlite3.connect('dev.db'); print('Products:', conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]); print('Events:', conn.execute('SELECT COUNT(*) FROM group_events').fetchone()[0]); conn.close()"
# 应该显示 Products: 60, Events: X
```

---

## 🎯 验收演示准备

### 演示前检查（2分钟）

```bash
# 1. 确保后端运行
# 终端应该显示：INFO:     Waiting for application startup complete

# 2. 确保前端运行
# 终端应该显示：ready in XXX ms

# 3. 清空浏览器缓存
# Chrome: Ctrl+Shift+Delete → 清除缓存

# 4. 验证关键功能
- 访问 http://localhost:3000/user
- 注册一个新用户测试
- 参团并支付
- 切换到团长中心测试创建活动
```

### 演示顺序

1. **用户视角**（5分钟）
   - 展示拼单列表
   - 注册登录
   - 参团
   - 支付流程（三种方式）
   - 订单取消

2. **团长视角**（5分钟）
   - 登录团长账号
   - 商品搜索（点击展开列表）
   - 创建拼单活动
   - 查看实时进度
   - 刷新数据看到参与人员

3. **管理员视角**（2分钟）
   - 登录管理后台
   - 查看KPI
   - 监控拼单活动

---

## 📝 测试账号

| 角色 | 手机号 | 密码 | 说明 |
|------|--------|------|------|
| 团长 | 18800000001 | 123456 | 可创建拼单 |
| 管理员 | 13800000001 | 123456 | 需手动创建 |
| 普通用户 | 现场注册 | 123456 | 任意手机号 |

---

## 🆘 紧急修复

### 如果一切都不工作

```bash
# 1. 停止所有服务（Ctrl+C）

# 2. 重新导入数据
cd backend
.venv\Scripts\python.exe scripts/import_seed_data.py

# 3. 重启后端
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001

# 4. 重启前端
cd ../frontend
npm run dev

# 5. 清除浏览器缓存并刷新
```

---

## ✅ 验收通过标准

- [ ] 所有3个端（用户/团长/管理员）都能正常访问
- [ ] 用户可以注册、登录、参团、支付
- [ ] 团长可以搜索商品、创建拼单、查看进度
- [ ] 拼团达成后状态自动更新为"已成团"
- [ ] 所有按钮都有响应
- [ ] 没有500错误
- [ ] 数据显示正确（剩余名额、库存等）

---

**系统已修复完成，可以进行验收演示！** 🎉

如有问题，请检查：
1. 后端终端的错误日志
2. 前端浏览器console（F12）的错误信息
3. 数据库中的数据是否正确
