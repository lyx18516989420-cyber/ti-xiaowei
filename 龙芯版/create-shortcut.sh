#!/bin/sh
# ============================================================
# 智能电梯扶梯维保系统 - 桌面快捷方式生成器
# 在龙芯上运行此脚本，会在桌面创建双击即用的快捷方式
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DESKTOP_DIR="${HOME}/Desktop"

if [ ! -d "$DESKTOP_DIR" ]; then
    DESKTOP_DIR="${HOME}/桌面"
fi

if [ ! -d "$DESKTOP_DIR" ]; then
    mkdir -p "${HOME}/Desktop"
    DESKTOP_DIR="${HOME}/Desktop"
fi

# 创建"安装"快捷方式
cat > "$DESKTOP_DIR/维保系统-安装.desktop" << DEOF
[Desktop Entry]
Type=Application
Name=维保系统-安装
Name[zh_CN]=维保系统-首次安装
Comment=智能电梯扶梯维保系统首次安装
Exec=bash -c 'cd "$SCRIPT_DIR" && bash install.sh; read'
Icon=utilities-terminal
Terminal=true
Categories=Application;
DEOF

# 创建"启动"快捷方式
cat > "$DESKTOP_DIR/维保系统-启动.desktop" << DEOF
[Desktop Entry]
Type=Application
Name=维保系统-启动
Name[zh_CN]=维保系统-双击启动
Comment=智能电梯扶梯维保系统启动
Exec=bash -c 'cd "$SCRIPT_DIR" && bash start.sh; read'
Icon=utilities-terminal
Terminal=true
Categories=Application;
DEOF

chmod +x "$DESKTOP_DIR/维保系统-安装.desktop" 2>/dev/null
chmod +x "$DESKTOP_DIR/维保系统-启动.desktop" 2>/dev/null

echo "========================================"
echo "  桌面快捷方式已创建！"
echo "========================================"
echo ""
echo "  在桌面上找到以下图标，双击即可运行："
echo "  1. 「维保系统-安装」— 首次安装（只需一次）"
echo "  2. 「维保系统-启动」— 日常启动"
echo ""
echo "  如果桌面图标显示为文本，请右键 -> 属性 -> 允许运行"
echo ""
echo "按回车键退出..."
read dummy
