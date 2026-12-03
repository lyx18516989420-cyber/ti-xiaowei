# 龙芯虚拟机部署指南

> 本文档指导你将智能电梯扶梯维保系统（后端 + 前端 + 数据）从 Windows 开发机部署到龙芯（loongarch64）虚拟机上。

---

## 一、龙芯平台关键约束

| 依赖 | 龙芯适配情况 | 说明 |
|------|-------------|------|
| Python 3.x | ✅ 系统自带 | 银河麒麟V10 预装 Python 3.7/3.8 |
| pip 包管理 | ⚠️ 需配龙芯源 | 官方 PyPI 部分包无 loongarch64 wheel，需配 `pypi.loongnix.cn` |
| FastAPI / uvicorn | ✅ 纯 Python | 无 C 扩展，直接安装 |
| SQLAlchemy / PyMySQL | ✅ 纯 Python | 无 C 扩展 |
| bcrypt 4.x | ⚠️ 需 Rust 编译 | 龙芯可能无预编译 wheel，需装 Rust 或降级到 bcrypt==3.2.x |
| pypdf / python-docx | ✅ 纯 Python | 无 C 扩展 |
| jieba | ✅ 纯 Python | 无 C 扩展 |
| httpx | ✅ 纯 Python | 无 C 扩展 |
| Node.js / npm | ⚠️ 需龙芯版 | 需从龙芯社区安装，npm 需配龙芯源 |
| MySQL | ✅ 系统包 | `apt install mysql-server` 直接装 |
| Nginx | ✅ 系统包 | `apt install nginx` 直接装 |

---

## 二、Windows 端准备工作

### 2.1 导出数据库数据为 JSON

你的项目已有备份 API（`POST /api/backup/export`），需要先在 Windows 上启动后端，然后调用它导出数据。

```powershell
# 1. 确保 Windows 上后端正在运行
# 2. 登录获取 token
$loginResponse = curl -X POST http://127.0.0.1:8000/api/auth/login `
  -ContentType "application/x-www-form-urlencoded" `
  -Body "username=admin&password=admin123456"
$token = ($loginResponse | ConvertFrom-Json).access_token

# 3. 导出数据
curl -X POST http://127.0.0.1:8000/api/backup/export `
  -Headers @{Authorization = "Bearer $token"} `
  -o backup.json
```

这会导出 15 张业务表的全部数据为 JSON 文件（包含 users、devices、knowledge_files、knowledge_chunks、qa_records 等）。

### 2.2 打包项目代码

在 Windows 上打包，**排除**以下大目录：

```powershell
# 在项目根目录执行
# 排除：node_modules、dist、__pycache__、.git、.venv、uploads/*.log
cd "D:\AAAstudydownload\github\Ti Xiaowei"

# 用 PowerShell 打包
Compress-Archive -Path backend,frontend\src,frontend\package.json,frontend\vite.config.js,frontend\index.html,docs,README.md -DestinationPath project-code.zip -Force

# 同时保留 backup.json
```

需要传到龙芯虚拟机的文件：
- `project-code.zip` — 项目代码
- `backend/requirements.txt` — Python 依赖
- `backend/.env.example` — 环境变量模板
- `docs/knowledge_sources/` — 6个知识库 PDF（如果知识库数据已通过 backup.json 恢复，则不需要）
- `backup.json` — 数据库备份数据

### 2.3 传输到龙芯虚拟机

**方法一：scp（推荐）**
```powershell
# 在 Windows 上执行（替换为你的龙芯虚拟机 IP 和用户名）
scp project-code.zip backup.json backend/requirements.txt backend/.env.example loongson@<龙芯IP>:/home/loongson/
```

**方法二：共享文件夹**

如果使用 VirtualBox / VMware，设置共享文件夹，直接拖拽。

---

## 三、龙芯虚拟机环境安装

### 3.1 安装 MySQL

```bash
# 更新系统
sudo apt update

# 安装 MySQL
sudo apt install -y mysql-server

# 启动并设置开机自启
sudo systemctl start mysql
sudo systemctl enable mysql

# 安全初始化（设置 root 密码）
sudo mysql_secure_installation
# 按提示设置 root 密码，比如：loongson123

# 创建业务数据库
sudo mysql -u root -p
```

在 MySQL 交互界面中执行：

```sql
CREATE DATABASE IF NOT EXISTS intelligent_maintenance
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- 确认创建成功
SHOW DATABASES;

EXIT;
```

### 3.2 安装 Python 环境

