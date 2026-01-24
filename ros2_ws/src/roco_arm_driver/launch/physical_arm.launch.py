import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    pkg_share = get_package_share_directory('roco_arm_driver')
    
    # 直接指定生产环境配置文件
    config_file = os.path.join(pkg_share, 'config', 'arm_driver_prod.yaml')

    return LaunchDescription([
        Node(
            package='roco_arm_driver',
            executable='arm_driver_node',
            name='arm_driver_node',
            parameters=[config_file],
            output='screen'
        )
    ])
