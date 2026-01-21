# #!/bin/bash

# # 获取项目根目录的绝对路径
# PROJECT_ROOT="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
# ROS_WS="$PROJECT_ROOT/ros2_ws"
# BACKEND_DIR="$PROJECT_ROOT/backend"

# echo "==========================================="
# echo "   ROCO ARM 机器人全栈系统一键启动器"
# echo "==========================================="

# # 1. 检查并 source ROS2 系统环境
# if [ -f "/opt/ros/humble/setup.bash" ]; then
#     source /opt/ros/humble/setup.bash
# else
#     echo "错误: 未找到 ROS2 Humble 环境，请检查是否安装。"
#     exit 1
# fi

# # 2. 检查并 source 自定义消息环境
# if [ -f "$ROS_WS/install/setup.bash" ]; then
#     source "$ROS_WS/install/setup.bash"
# else
#     echo "错误: 未找到工作空间 install 目录。请先执行 colcon build。"
#     exit 1
# fi

# echo "[1/3] 环境激活成功。"

# # 3. 检查 MQTT 服务是否启动
# if ! pgrep -x "mosquitto" > /dev/null; then
#     echo "[警告] MQTT Broker (mosquitto) 似乎未运行，尝试启动..."
#     sudo service mosquitto start
# fi
# echo "[2/3] MQTT 服务检查完毕。"

# echo "[3/3] 正在启动核心组件..."

# # 4. 使用 gnome-terminal 开启两个独立窗口运行程序（方便看日志）
# # 窗口 1: 运行 ROS2 控制节点
# gnome-terminal --tab --title="ROS2_Control_Node" -- bash -c "
# source /opt/ros/humble/setup.bash;
# source $ROS_WS/install/setup.bash;
# echo '--- 正在启动 ROS2 节点 ---';
# ros2 run arm_control arm_control_node;
# exec bash"

# # 窗口 2: 运行 后端程序
# gnome-terminal --tab --title="Backend_Service" -- bash -c "
# source /opt/ros/humble/setup.bash;
# source $ROS_WS/install/setup.bash;
# echo '--- 正在启动后端程序 ---';
# cd $BACKEND_DIR;
# python3 main.py;
# exec bash"

# echo "-------------------------------------------"
# echo "系统已启动！请在弹出的新窗口中查看日志。"
# echo "-------------------------------------------"