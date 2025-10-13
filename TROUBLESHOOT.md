# 🔧 问题排查指南

## 当前问题: 团长创建拼单返回500错误

### 已确认的事实
✅ 后端代码逻辑正常（test_create_event.py 测试通过）  
✅ 数据库数据正常（团长账号存在，Leader ID=7）  
✅ 后端服务在运行（端口8001已监听）  
✅ 前端代理配置正确（vite.config.js）  

### 可能的问题

#### 1. 多个后端进程冲突
**症状**: netstat显示两个进程监听8001  
**解决**:
```powershell
# 停止所有Python进程
Get-Process python | Where-Object {$_.Path -like "*数据库研讨*"} | Stop-Process -Force

# 重新启动
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

#### 2. 请求体格式问题
**检查**: 前端发送的JSON是否符合后端schema  
**预期格式**:
```json
{
  "product_id": 1,
  "required_qty": 10,
  "limit_per_user": 5,
  "start_at": "2025-01-12T10:00:00",
  "end_at": "2025-01-13T10:00:00"
}
```

#### 3. 认证Token问题
**检查**: localStorage中的token是否有效  
**测试**:
```javascript
// 在浏览器Console执行
console.log(localStorage.getItem('auth'))
```

#### 4. CORS问题
**症状**: Network面板显示OPTIONS请求失败  
**检查**: 后端CORS配置

---

## 诊断步骤

### 步骤1: 查看后端日志
已添加日志中间件，后端终端会显示：
```
INFO - GET /api/v1/products
INFO - Response status: 200
ERROR - Request failed: ValueError: Leader profile missing
```

### 步骤2: 检查浏览器Console
F12 → Console，查看错误信息：
```javascript
POST http://localhost:3000/api/v1/group-events 500 (Internal Server Error)
```

### 步骤3: 检查Network
F12 → Network → 找到失败的请求：
- Request Headers: 是否包含 `Authorization: Bearer xxx`
- Request Payload: JSON格式是否正确
- Response: 查看错误detail

### 步骤4: 直接测试API
使用curl或Postman测试：
```bash
# 1. 登录获取token
curl -X POST http://localhost:8001/api/v1/auth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=18800000001&password=123456"

# 2. 创建拼单
curl -X POST http://localhost:8001/api/v1/group-events \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "product_id": 1,
    "required_qty": 10,
    "limit_per_user": 5,
    "start_at": "2025-01-12T10:00:00",
    "end_at": "2025-01-13T10:00:00"
  }'
```

---

## 快速修复

### 修复1: 清理并重启后端
```powershell
# 停止所有
Get-Process python | Where-Object {$_.Path -like "*数据库研讨*"} | Stop-Process -Force

# 等待2秒
Start-Sleep -Seconds 2

# 重新启动
cd "E:\university\数据库研讨\backend"
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

### 修复2: 重新登录
前端可能token过期：
1. 退出登录
2. 清除浏览器缓存（Ctrl+Shift+Delete）
3. 重新登录

### 修复3: 检查数据库
```bash
cd backend
.venv\Scripts\python.exe -c "
import sqlite3
conn = sqlite3.connect('dev.db')
c = conn.cursor()
# 检查团长
c.execute('SELECT * FROM leaders WHERE id=7')
print('Leader:', c.fetchone())
# 检查产品
c.execute('SELECT id, name FROM products WHERE id=1')
print('Product:', c.fetchone())
conn.close()
"
```

---

## 常见错误代码

### 500 Internal Server Error
- 后端代码错误
- 数据库约束失败
- 未处理的异常

### 401 Unauthorized
- Token missing
- Token expired  
- Token invalid

### 403 Forbidden
- 权限不足
- 不是团长角色

### 400 Bad Request
- 请求体格式错误
- 数据验证失败
- 缺少必需字段

---

## 验证测试

### 测试脚本已通过
```
[OK] User found: ID=34, Role=UserRole.LEADER
[OK] Leader found: ID=7, Verified=True
[OK] Event created: ID=11
```

这证明后端逻辑是正常的，问题在于HTTP请求层面。

---

## 下一步行动

1. **查看后端终端日志** - 寻找ERROR日志
2. **查看前端Console** - 确认请求详情
3. **确保只有一个后端进程** - 避免端口冲突
4. **使用API文档测试** - http://localhost:8001/docs
5. **检查token有效性** - Console查看localStorage

---

## 联系点

如果以上都无法解决：
1. 截图后端终端的完整错误日志
2. 截图浏览器Network面板的请求详情
3. 检查是否有防火墙/代理软件干扰

