# 社区团购拼单系统

一个基于 FastAPI + React 的社区团购拼单系统，支持团长发起拼单、用户参与拼团、订单管理等功能。

## 项目特点

- 🎨 **Brutalist 设计风格** - 独特的视觉体验
- 👥 **多角色系统** - 支持普通用户、团长、管理员三种角色
- 📦 **完整的拼团流程** - 从发起到成团、支付、配送一站式管理
- 🏪 **商品管理** - 支持分类、库存、预警等功能
- 📍 **自提点管理** - 灵活的配送方式
- 📊 **数据统计** - 销售分析、订单管理等

## 技术栈

### 后端
- **FastAPI** - 高性能 Python Web 框架
- **SQLAlchemy** - ORM 框架
- **SQLite** - 数据库
- **Alembic** - 数据库迁移工具
- **Pydantic** - 数据验证

### 前端
- **React 18** - UI 框架
- **Vite** - 构建工具
- **Tailwind CSS** - CSS 框架
- **Lucide React** - 图标库

## 项目结构

```
├── backend/                # 后端代码
│   ├── app/               # 应用主目录
│   │   ├── api/          # API 路由
│   │   ├── models/       # 数据模型
│   │   ├── schemas/      # Pydantic schemas
│   │   ├── services/     # 业务逻辑
│   │   ├── core/         # 核心配置
│   │   └── db/           # 数据库配置
│   ├── alembic/          # 数据库迁移
│   ├── scripts/          # 工具脚本
│   ├── tests/            # 测试文件
│   └── dev.db            # SQLite 数据库（包含演示数据）
├── frontend/             # 前端代码
│   ├── src/
│   │   ├── components/  # React 组件
│   │   ├── pages/       # 页面组件
│   │   └── utils/       # 工具函数
│   └── public/          # 静态资源
└── docs/                # 文档
```

## 快速开始

### 前置要求

- Python 3.12+
- Node.js 16+
- npm 或 yarn

### 1. 克隆项目

```bash
git clone <repository-url>
cd community-groupbuy
```

### 2. 启动后端

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 启动服务器
uvicorn app.main:app --reload --port 8000
```

### 3. 启动前端

在新的终端窗口中：

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

### 4. 访问系统

- 前端: http://localhost:3000
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs

## 测试账号

项目已包含演示数据，可以直接使用以下账号登录：

### 管理员账号
- 手机号: `13800000001`
- 密码: `123456`
- 权限: 管理员控制台，可审核团长申请、查看所有数据

### 团长账号
- 梁团长: `18800000001` / `123456`
- 陈团长: `18800000002` / `123456`
- 杨团长: `18800000003` / `123456`
- 赵团长: `18800000004` / `123456`
- 权限: 创建商品、发起拼团、管理订单

### 普通用户账号
- 手机号: `18900000001` ~ `18900000050` (共50个用户)
- 密码: `123456`
- 权限: 浏览商品、参与拼团、下单

示例登录账号：
- `18900000001` / `123456`
- `18900000002` / `123456`
- ... (以此类推到 18900000050)

## 主要功能

### 用户端
- ✅ 浏览拼团商品
- ✅ 参与拼团活动
- ✅ 在线支付（微信/支付宝）
- ✅ 查看订单状态
- ✅ 选择自提点
- ✅ 订单评价

### 团长端
- ✅ 申请成为团长
- ✅ 创建和管理商品
- ✅ 发起拼团活动
- ✅ 管理自提点
- ✅ 查看订单列表
- ✅ 订单发货

### 管理员端
- ✅ 审核团长申请
- ✅ 查看统计数据
- ✅ 库存预警管理
- ✅ 查看拼单活动
- ✅ 销售分析

## 数据库管理

### 重置数据库

如果需要清空所有数据并重新开始：

```bash
cd backend
python scripts/reset_database.py
```

### 创建演示数据

重置数据库后，可以运行以下脚本创建完整的演示数据：

```bash
# 1. 创建测试账号
python scripts/create_test_accounts.py

# 2. 设置团长和商品
python scripts/setup_leaders_and_products.py

# 3. 创建演示数据（活动、订单等）
python scripts/create_demo_data.py

# 4. 创建库存预警
python scripts/create_stock_alerts.py
```

## API 文档

启动后端服务后，访问以下地址查看完整的 API 文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 开发说明

### 添加新的 API 路由

1. 在 `backend/app/api/v1/` 中创建新的路由文件
2. 在 `backend/app/api/v1/router.py` 中注册路由
3. 在 `backend/app/services/` 中实现业务逻辑

### 添加新的数据模型

1. 在 `backend/app/models/` 中定义模型
2. 在 `backend/app/schemas/` 中定义 schema
3. 使用 Alembic 创建迁移文件

```bash
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```

### 前端组件开发

- 所有可复用组件放在 `frontend/src/components/`
- 页面组件放在 `frontend/src/pages/`
- 遵循 Brutalist 设计风格

## 故障排除

### 后端无法启动

1. 检查 Python 版本是否为 3.12+
2. 确认所有依赖已安装
3. 检查 8000 端口是否被占用

### 前端无法启动

1. 删除 `node_modules` 并重新安装
2. 清除 npm 缓存: `npm cache clean --force`
3. 检查 3000 端口是否被占用

### 数据库错误

1. 删除 `backend/dev.db`
2. 运行 `alembic upgrade head`
3. 运行演示数据脚本

## 贡献指南

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 许可证

本项目仅用于学习和演示目的。

## 联系方式

如有问题或建议，欢迎提交 Issue。
