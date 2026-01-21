#!/bin/bash

# --- 1. 路径自动定位 ---
# 获取当前脚本所在的绝对路径
BACKEND_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
# 定位 ROS2 工作空间的安装目录
ROS_INSTALL_DIR="$BACKEND_DIR/../ros2_ws/install"

echo "------------------------------------------"
echo "  ROCO ARM 后端启动程序 (自动激活环境)"
echo "------------------------------------------"

# --- 2. 检查并激活 ROS2 系统环境 ---
if [ -f "/opt/ros/humble/setup.bash" ]; then
    source /opt/ros/humble/setup.bash
    echo "[OK] 系统 ROS2 Humble 已激活"
else
    echo "[ERROR] 未找到 ROS2 环境，请检查是否安装了 ROS2 Humble。"
    exit 1
fi

# --- 3. 检查并激活自定义消息环境 (arm_msgs) ---
if [ -f "$ROS_INSTALL_DIR/setup.bash" ]; then
    source "$ROS_INSTALL_DIR/setup.bash"
    echo "[OK] 自定义消息 arm_msgs 已激活"
else
    echo "[ERROR] 未找到工作空间 install 目录。"
    echo "请先在 ros2_ws 下运行: colcon build --packages-select arm_msgs"
    exit 1
fi

# --- 4. 启动后端 ---
echo "[START] 正在进入目录并运行 main.py..."
cd "$BACKEND_DIR"

# 使用 python3 运行，确保能找到当前目录下的模块
export PYTHONPATH=$PYTHONPATH:$BACKEND_DIR
python3 main.py