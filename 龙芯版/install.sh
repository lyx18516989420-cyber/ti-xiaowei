#!/bin/sh
# ============================================================
# 智能电梯扶梯维保系统 - 龙芯首次安装脚本
# 自动安装所有系统级编译依赖 + Python 依赖 + 数据库 + 数据导入
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

echo "========================================"
echo "  智能电梯扶梯维保系统 - 首次安装"
echo "========================================"
echo ""

# ---------- 辅助函数 ----------
has_sudo() {
    command -v sudo >/dev/null 2>&1
}

run_root() {
    if has_sudo; then
        sudo "$@"
    else
        "$@"
    fi
}

# ---------- [1/7] 安装系统级编译依赖 ----------
echo "[1/7] 安装系统级编译依赖（需要 root 权限）..."
echo "  说明：lxml（python-docx 依赖）在龙芯上需要从源码编译，"
echo "        需要libxml2/libxslt开发头文件 + gcc 编译器。"
echo ""

# 检测包管理器
PKG_MANAGER=""
if command -v apt-get >/dev/null 2>&1; then
    PKG_MANAGER="apt-get"
elif command -v apt >/dev/null 2>&1; then
    PKG_MANAGER="apt"
elif command -v yum >/dev/null 2>&1; then
    PKG_MANAGER="yum"
elif command -v dnf >/dev/null 2>&1; then
    PKG_MANAGER="dnf"
elif command -v pacman >/dev/null 2>&1; then
    PKG_MANAGER="pacman"
fi

if [ -z "$PKG_MANAGER" ]; then
    echo "[错误] 无法识别系统包管理器（apt/yum/dnf/pacman）"
    echo "请手动安装以下系统依赖后重试："
    echo "  - gcc / make（C 编译器）"
    echo "  - python3-dev / python3-devel（Python 开发头文件）"
    echo "  - libxml2-dev / libxml2-devel（XML 解析库）"
    echo "  - libxslt1-dev / libxslt-devel（XSLT 转换库）"
    echo ""
    echo "按回车键退出..."
    read dummy
    exit 1
fi

echo "  检测到包管理器: $PKG_MANAGER"

if [ "$PKG_MANAGER" = "apt-get" ] || [ "$PKG_MANAGER" = "apt" ]; then
    SYS_PKGS="python3 python3-pip python3-venv python3-dev gcc g++ make libxml2-dev libxslt1-dev libffi-dev libssl-dev"
    echo "  安装: $SYS_PKGS"
    run_root $PKG_MANAGER update -y || true
    run_root $PKG_MANAGER install -y $SYS_PKGS
    if [ $? -ne 0 ]; then
        echo "[警告] 部分系统包安装失败，继续尝试..."
    fi
elif [ "$PKG_MANAGER" = "yum" ] || [ "$PKG_MANAGER" = "dnf" ]; then
    SYS_PKGS="python3 python3-pip python3-devel gcc gcc-c++ make libxml2-devel libxslt-devel libffi-devel openssl-devel"
    echo "  安装: $SYS_PKGS"
    run_root $PKG_MANAGER install -y $SYS_PKGS
    if [ $? -ne 0 ]; then
        echo "[警告] 部分系统包安装失败，继续尝试..."
    fi
elif [ "$PKG_MANAGER" = "pacman" ]; then
    SYS_PKGS="python python-pip python-venv base-devel libxml2 libxslt libffi openssl"
    echo "  安装: $SYS_PKGS"
    run_root $PKG_MANAGER -Sy --noconfirm $SYS_PKGS
    if [ $? -ne 0 ]; then
        echo "[警告] 部分系统包安装失败，继续尝试..."
    fi
fi

echo "[完成] 系统级依赖安装完成"
echo ""

# ---------- [2/7] 检查 Python ----------
printf "[2/7] 检查 Python 环境... "
if command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
elif command -v python >/dev/null 2>&1; then
    PYTHON=python
else
    echo "未找到！"
    echo "请手动安装 Python 3"
    echo ""
    echo "按回车键退出..."
    read dummy
    exit 1
fi
echo "OK ($($PYTHON --version 2>&1))"

# ---------- [3/7] 检查 pip ----------
printf "[3/7] 检查 pip... "
if $PYTHON -m pip --version >/dev/null 2>&1; then
    echo "OK"
else
    echo "未找到！"
    echo "  尝试安装 pip..."
    run_root $PKG_MANAGER install -y python3-pip 2>/dev/null || true
    if $PYTHON -m pip --version >/dev/null 2>&1; then
        echo "OK (已自动安装)"
    else
        echo "失败！请手动安装 pip"
        echo ""
        echo "按回车键退出..."
        read dummy
        exit 1
    fi
fi

# ---------- [4/7] 检查 venv 模块 ----------
printf "[4/7] 检查 venv 模块... "
if $PYTHON -c "import venv" >/dev/null 2>&1; then
    echo "OK"
else
    echo "未找到！"
    echo "  尝试安装 python3-venv..."
    run_root $PKG_MANAGER install -y python3-venv 2>/dev/null || true
    if $PYTHON -c "import venv" >/dev/null 2>&1; then
        echo "OK (已自动安装)"
    else
        echo "失败！请手动安装 python3-venv"
        echo ""
        echo "按回车键退出..."
        read dummy
        exit 1
    fi
fi

