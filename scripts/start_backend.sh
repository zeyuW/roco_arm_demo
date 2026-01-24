#!/bin/bash

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKEND_DIR="$PROJECT_ROOT/backend"
ROS_WS_DIR="$PROJECT_ROOT/ros2_ws"

echo "------------------------------------------"
echo "  ROCO ARM Backend Launcher"
echo "------------------------------------------"

# --- 1. Check and Source ROS2 Environment ---
if [ -f "/opt/ros/humble/setup.bash" ]; then
    source /opt/ros/humble/setup.bash
    echo "[OK] System ROS2 Humble activated"
else
    echo "[ERROR] ROS2 environment not found. Please check if ROS2 Humble is installed."
    exit 1
fi

# --- 2. Check and Source Workspace Environment (for custom messages) ---
if [ -f "$ROS_WS_DIR/install/setup.bash" ]; then
    source "$ROS_WS_DIR/install/setup.bash"
    echo "[OK] Workspace environment activated"
else
    echo "[ERROR] Workspace install directory not found."
    echo "Please run build first: colcon build"
    exit 1
fi

# --- 3. Start Backend ---
echo "[START] Entering directory and running main.py..."
cd "$BACKEND_DIR"

# Ensure python can find modules in current directory
export PYTHONPATH=$PYTHONPATH:$BACKEND_DIR

# Run python script
# Force using system python3 for ROS2 compatibility
CORE_PARAMS_FILE="$BACKEND_DIR/config/core_params.yaml"
BACKEND_PARAMS_FILE="$BACKEND_DIR/config/backend_params.yaml"
exec /usr/bin/python3 main.py --ros-args --params-file "$CORE_PARAMS_FILE" --params-file "$BACKEND_PARAMS_FILE"