```bash
# 确认 Python 版本
python3 --version
# 银河麒麟V10 通常自带 Python 3.7 或 3.8

# 安装 pip 和 venv
sudo apt install -y python3-pip python3-venv

# 配置龙芯 pip 源（关键！）
mkdir -p ~/.pip
cat > ~/.pip/pip.conf << 'EOF'
[global]
timeout = 60
index-url = https://pypi.loongnix.cn/loongson/pypi/+simple
extra-index-url = https://pypi.tuna.tsinghua.edu.cn/simple
trusted-host = pypi.loongnix.cn pypi.tuna.tsinghua.edu.cn
EOF

# 更新 pip
pip3 install -U pip
```

### 3.3 安装后端依赖

```bash
# 解压项目代码
cd /home/loongson
unzip project-code.zip -d maintenance-system
cd maintenance-system/backend

# 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

**如果 bcrypt 安装失败**（龙芯无预编译 wheel）：

```bash
# 方案一：安装 Rust 编译器后重新安装
sudo apt install -y rustc cargo
pip install bcrypt==4.0.1

# 方案二：降级到 bcrypt 3.2.x（不需要 Rust）
pip install bcrypt==3.2.2
# 然后修改 requirements.txt 中 bcrypt==4.0.1 为 bcrypt==3.2.2
```

### 3.4 配置后端环境变量

```bash
# 复制模板
cp .env.example .env

# 编辑 .env
nano .env
```

`.env` 文件内容修改为：

```env
APP_NAME=智能电梯扶梯维保系统
APP_ENV=production
SECRET_KEY=请改成一个随机长字符串
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# 本地 MySQL（密码改为你在 3.1 中设置的）
DATABASE_URL=mysql+pymysql://root:loongson123@localhost:3306/intelligent_maintenance?charset=utf8mb4

UPLOAD_DIR=./uploads

# 大模型配置（使用阿里云百炼）
LLM_API_KEY=你的API Key
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-flash

VISION_API_KEY=你的API Key
VISION_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
VISION_MODEL=qwen3-vl-flash
```

### 3.5 初始化数据库表结构

```bash
# 确保在虚拟环境中
source .venv/bin/activate

# 初始化表结构 + 默认角色 + 默认管理员
python -m app.init_db
```

### 3.6 恢复业务数据

```bash
# 确保 backup.json 在当前目录
# 通过 API 恢复数据（需先启动后端）

# 临时启动后端
uvicorn main:app --host 0.0.0.0 --port 8000 &

# 等待 3 秒让服务启动
sleep 3

# 登录获取 token
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123456" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 恢复数据
curl -X POST http://127.0.0.1:8000/api/backup/import \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@backup.json"

# 停止临时后端
kill %1
```

---

## 四、前端构建与 Nginx 部署

### 4.1 安装 Node.js（龙芯版）

```bash
# 银河麒麟V10 可以直接用 apt 安装
sudo apt install -y nodejs npm

# 验证版本
node --version   # 需要 >= 16
npm --version

# 如果版本太低，使用龙芯社区版本
# 参考：https://docs.loongnix.cn/nodejs/
```

**如果 apt 安装的 Node 版本低于 16**，需从龙芯社区安装：

```bash
# 配置龙芯 npm 源
npm config set registry https://registry.loongnix.cn:4873

# 验证
npm config get registry
```

### 4.2 构建前端

```bash
cd /home/loongson/maintenance-system/frontend

# 安装依赖（使用龙芯 npm 源）
npm install

# 构建生产版本
npm run build

# 构建产物在 dist/ 目录
ls dist/
```

### 4.3 安装并配置 Nginx

```bash
# 安装 Nginx
sudo apt install -y nginx

