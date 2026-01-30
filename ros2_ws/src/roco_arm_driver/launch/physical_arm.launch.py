import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    pkg_share = get_package_share_directory('roco_arm_driver')
    
    # 直接指定生产环境配置文件
    config_file = os.path.join(pkg_share, 'config', 'arm_driver_prod.yaml')

    # 新增功能模块（新增节点、或同一 launch 拉起多个节点）时通常需要改动：
    # - 在 LaunchDescription 里追加新的 Node(...)
    # - 给新 Node 传入对应的参数文件（parameters=[config_file] 或独立 YAML）
    #
    # 通常不需要改动：
    # - get_package_share_directory 的取包方式

    # 创建节点
    driver_node = Node(
        package='roco_arm_driver',
        executable='arm_driver_node',
        name='arm_driver_node',
        parameters=[config_file],
        output='screen'
    )
    return LaunchDescription([
        driver_node
    ])