# ---------- [5/7] 创建虚拟环境 + 安装 Python 依赖 ----------
echo "[5/7] 创建虚拟环境并安装 Python 依赖..."
cd backend || exit 1

if [ -d "venv" ]; then
    echo "  虚拟环境已存在，跳过创建"
else
    $PYTHON -m venv venv
    if [ $? -ne 0 ]; then
        echo "[错误] 虚拟环境创建失败！"
        echo ""
        echo "按回车键退出..."
        read dummy
        exit 1
    fi
fi

# 激活虚拟环境
. ./venv/bin/activate

# 升级 pip + 安装构建工具
# 注意：先安装兼容版 setuptools（带 pkg_resources），避免 bcrypt 编译报错
echo "  升级 pip 和构建工具..."

pip install --upgrade pip -i https://pypi.loongnix.cn/simple/ --trusted-host pypi.loongnix.cn 2>/dev/null || \
pip install --upgrade pip 2>/dev/null

pip install "setuptools==69.5.1" wheel -i https://pypi.loongnix.cn/simple/ --trusted-host pypi.loongnix.cn 2>/dev/null || \
pip install "setuptools==69.5.1" wheel 2>/dev/null

# 安装项目依赖
echo "  安装项目依赖（可能需要 5-10 分钟，lxml 需要从源码编译）..."
PIP_OK=0
pip install -r requirements.txt -i https://pypi.loongnix.cn/simple/ --trusted-host pypi.loongnix.cn && PIP_OK=1
if [ $PIP_OK -eq 0 ]; then
    echo "  龙芯源安装失败，尝试默认 PyPI 源..."
    pip install -r requirements.txt && PIP_OK=1
fi

if [ $PIP_OK -eq 0 ]; then
    echo ""
    echo "[错误] Python 依赖安装失败！"
    echo ""
    echo "排查步骤："
    echo "  1. 确认系统依赖已安装："
    echo "     sudo apt-get install python3-dev gcc g++ make libxml2-dev libxslt1-dev libffi-dev libssl-dev"
    echo "  2. 手动安装测试（常见失败点）："
    echo "     cd backend && source venv/bin/activate"
    echo "     pip install lxml"
    echo "     pip install bcrypt==3.2.2"
    echo "  3. 如果 lxml 始终编译失败，检查 gcc 版本：gcc --version"
    echo ""
    echo "按回车键退出..."
    read dummy
    exit 1
fi
echo "[完成] Python 依赖安装完成"

# ---------- [6/7] 配置 SQLite 数据库 ----------
printf "[6/7] 配置 SQLite 数据库... "
mkdir -p data

cat > .env << 'ENVEOF'
APP_NAME=智能电梯扶梯维保系统
APP_ENV=production
SECRET_KEY=loongson-deploy-key-2026
ACCESS_TOKEN_EXPIRE_MINUTES=1440
DATABASE_URL=sqlite:///./data/maintenance.db
UPLOAD_DIR=./uploads

LLM_API_KEY=sk-52b2104ee9e44424ab8217d5fa52e83c
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-flash

VISION_API_KEY=sk-52b2104ee9e44424ab8217d5fa52e83c
VISION_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
VISION_MODEL=qwen3-vl-flash
ENVEOF

echo "OK (SQLite: data/maintenance.db)"

# ---------- [7/7] 初始化数据库并导入数据 ----------
echo "[7/7] 初始化数据库并导入数据..."

python -m app.init_db
if [ $? -ne 0 ]; then
    echo "[错误] 数据库初始化失败！"
    echo ""
    echo "按回车键退出..."
    read dummy
    exit 1
fi

# 导入备份数据
BACKUP_FILE="$SCRIPT_DIR/backup.json"
if [ -f "$BACKUP_FILE" ]; then
    echo "  正在导入备份数据..."

    nohup python -m uvicorn main:app --host 127.0.0.1 --port 18000 > /tmp/import_server.log 2>&1 &
    TEMP_PID=$!

    # 等待服务启动
    i=0
    while [ $i -lt 15 ]; do
        if curl -s http://127.0.0.1:18000/api/health >/dev/null 2>&1; then
            break
        fi
        sleep 1
        i=$((i + 1))
    done

    # 登录获取 token
    TOKEN=$(curl -s -X POST http://127.0.0.1:18000/api/auth/login \
        -H "Content-Type: application/x-www-form-urlencoded" \
        -d "username=admin&password=admin123456" 2>/dev/null | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null)

    if [ -n "$TOKEN" ]; then
        RESULT=$(curl -s -X POST http://127.0.0.1:18000/api/backup/import \
            -H "Authorization: Bearer $TOKEN" \
            -F "file=@$BACKUP_FILE" 2>/dev/null)
        echo "  $RESULT"
    else
        echo "  [警告] 无法自动导入数据，请启动后通过管理界面手动导入 backup.json"
    fi

    kill "$TEMP_PID" 2>/dev/null
    wait "$TEMP_PID" 2>/dev/null
else
    echo "  [提示] 未找到 backup.json，跳过数据导入"
fi

cd "$SCRIPT_DIR" || exit 1
echo ""
echo "========================================"
echo "  安装完成！"
echo "========================================"
echo ""
echo "  以后使用: bash start.sh"
echo "  访问地址: http://localhost:8000"
echo "  默认账号: admin / admin123456"
echo ""
echo "按回车键退出..."
read dummy
