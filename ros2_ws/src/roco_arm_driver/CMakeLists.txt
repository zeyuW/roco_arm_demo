cmake_minimum_required(VERSION 3.8)
project(roco_arm_driver)

# 1. 基础配置
if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
endif()

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# 2. 查找依赖
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_lifecycle REQUIRED)
find_package(arm_msgs REQUIRED) # 你的自定义消息包
find_package(sensor_msgs REQUIRED)

# 3. 包含头文件路径
include_directories(
  include
  third_party/include # 厂家头文件路径
)

# 4. 定义可执行文件
# 新增节点/模块（新增一个可执行程序）时通常需要改动：
# - add_executable(新节点名 src/xxx_node.cpp ...)
# - ament_target_dependencies(新节点名 ... 依赖包 ...)
# - install(TARGETS 新节点名 DESTINATION lib/${PROJECT_NAME})
#
# 通常不需要改动：
# - third_party 的链接与 RPATH 逻辑（除非厂家 SDK 变化或新增额外 .so）
add_executable(arm_driver_node
  src/arm_driver_node.cpp
  src/driver_config.cpp
)

target_include_directories(arm_driver_node PRIVATE
  include
  third_party/include
)

# =========================================================
# 5. 链接库 (参考成功案例的核心修改)
# =========================================================

# A. 链接 ROS2 依赖 (自动处理头文件和库路径)
ament_target_dependencies(arm_driver_node
  rclcpp
  rclcpp_lifecycle
  arm_msgs
  sensor_msgs
)

# B. 强制链接第三方库 (直接使用文件路径，简单粗暴且有效)
target_link_libraries(arm_driver_node
  ${CMAKE_CURRENT_SOURCE_DIR}/third_party/lib/libHR_Pro.so
)

# C. 设置 RPATH (关键！解决运行时 "cannot open shared object file" 问题)
# 告诉程序：运行时去 "安装目录/lib/roco_arm_driver/third_party" 下找库
set_target_properties(arm_driver_node PROPERTIES
  INSTALL_RPATH "${CMAKE_INSTALL_PREFIX}/lib/${PROJECT_NAME}/third_party"
  BUILD_WITH_INSTALL_RPATH TRUE
)

# =========================================================
# 6. 安装规则 (Install)
# =========================================================

# 安装节点
install(TARGETS arm_driver_node
  DESTINATION lib/${PROJECT_NAME}
)

# 安装第三方库到 RPATH 指定的目录
install(DIRECTORY
  third_party/lib/
  DESTINATION lib/${PROJECT_NAME}/third_party
)

# 安装头文件 (如果有导出需求)
install(DIRECTORY include/
  DESTINATION include/${PROJECT_NAME}
)

# 安装配置和Launch文件
install(DIRECTORY launch config
  DESTINATION share/${PROJECT_NAME}
  OPTIONAL
)

ament_package()
