# 智能电梯扶梯维保系统 - 龙芯部署包

## 快速使用

### 首次安装

1. 将整个 `long/` 文件夹拷贝到龙芯机器上（例如 `~/maintenance/`）
2. 打开终端，执行以下命令（只需一次）：

```bash
cd ~/maintenance        # 替换为你实际解压的路径
bash install.sh
```

3. 安装完成后，创建桌面快捷方式（双击即用）：

```bash
bash create-shortcut.sh
```

安装脚本会自动完成：
- **安装系统级编译依赖**（gcc、libxml2-dev、libxslt1-dev 等，需要 sudo 权限）
- 创建 Python 虚拟环境
- 安装所有依赖（使用龙芯 pip 源加速，lxml 从源码编译）
- 创建 SQLite 数据库
- 初始化表结构 + 默认账号
- 导入备份数据（1206 条记录，15 张表）

> **注意**：install.sh 需要在有 sudo 权限的账户下运行，因为要安装系统编译依赖。
> 如果没有 sudo 权限，请联系管理员先手动执行：
> ```bash
> sudo apt-get update
> sudo apt-get install -y python3 python3-pip python3-venv python3-dev gcc g++ make libxml2-dev libxslt1-dev libffi-dev libssl-dev curl
> ```

### 日常使用

**方式一：桌面快捷方式（推荐）**
- 双击桌面上的「维保系统-启动」图标

**方式二：终端运行**
```bash
cd ~/maintenance
bash start.sh
```

启动后会自动打开浏览器访问 `http://localhost:8000`。

### 默认账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 管理员 | admin | admin123456 |
| 工人 | worker | worker123 |

---

## 常见问题

### Q: 双击 .sh 文件打开了记事本/文本编辑器
这是龙芯桌面环境的默认行为。解决方法：
1. 右键 .sh 文件 → 属性 → 打开方式 → 选"在终端中运行"
2. 或者直接用终端运行：`bash install.sh`

### Q: 双击 .sh 打开了空终端就关闭了
运行 `bash create-shortcut.sh` 创建桌面快捷方式，然后双击桌面图标运行。
或者直接在终端中输入 `bash start.sh`。

### Q: install.sh 报错 "未找到 Python"
```bash
sudo apt install python3 python3-pip python3-venv curl
```

### Q: pip 安装 lxml 失败（编译报错）
lxml 在龙芯上没有预编译 wheel，需要从源码编译。确保系统依赖已安装：
```bash
# Debian/Ubuntu 系（龙芯桌面版）
sudo apt-get update
sudo apt-get install -y python3-dev gcc g++ make libxml2-dev libxslt1-dev libffi-dev libssl-dev

# 然后重新运行
bash install.sh
```
如果仍然失败，手动测试编译：
```bash
cd backend && source venv/bin/activate
pip install lxml
```
查看具体编译错误信息。

### Q: 启动后浏览器没自动打开
手动打开浏览器，访问 `http://localhost:8000`

### Q: 端口 8000 被占用
编辑 `start.sh`，把 `--port 8000` 改成其他端口（如 9000）

### Q: 想重置数据
```bash
rm -f backend/data/maintenance.db
bash install.sh
```

### Q: 服务日志在哪
`uvicorn.log`（在 long/ 根目录下）

---

## 目录结构

```
long/
├── install.sh              ← 首次安装（终端运行 bash install.sh）
├── start.sh                ← 启动系统（终端运行 bash start.sh）
├── create-shortcut.sh      ← 创建桌面快捷方式
├── backup.json             ← 备份数据（15表1206条）
├── DEPLOY-README.md        ← 本文件
├── docs/                   ← 部署文档
├── backend/
│   ├── main.py             ← 后端入口（已挂载前端）
│   ├── requirements.txt
│   ├── .env.example        ← 环境变量模板
│   ├── app/                ← 后端代码
│   ├── uploads/            ← 上传文件目录
│   └── venv/               ← 安装后自动生成
│   └── data/               ← 安装后自动生成（SQLite数据库）
└── frontend/
    └── dist/               ← 前端编译产物（已嵌入后端）
```

## 技术说明

- **数据库**：SQLite（零配置，文件位于 `backend/data/maintenance.db`）
- **前端**：Vue3 编译产物已挂载到 FastAPI 静态服务，无需单独启动
- **后端**：FastAPI + Uvicorn，监听 8000 端口
- **浏览器**：通过 `xdg-open` 自动打开系统默认浏览器