# 将前端构建产物复制到 Nginx 目录
sudo mkdir -p /var/www/maintenance
sudo cp -r dist/* /var/www/maintenance/

# 创建 Nginx 配置
sudo nano /etc/nginx/sites-available/maintenance
```

配置内容：

```nginx
server {
    listen 80;
    server_name _;  # 接受所有 IP 访问

    # 前端静态文件
    root /var/www/maintenance;
    index index.html;

    # Vue Router 历史模式
    location / {
        try_files $uri $uri/ /index.html;
    }

    # API 反向代理
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # 文件上传大小限制
        client_max_body_size 50M;
    }

    # 静态资源缓存
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
```

```bash
# 启用站点
sudo ln -s /etc/nginx/sites-available/maintenance /etc/nginx/sites-enabled/

# 删除默认站点（避免冲突）
sudo rm -f /etc/nginx/sites-enabled/default

# 测试配置
sudo nginx -t

# 重启 Nginx
sudo systemctl restart nginx
sudo systemctl enable nginx
```

---

## 五、后端服务化（systemd）

### 5.1 创建 systemd 服务

```bash
sudo nano /etc/systemd/system/maintenance-api.service
```

内容：

```ini
[Unit]
Description=智能电梯扶梯维保系统后端
After=network.target mysql.service

[Service]
Type=simple
User=loongson
Group=loongson
WorkingDirectory=/home/loongson/maintenance-system/backend
ExecStart=/home/loongson/maintenance-system/backend/.venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
Restart=always
RestartSec=5
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

```bash
# 重新加载 systemd
sudo systemctl daemon-reload

# 启动并设置开机自启
sudo systemctl start maintenance-api
sudo systemctl enable maintenance-api

# 查看状态
sudo systemctl status maintenance-api

# 查看日志
sudo journalctl -u maintenance-api -f
```

---

## 六、验证部署

### 6.1 本地验证

```bash
# 检查后端
curl http://127.0.0.1:8000/api/health
# 应返回 {"code":200,...}

# 检查数据库连接
curl http://127.0.0.1:8000/api/health/db
# 应返回数据库连接正常

# 检查 Nginx
curl http://127.0.0.1/
# 应返回前端 HTML
```

### 6.2 浏览器访问

在龙芯虚拟机内的浏览器中访问：

```
http://127.0.0.1
```

或在同网段的其他电脑上访问：

```
http://<龙芯虚拟机IP>
```

使用默认账号登录：

```
admin / admin123456
```

### 6.3 常见问题排查

| 问题 | 原因 | 解决方案 |
|------|------|---------|
| 页面白屏 | Nginx 静态文件路径错误 | 检查 `/var/www/maintenance/` 是否有 `index.html` |
| API 返回 502 | 后端未启动 | `sudo systemctl status maintenance-api` |
| API 返回 503 | 数据库连接失败 | 检查 `.env` 中 `DATABASE_URL` 密码 |
| 登录失败 | 数据未恢复 | 重新执行 3.6 恢复数据步骤 |
| 图片上传失败 | Nginx body 大小限制 | 确认 `client_max_body_size 50M` |
| bcrypt 报错 | 龙芯编译问题 | 降级 `bcrypt==3.2.2` |
| npm install 卡住 | npm 源问题 | `npm config set registry https://registry.loongnix.cn:4873` |

---

## 七、完整目录结构（龙芯虚拟机上）

```
/home/loongson/maintenance-system/
├── backend/
│   ├── app/                    # 后端代码
│   ├── main.py                 # FastAPI 入口
│   ├── requirements.txt        # Python 依赖
│   ├── .env                    # 环境变量（含密码，不要泄露）
│   ├── .env.example            # 环境变量模板
│   ├── .venv/                  # Python 虚拟环境
│   └── uploads/                # 上传文件目录
├── frontend/
│   ├── src/                    # 前端源码
│   ├── dist/                   # 构建产物（已复制到 Nginx）
│   ├── package.json
│   └── vite.config.js
├── docs/
│   └── knowledge_sources/      # 知识库 PDF
├── backup.json                 # 数据备份文件
└── README.md

/var/www/maintenance/            # Nginx 静态文件目录
├── index.html
├── assets/
└── ...

/etc/nginx/sites-available/maintenance  # Nginx 配置
/etc/systemd/system/maintenance-api.service  # 后端服务
```

---

## 八、防火墙端口开放

如果龙芯虚拟机有防火墙，需要开放 80 端口：

```bash
# 银河麒麟防火墙
sudo firewall-cmd --permanent --add-port=80/tcp
sudo firewall-cmd --reload

# 或者 ufw
sudo ufw allow 80/tcp
```

---

## 九、后续维护

### 更新代码

```bash
cd /home/loongson/maintenance-system
# 替换新代码后
cd backend && source .venv/bin/activate && pip install -r requirements.txt
cd ../frontend && npm install && npm run build && sudo cp -r dist/* /var/www/maintenance/
sudo systemctl restart maintenance-api
```

### 数据备份

```bash
# 导出
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123456" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
curl -X POST http://127.0.0.1:8000/api/backup/export \
  -H "Authorization: Bearer $TOKEN" -o backup-$(date +%Y%m%d).json
```
