#!/bin/bash

# --- 1. 设置路径 ---
WS_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$WS_DIR"

# --- 2. 激活环境 ---
if [ -f "install/setup.bash" ]; then
    source install/setup.bash
    echo "[环境] 已加载 ROS2 工作空间配置"
else
    echo "[错误] 未找到 install/setup.bash，请先运行 ./build.sh"
    exit 1
fi

# --- 3. 设置动态库路径 (关键步骤) ---
# 解释：CMakeLists.txt 中如果不做特殊处理，
# colcon build 会把第三方库安装到 install/roco_arm_driver/lib/roco_arm_driver/lib 下
# 或者直接在 src 下找 (开发模式)

# 优先查找 install 目录 (部署标准)
LIB_PATH_INSTALL="$WS_DIR/install/roco_arm_driver/lib/roco_arm_driver/lib"
# 备用查找 src 目录 (开发调试)
LIB_PATH_SRC="$WS_DIR/src/roco_arm_driver/lib"

# 将两个路径都加入环境变量，确保万无一失
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:$LIB_PATH_INSTALL:$LIB_PATH_SRC

echo "[DEBUG] LD_LIBRARY_PATH 已更新，包含 HansRobot SDK 路径"

# --- 4. 启动节点 ---
echo "========================================="
echo "   正在启动 C++ 机械臂驱动节点 (Plan B)   "
echo "========================================="

# ros2 run <包名> <节点可执行文件名>
ros2 run roco_arm_driver arm_driver_node