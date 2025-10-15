# 部署指南 - Cloudflare Pages + Render.com

**完全免费，无需信用卡** ✨

---

## 📋 部署前准备

1. GitHub 账号（用于代码托管）
2. Cloudflare 账号（免费，[注册](https://dash.cloudflare.com/sign-up)）
3. Render.com 账号（免费，[注册](https://render.com)）

---

## 🚀 第一步：推送代码到 GitHub

### 1. 创建 GitHub 仓库

1. 访问 [GitHub](https://github.com/new)
2. 创建新仓库（比如：`community-groupbuy`）
3. **不要**勾选 "Initialize with README"
4. 点击 "Create repository"

### 2. 推送代码

```bash
# 在项目目录下执行
cd E:\university\数据库研讨

# 添加远程仓库（替换成你的仓库地址）
git remote add origin https://github.com/你的用户名/community-groupbuy.git

# 推送代码
git push -u origin master
```

---

## 🔧 第二步：部署后端到 Render.com

### 1. 登录 Render.com

访问 [Render.com](https://render.com) 并登录

### 2. 创建 Web Service

1. 点击 **"New +"** → **"Web Service"**
2. 连接你的 GitHub 仓库
3. 选择刚才创建的仓库

### 3. 配置服务

填写以下信息：

**基本设置：**
- **Name**: `community-groupbuy-api`
- **Region**: `Singapore` (选择离你最近的)
- **Branch**: `master`
- **Root Directory**: 留空
- **Runtime**: `Python 3`
- **Build Command**: 
  ```bash
  cd backend && pip install -r requirements.txt
  ```
- **Start Command**:
  ```bash
  cd backend && uvicorn app.main:app --host 0.0.0.0 --port $PORT
  ```

**实例类型：**
- 选择 **Free** （免费）

### 4. 配置环境变量

点击 **"Advanced"** → **"Add Environment Variable"**，添加：

| Key | Value |
|-----|-------|
| `PYTHON_VERSION` | `3.12.0` |
| `DATABASE_URL` | `sqlite+aiosqlite:///./dev.db` |
| `SECRET_KEY` | `your-secret-key-change-this-in-production` |
| `CORS_ORIGINS` | `["*"]` |

### 5. 配置持久化存储（重要！保存数据库）

1. 滚动到 **"Disks"** 部分
2. 点击 **"Add Disk"**
3. 配置：
   - **Name**: `data`
   - **Mount Path**: `/opt/render/project/src/backend`
   - **Size**: `1 GB` (免费)

### 6. 创建服务

点击 **"Create Web Service"**

### 7. 等待部署完成

- 首次部署需要 3-5 分钟
- 查看日志确认部署成功
- 记下你的后端 URL（比如：`https://community-groupbuy-api.onrender.com`）

### 8. 初始化数据库

部署完成后，需要初始化数据：

1. 在 Render Dashboard 找到你的服务
2. 点击 **"Shell"** 标签（右上角）
3. 运行以下命令：

```bash
cd backend
python scripts/create_test_accounts.py
python scripts/setup_leaders_and_products.py
python scripts/create_demo_data.py
python scripts/create_stock_alerts.py
```

---

## 🌐 第三步：部署前端到 Cloudflare Pages

### 1. 登录 Cloudflare

访问 [Cloudflare Dashboard](https://dash.cloudflare.com) 并登录

### 2. 创建 Pages 项目

1. 左侧菜单点击 **"Workers & Pages"**
2. 点击 **"Create application"**
3. 选择 **"Pages"** 标签
4. 点击 **"Connect to Git"**

### 3. 连接 GitHub

1. 授权 Cloudflare 访问你的 GitHub
2. 选择你的仓库：`community-groupbuy`

### 4. 配置构建设置

**基本设置：**
- **Project name**: `community-groupbuy`
- **Production branch**: `master`

**构建配置：**
- **Framework preset**: `Vite`
- **Build command**: `npm run build`
- **Build output directory**: `dist`
- **Root directory**: `frontend`

### 5. 配置环境变量

点击 **"Environment variables (advanced)"**

添加环境变量：

| Variable name | Value |
|--------------|-------|
| `VITE_API_BASE_URL` | `https://你的后端域名.onrender.com` |

**重要**：将 `https://你的后端域名.onrender.com` 替换为第二步中记下的 Render 后端 URL

### 6. 部署

1. 点击 **"Save and Deploy"**
2. 等待构建完成（约 2-3 分钟）
3. 部署成功后会显示你的网站 URL（如：`https://community-groupbuy.pages.dev`）

---

## ✅ 第四步：验证部署

### 1. 访问前端

打开 Cloudflare Pages 提供的 URL：`https://你的项目.pages.dev`

### 2. 测试登录

使用测试账号登录：

**管理员：**
- 手机号：`13800000001`
- 密码：`123456`

**团长：**
- 手机号：`18800000001`
- 密码：`123456`

**普通用户：**
- 手机号：`13900000001`
- 密码：`123456`

### 3. 检查功能

- ✅ 能否正常登录
- ✅ 能否看到商品列表
- ✅ 能否参与拼团
- ✅ 管理员能否审核团长

---

## 🔄 后续更新

### 更新代码

```bash
# 本地修改代码后
git add .
git commit -m "update: 你的更新说明"
git push

# Cloudflare Pages 和 Render 会自动重新部署
```

---

## ⚠️ 重要提示

### Render.com 免费版限制

1. **15分钟无访问会休眠**
   - 第一次访问会慢 30 秒左右
   - 之后正常使用

2. **解决休眠问题**（可选）

**方案一：使用 Cron-job.org（免费）**

1. 访问 [Cron-job.org](https://cron-job.org)
2. 注册账号
3. 创建新任务：
   - URL: `https://你的后端.onrender.com/docs`
   - 间隔: 每 10 分钟
   - 保持服务活跃

**方案二：Cloudflare Workers 定时任务**

在 Cloudflare Dashboard 创建 Worker：

```javascript
// Keep backend alive
export default {
  async scheduled(event, env, ctx) {
    await fetch('https://你的后端.onrender.com/docs');
  }
}

// 配置 Cron Trigger: */10 * * * * (每10分钟)
```

---

## 🐛 常见问题

### 1. 后端 500 错误

**原因**：数据库未初始化

**解决**：
1. 进入 Render Shell
2. 运行初始化脚本：
   ```bash
   cd backend
   python scripts/create_test_accounts.py
   python scripts/setup_leaders_and_products.py
   ```

### 2. 前端无法连接后端

**原因**：CORS 配置或 API URL 错误

**解决**：
1. 检查 Cloudflare Pages 环境变量 `VITE_API_BASE_URL`
2. 确保后端环境变量 `CORS_ORIGINS` 设置为 `["*"]`
3. 重新部署前端

### 3. 数据丢失

**原因**：未配置持久化磁盘

**解决**：
1. 在 Render 服务设置中添加 Disk
2. Mount Path: `/opt/render/project/src/backend`
3. 重新部署并初始化数据

### 4. 后端启动慢/休眠

**原因**：Render 免费版特性

**解决**：
- 使用 Cron-job.org 定时访问
- 或升级到 Render 付费版（$7/月）

---

## 📊 费用说明

- **Cloudflare Pages**: 完全免费
- **Render.com Web Service**: 完全免费
- **Render.com Disk (1GB)**: 完全免费
- **总计**: **0 元/月** ✨

---

## 🎉 完成！

你的社区团购系统现在已经部署到云端了！

**前端地址**: `https://你的项目.pages.dev`
**后端地址**: `https://你的后端.onrender.com`
**API 文档**: `https://你的后端.onrender.com/docs`

分享给朋友们试用吧！🚀
