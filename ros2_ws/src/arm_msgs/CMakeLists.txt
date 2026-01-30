cmake_minimum_required(VERSION 3.8)
project(arm_msgs)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_COMPILER_IS_CLANG)
  add_compile_options("-Wall" "-Wextra" "-Wpedantic")
endif()

# 查找依赖
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)

# 生成接口
# 新增“移动到指定位置”等新能力（新增 msg/srv/action）时通常需要改动：
# - 在 msg/ 或 srv/ 目录新增对应 .msg/.srv 文件
# - 在下方 rosidl_generate_interfaces 列表中追加文件路径
#
# 通常不需要改动：
# - ament_export_dependencies(rosidl_default_runtime) 与 ament_package()
rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/RobotStatus.msg"
  "srv/SetEnable.srv"
  "srv/MoveJoint.srv"
  DEPENDENCIES std_msgs
)

# 导出依赖
ament_export_dependencies(rosidl_default_runtime)

ament_package()
