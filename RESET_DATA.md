# 🔄 重置数据库数据

**问题**: 数据库中商品名称显示乱码（如"环境b"等）

**原因**: 数据库中还是旧的随机生成数据，需要重新导入

---

## ✅ 解决方案（3分钟）

### 方法1: 使用Python脚本（推荐）

```bash
cd backend
.venv\Scripts\activate

# 步骤1: 清空旧数据
python scripts/reset_database.py
# 输入: yes

# 步骤2: 导入新数据
python scripts/import_seed_data.py
```

**预期输出**:
```
Importing categories...
  - Imported 18 categories
Importing products...
  - Imported 60 products
  - Created 60 inventory records

✓ Seed data imported successfully!

Products imported:
- 生鲜果蔬: 15种
- 肉禽蛋品: 9种
- 粮油调味: 9种
- 日用百货: 6种
- 休闲零食: 9种
- 补充商品: 12种
Total: 60 products
```

### 方法2: 使用SQL（如果使用MySQL）

```bash
# 清空数据
mysql -u root -p groupbuy -e "SET FOREIGN_KEY_CHECKS=0; TRUNCATE TABLE products; TRUNCATE TABLE inventories; TRUNCATE TABLE categories; SET FOREIGN_KEY_CHECKS=1;"

# 导入新数据
mysql -u root -p groupbuy < sql/seed.sql
```

---

## 📋 验证数据

### 验证商品名称

```bash
cd backend
.venv\Scripts\python.exe -c "import sqlite3; conn = sqlite3.connect('dev.db'); c = conn.cursor(); c.execute('SELECT id, name, price, group_price FROM products LIMIT 10'); [print(f'{r[0]}. {r[1]} - ¥{r[2]}/¥{r[3]}') for r in c.fetchall()]; conn.close()"
```

**预期输出**:
```
1. 烟台红富士苹果 5斤装 - ¥39.9/¥29.9
2. 海南金煌芒果 3斤 - ¥45.0/¥35.0
3. 新疆阿克苏苹果 10斤 - ¥68.0/¥55.0
4. 越南进口红心火龙果 4个装 - ¥32.8/¥25.8
5. 智利进口车厘子 1kg - ¥128.0/¥98.0
...
```

### 验证库存

```bash
.venv\Scripts\python.exe -c "import sqlite3; conn = sqlite3.connect('dev.db'); c = conn.cursor(); c.execute('SELECT p.id, p.name, i.stock_qty FROM products p LEFT JOIN inventories i ON p.id=i.product_id LIMIT 10'); [print(f'{r[0]}. {r[1]} - 库存:{r[2]}') for r in c.fetchall()]; conn.close()"
```

**预期输出**:
```
1. 烟台红富士苹果 5斤装 - 库存:100
2. 海南金煌芒果 3斤 - 库存:100
3. 新疆阿克苏苹果 10斤 - 库存:100
...
```

---

## 🔧 重启服务

数据导入后，重启后端和前端：

### 后端
```bash
# Ctrl+C 停止当前后端
cd backend
.venv\Scripts\activate
uvicorn app.main:app --reload --port 8001
```

### 前端
```bash
# Ctrl+C 停止当前前端
cd frontend
npm run dev
```

---

## ✅ 验证修复

### 1. 访问团长中心
```
URL: http://localhost:3000/leader
登录: 18800000001 / 123456
```

**检查点**:
- [ ] "可用商品"列表显示正确的商品名称
- [ ] 显示库存数字（如"库存: 100"）
- [ ] 商品价格正确显示

### 2. 搜索商品
```
1. 点击"创建活动"
2. 在搜索框输入"苹果"
3. 应该看到：
   - 烟台红富士苹果 5斤装
   - 新疆阿克苏苹果 10斤
```

---

## 📊 新数据概览

### 商品分类
| 分类 | 数量 | 示例商品 |
|------|------|----------|
| 生鲜果蔬 | 15种 | 烟台红富士苹果、海南芒果、有机西红柿 |
| 肉禽蛋品 | 9种 | 五花肉、土鸡、草鸡蛋 |
| 粮油调味 | 9种 | 五常大米、鲁花花生油、海天酱油 |
| 日用百货 | 6种 | 维达抽纸、奥妙洗衣液 |
| 休闲零食 | 9种 | 三只松鼠坚果、费列罗巧克力 |
| 补充商品 | 12种 | 云南沃柑、牛肉卷、面粉 |

**总计**: 60种精选商品

### 价格范围
- 最低: ¥6.00 (山东白菜)
- 最高: ¥128.00 (智利车厘子)
- 平均: ¥40-50

### 库存设置
- 所有商品初始库存: 100
- 低库存预警阈值: 10

---

## 🚨 常见问题

### Q: 执行reset_database.py时提示"Cannot import"？
**A**: 确保在backend目录下执行，且虚拟环境已激活

### Q: 数据导入后前端还是显示旧数据？
**A**: 
1. 刷新浏览器（F5或Ctrl+F5强制刷新）
2. 清除浏览器缓存
3. 检查后端是否重启

### Q: 库存还是显示"库存: undefined"？
**A**: 
- 前端已修复为 `product.inventory?.stock_qty || 0`
- 重启前端: `npm run dev`

### Q: 想要添加更多商品？
**A**: 编辑 `backend/scripts/import_seed_data.py` 中的 `PRODUCTS_DATA` 列表

---

## 📝 数据导入脚本说明

### reset_database.py
- 删除所有表数据
- 重置自增ID
- 保留表结构

### import_seed_data.py
- 导入18个分类
- 导入60种商品
- 自动创建库存记录
- 设置合理的价格

---

**修复完成后，商品名称将显示为真实的商品名称，库存也会正确显示！** ✅
