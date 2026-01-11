#!/bin/bash

# --- 1. 设置路径 ---
WS_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$WS_DIR"

echo "==========================================="
echo "   ROCO ARM 工作空间编译工具"
echo "==========================================="

# --- 2. 激活系统环境 ---
if [ -f "/opt/ros/humble/setup.bash" ]; then
    source /opt/ros/humble/setup.bash
    echo "[1/3] 已加载 ROS2 Humble 系统环境"
else
    echo "[错误] 未找到 ROS2 Humble，请确认是否安装。"
    exit 1
fi

# --- 3. 清理选项 (可选) ---
# 优化：精准匹配 clean、-clean、--clean 三个选项（避免匹配无关字符串如 cleana）
if [[ "$1" == "clean" || "$1" == "-clean" || "$1" == "--clean" ]]; then
    echo "[清理] 正在强制删除旧的编译文件夹..."
    rm -rf build/ install/ log/
    echo "[清理] 完成。"
fi

# --- 4. 开始编译 ---
echo "[2/3] 正在启动 colcon build..."
# --symlink-install: 修改 Python 代码后无需重新编译
# --continue-on-error: 遇到错误也尝试编译后续包
colcon build --symlink-install --continue-on-error

if [ $? -eq 0 ]; then
    echo "-------------------------------------------"
    echo "[3/3] 编译成功！"
    echo "-------------------------------------------"
    # 核心修改：自动激活工作空间环境，无需用户手动操作
    if [ -f "./install/setup.bash" ]; then
        echo "正在自动激活工作空间环境..."
        source ./install/setup.bash
        echo "环境激活成功！当前终端已加载 ROCO ARM 工作空间配置。"
    else
        echo "[警告] 未找到工作空间激活文件 install/setup.bash，无法自动激活。"
        echo "提示：请手动执行以下命令激活环境："
        echo "source install/setup.bash"
    fi
    echo "-------------------------------------------"
else
    echo "[错误] 编译失败，请检查上方报错信息。"
    exit 1
fi