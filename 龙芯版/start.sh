#!/bin/sh
# ============================================================
# 智能电梯扶梯维保系统 - 龙芯一键启动脚本
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

echo "========================================"
echo "  智能电梯扶梯维保系统"
echo "========================================"
echo ""

# 检查是否已安装
if [ ! -d "backend/venv" ]; then
    echo "[错误] 系统尚未安装！"
    echo "请先运行: bash install.sh"
    echo ""
    echo "按回车键退出..."
    read dummy
    exit 1
fi

# 自动生成 .env（隐藏文件传输时经常丢失，这里兜底）
if [ ! -f "backend/.env" ] && [ -f "backend/.env.example" ]; then
    cp backend/.env.example backend/.env
    echo "[配置] 已从 .env.example 生成 .env"
fi

# 检查数据库文件
if [ ! -f "backend/data/maintenance.db" ]; then
    echo "[提示] 数据库文件不存在，正在初始化..."
    cd backend || exit 1
    . ./venv/bin/activate
    python -m app.init_db
    cd "$SCRIPT_DIR" || exit 1
    echo "[完成] 数据库初始化完毕"
    echo ""
fi

# 检查端口 8000
if command -v lsof >/dev/null 2>&1 && lsof -i:8000 >/dev/null 2>&1; then
    echo "[提示] 端口 8000 已被占用，系统可能已在运行。"
    echo "正在打开浏览器..."
    xdg-open http://localhost:8000 >/dev/null 2>&1 &
    exit 0
fi

# 启动后端
echo "[启动] 正在启动后端服务..."
cd backend || exit 1
. ./venv/bin/activate

# 前台启动，关闭终端时自动退出
# trap 捕获 EXIT 信号，确保子进程被杀掉
cleanup() {
    if [ -n "$SERVER_PID" ]; then
        kill "$SERVER_PID" 2>/dev/null
        wait "$SERVER_PID" 2>/dev/null
    fi
    echo ""
    echo "[关闭] 服务已停止"
}
trap cleanup EXIT INT TERM

python -m uvicorn main:app --host 0.0.0.0 --port 8000 > ../uvicorn.log 2>&1 &
SERVER_PID=$!

cd "$SCRIPT_DIR" || exit 1

# 等待服务启动
printf "[等待] 服务启动中"
i=0
while [ $i -lt 15 ]; do
    if curl -s http://localhost:8000/api/health >/dev/null 2>&1; then
        echo ""
        echo ""
        echo "========================================"
        echo "  系统启动成功！"
        echo "========================================"
        echo ""
        echo "  访问地址: http://localhost:8000"
        echo "  默认账号: admin / admin123456"
        echo "  服务日志: uvicorn.log"
        echo ""
        echo "  关闭终端或按 Ctrl+C 即可停止服务"
        echo ""

        xdg-open http://localhost:8000 >/dev/null 2>&1 &

        echo "保持终端打开以维持服务运行..."
        echo "关闭终端或按 Ctrl+C 将自动停止服务。"
        echo ""
        # 等待用户退出（Ctrl+C 或关闭终端）
        wait "$SERVER_PID" 2>/dev/null
        exit 0
    fi
    printf "."
    sleep 1
    i=$((i + 1))
done

echo ""
echo "[错误] 服务启动超时，请查看 uvicorn.log 排查"
echo ""
echo "按回车键退出..."
read dummy
exit 1
