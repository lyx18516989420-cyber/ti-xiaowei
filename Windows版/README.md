# 梯小维 - 智能电梯扶梯维保辅助系统 v2

面向电梯、扶梯日常维保和故障处置场景的多模态知识检索与标准化作业辅助系统。集知识库管理、故障检索、智能检修建议生成、标准化点检、三维设备可视化、多模态检索于一体。

## 技术栈

- **后端**：FastAPI + SQLAlchemy + JWT + PyMySQL
- **前端**：Vue3 + Element Plus + Vite + Three.js
- **数据库**：MySQL 8.0+（本地）
- **大模型**：OpenAI 兼容 API（阿里云百炼 qwen-flash / qwen3-vl-flash）

## 环境要求

1. Python 3.10+
2. Node.js 18+（仅前端开发需要，生产部署用 dist 产物）
3. MySQL 8.0+（本地安装）

## Windows 快速启动

### 1. 数据库准备

在 MySQL 中创建业务库：

```sql
CREATE DATABASE IF NOT EXISTS intelligent_maintenance
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

### 2. 后端配置

进入 backend 目录，安装依赖：

```powershell
cd backend
pip install -r requirements.txt
```

编辑 `backend/.env`，修改数据库密码为你的 MySQL 密码：

```env
DATABASE_URL=mysql+pymysql://root:你的MySQL密码@localhost:3306/intelligent_maintenance?charset=utf8mb4
```

### 3. 初始化数据库

```powershell
cd backend
python -m app.init_db
```

初始化脚本会创建所有业务表、索引和默认账号（admin / admin123456，worker / worker123）。

### 4. 导入备份数据（可选）

项目根目录的 `backup.json` 包含 16 张表共 1222 条预置数据（设备、知识库、工单、故障案例等）。

启动后端服务后，以管理员身份登录系统，进入「数据备份与恢复」页面，上传 `backup.json` 即可导入。

### 5. 启动服务

**生产模式**（单端口，前后端合一）：

```powershell
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

`main.py` 已挂载 `frontend/dist` 为静态文件，单端口 8000 同时提供前后端服务。

**开发模式**（前后端分离）：

```powershell
# 终端1 - 后端
cd backend
uvicorn main:app --reload --port 8000

# 终端2 - 前端
cd frontend
npm install
npm run dev
```

### 6. 访问系统

- 生产模式：http://localhost:8000
- 开发模式前端：http://localhost:5173

**默认账号**：

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123456 |
| 工人 | worker | worker123 |

## 大模型 API 配置

系统使用阿里云百炼 API，配置在 `backend/.env`：

```env
LLM_API_KEY=你的API Key
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-flash

VISION_API_KEY=你的API Key
VISION_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
VISION_MODEL=qwen3-vl-flash
```

- **文本模型**（qwen-flash）：检修建议生成、RAG 检索增强
- **视觉模型**（qwen3-vl-flash）：图片故障识别、多模态检索

如未配置 API Key，系统仍可正常运行，但智能检修建议和多模态检索功能不可用。

## 目录结构

```
TXW/
├── README.md                  ← 本文件
├── backup.json                ← 备份数据（16表1222条）
│
├── backend/                   ← 后端
│   ├── main.py                ← FastAPI 入口（含前端静态文件挂载）
│   ├── requirements.txt       ← Python 依赖
│   ├── .env                   ← 运行配置（含数据库连接+API Key）
│   ├── README.md              ← 后端接口说明
│   ├── seed_qa_data.py        ← QA 标注数据种子脚本
│   ├── uploads/               ← 知识库解析后的 txt 片段
│   └── app/
│       ├── api/               ← 15 个 API 路由模块
│       ├── core/              ← 配置/数据库/安全
│       ├── models/            ← 数据模型
│       ├── schemas/           ← 数据校验模式
│       ├── services/          ← 业务服务（LLM/Vision/Embedding/QA...）
│       ├── utils/             ← 工具函数
│       ├── init_db.py         ← 数据库初始化
│       └── seed_*.py          ← 种子数据脚本
│
├── frontend/                  ← 前端
│   ├── dist/                  ← 构建产物（可直接部署）
│   ├── src/                   ← 源码
│   │   ├── api/               ← API 请求模块
│   │   ├── components/        ← 公共组件（含 3D 模型）
│   │   ├── layout/            ← 布局（管理员/工人）
│   │   ├── router/            ← 路由
│   │   ├── stores/            ← Pinia 状态管理
│   │   ├── styles/            ← 全局样式
│   │   └── views/             ← 页面组件
│   ├── package.json
│   ├── vite.config.js
│   └── index.html
│
└── docs/                      ← 文档与资源
    ├── knowledge_sources/     ← 6 个电梯维保 PDF（知识库来源）
    ├── seed_data_reference.md ← 种子数据参考
    └── worker-dashboard-screenshot.png
```

## 核心功能

### 管理员端

1. 数据概览（设备/工单/故障/知识库统计）
2. 用户管理
3. 角色管理
4. 设备管理（含 Three.js 三维可视化）
5. 知识库管理（文档上传→自动解析→文本切片→入库）
6. 知识图谱可视化
7. 故障案例审核
8. 工单管理
9. 多模态检索
10. 检修建议复核（生成→结构化展示→参考来源→标注→回写知识库）
11. 维保记录管理
12. 快捷短语管理
13. 消息通知
14. 审计日志
15. 数据备份与恢复

### 工人端

1. 工作台首页
2. 执行工单（含合规校验）
3. 故障检索（多模态检索+检修建议生成）
4. 维保记录
5. 案例上报
6. 知识检索（语义检索）
7. 知识图谱
8. 设备查询
9. 快捷短语
10. 消息中心
11. 离线数据
12. 工作统计
13. 个人中心

## 技术说明

- 后端入口为 `backend/main.py`（不是 `app.main`）
- 登录 API 用 OAuth2PasswordRequestForm（form-data）
- 生产模式：main.py 挂载 frontend/dist 为静态文件 + SPA fallback
- QARecord 有双外键指向 users.id，relationship 必须指定 `foreign_keys=[]`
- 标注 API 的 `correction` 传空字符串正常，传 None 会 500
- 3D 可视化组件使用 Three.js（电梯/扶梯三维模型，可旋转查看部件状态）

## 安全说明

- `.env` 文件含数据库密码和 API Key，请勿提交到 Git
- 系统生成的检修建议仅作辅助参考，不替代人工判断
- 电梯、扶梯检修应由具备资质的维保人员执行
