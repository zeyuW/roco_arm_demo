#!/bin/bash

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ROS_WS_DIR="$PROJECT_ROOT/ros2_ws"

echo "========================================="
echo "   ROCO ARM Driver Launcher (Production)"
echo "========================================="

# --- 1. Activate Environment ---
if [ -f "/opt/ros/humble/setup.bash" ]; then
    source /opt/ros/humble/setup.bash
    echo "[OK] System ROS2 Humble activated"
else
    echo "[ERROR] ROS2 environment not found. Please check if ROS2 Humble is installed."
    exit 1
fi

if [ -f "$ROS_WS_DIR/install/setup.bash" ]; then
    source "$ROS_WS_DIR/install/setup.bash"
    echo "[Environment] Loaded ROS2 workspace configuration"
else
    echo "[Error] install/setup.bash not found. Please build the workspace first."
    exit 1
fi

# --- 2. Set Dynamic Library Path ---
# Priority: install directory (deployment), then src directory (development)
LIB_PATH_INSTALL="$ROS_WS_DIR/install/roco_arm_driver/lib/roco_arm_driver/lib"
LIB_PATH_SRC="$ROS_WS_DIR/src/roco_arm_driver/lib"

# Add both to LD_LIBRARY_PATH
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:$LIB_PATH_INSTALL:$LIB_PATH_SRC

echo "[DEBUG] LD_LIBRARY_PATH updated with SDK paths"

# --- 3. Start Launch ---
# 使用 launch 文件启动真实环境配置
echo "Starting roco_arm_driver (Physical Mode)..."
exec ros2 launch roco_arm_driver physical_arm.launch.py
