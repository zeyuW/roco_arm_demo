#!/bin/bash

# --- 0. 颜色定义 ---
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# --- 1. 定位工作空间 ---
WS_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$WS_DIR"

echo -e "${BLUE}===========================================${NC}"
echo -e "${BLUE}   ROCO ARM 强力构建工具 (Smart Build)   ${NC}"
echo -e "${BLUE}===========================================${NC}"

# 安全检查：必须在包含 src 的目录下运行
if [ ! -d "$WS_DIR/src" ]; then
    echo -e "${RED}[危险] 未检测到 src 目录！${NC}"
    echo -e "${RED}       为防止误删文件，脚本已停止。请确保脚本在工作空间根目录。${NC}"
    exit 1
fi

# --- 2. 智能清理逻辑 ---
NEED_CLEAN=false

# 检查参数
for arg in "$@"; do
    if [[ "$arg" == "clean" || "$arg" == "-clean" || "$arg" == "--clean" ]]; then
        NEED_CLEAN=true
    fi
done

if [ "$NEED_CLEAN" = true ]; then
    echo -e "${YELLOW}[清理] 正在执行深度清理 (Deep Clean)...${NC}"
    
    # 能够修复大部分 "Message not found" 或 "Header not found" 的玄学问题
    echo -e "       - 删除 build/"
    rm -rf build/
    echo -e "       - 删除 install/"
    rm -rf install/
    echo -e "       - 删除 log/"
    rm -rf log/
    
    echo -e "${GREEN}[清理] 缓存清理完毕，准备重新构建。${NC}"
    echo "-------------------------------------------"
else
    echo -e "${GREEN}[提示] 增量编译模式。${NC}"
    echo -e "       若修改了 .srv 文件或 C++ 逻辑不生效，请运行: ${YELLOW}./build.sh clean${NC}"
    echo "-------------------------------------------"
fi

# --- 3. 编译阶段 ---
# 检查 ROS 环境
if [ ! -f "/opt/ros/humble/setup.bash" ]; then
    echo -e "${RED}[错误] 未找到 ROS2 Humble 环境。${NC}"
    exit 1
fi
source /opt/ros/humble/setup.bash

echo -e "${BLUE}[编译] 开始编译 (colcon build)...${NC}"

# 核心编译命令
# --symlink-install: 保持开启，对 Python 仍然有用
# --cmake-args -DCMAKE_EXPORT_COMPILE_COMMANDS=ON: 生成 compile_commands.json，修复 VSCode C++ 报红
colcon build \
    --symlink-install \
    --cmake-args -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
    "$@"

# --- 4. 结果处理 ---
if [ $? -eq 0 ]; then
    echo -e "${GREEN}===========================================${NC}"
    echo -e "${GREEN}   ✅ 编译成功 (Build Success)${NC}"
    echo -e "${GREEN}===========================================${NC}"
    
    # 自动 Source 逻辑 (仅当使用 . build.sh 运行时生效)
    if [[ "${BASH_SOURCE[0]}" != "${0}" ]]; then
        if [ -f "./install/setup.bash" ]; then
            source ./install/setup.bash
            echo -e "${GREEN}[环境] 工作空间已在当前终端激活！${NC}"
        fi
    else
        echo -e "${YELLOW}[注意] 你是在子 Shell 中运行脚本，环境变量无法带回当前终端。${NC}"
        echo -e "       请务必手动执行: ${BLUE}source install/setup.bash${NC}"
    fi
else
    echo -e "${RED}===========================================${NC}"
    echo -e "${RED}   ❌ 编译失败 (Build Failed)${NC}"
    echo -e "${RED}===========================================${NC}"
    exit 1
fi