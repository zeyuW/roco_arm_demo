#!/bin/bash

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ROS_WS_DIR="$PROJECT_ROOT/ros2_ws"

echo "==========================================="
echo "   ROCO ARM System Launcher (All-in-One)"
echo "==========================================="

# --- Activate Environment ---
if [ -f "/opt/ros/humble/setup.bash" ]; then
    source /opt/ros/humble/setup.bash
    echo "[OK] System ROS2 Humble activated"
else
    echo "[ERROR] ROS2 environment not found. Please check if ROS2 Humble is installed."
    exit 1
fi

if [ -f "$ROS_WS_DIR/install/setup.bash" ]; then
    source "$ROS_WS_DIR/install/setup.bash"
    echo "[OK] Workspace environment activated"
else
    echo "[ERROR] Workspace install directory not found."
    echo "Please run build first: colcon build"
    exit 1
fi

# Function to cleanup background processes on exit
cleanup() {
    echo "Stopping all processes..."
    if [ ! -z "$ROS_PID" ]; then
        kill $ROS_PID 2>/dev/null
    fi
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null
    fi
    exit
}

# Trap SIGINT (Ctrl+C)
trap cleanup SIGINT

# --- 0. Check MQTT Service ---
if ! pgrep -x "mosquitto" > /dev/null; then
    echo "[WARNING] MQTT Broker (mosquitto) is not running."
    echo "Attempting to start mosquitto..."
    if command -v service >/dev/null 2>&1; then
        sudo service mosquitto start
    elif command -v systemctl >/dev/null 2>&1; then
        sudo systemctl start mosquitto
    else
        echo "[ERROR] Could not start mosquitto. Please start it manually."
    fi
    # Give it a moment to start
    sleep 2
else
    echo "[OK] MQTT Broker is running."
fi

# --- 1. Start ROS2 Driver ---
echo "[1/2] Starting ROS2 Driver..."
"$SCRIPT_DIR/start_ros2.sh" &
ROS_PID=$!
echo "ROS2 Driver PID: $ROS_PID"

# Wait a few seconds for ROS2 node to initialize
sleep 3

# --- 2. Start Backend ---
echo "[2/2] Starting Backend..."
"$SCRIPT_DIR/start_backend.sh" &
BACKEND_PID=$!
echo "Backend PID: $BACKEND_PID"

echo "-------------------------------------------"
echo "System is running. Press Ctrl+C to stop."
echo "-------------------------------------------"

# Wait for processes to finish
wait
