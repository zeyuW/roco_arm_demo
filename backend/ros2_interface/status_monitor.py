import rclpy
from rclpy.node import Node
from arm_msgs.msg import RobotStatus
import json

class StatusMonitor(Node):
    def __init__(self, publish_callback):
        super().__init__('status_monitor')
        self.publish_callback = publish_callback

        self.declare_parameter('topic_prefix', '')
        self.declare_parameter('robot_status_topic', 'robot_status')
        self.declare_parameter('mqtt_status_topic', 'roco_arm/status')

        topic_prefix = self.get_parameter('topic_prefix').get_parameter_value().string_value
        robot_status_topic = self.get_parameter('robot_status_topic').get_parameter_value().string_value
        self.mqtt_status_topic = self.get_parameter('mqtt_status_topic').get_parameter_value().string_value

        sub_topic = self._join_name(topic_prefix, robot_status_topic)
        
        self.sub = self.create_subscription(
            RobotStatus,
            sub_topic,
            self.status_callback,
            10
        )
        self.get_logger().info("Status Monitor Started")

    @staticmethod
    def _join_name(prefix: str, name: str) -> str:
        if not prefix:
            return name.lstrip('/')
        p = prefix if prefix.startswith('/') else f'/{prefix}'
        p = p.rstrip('/')
        n = name.lstrip('/')
        return f'{p}/{n}'

    def status_callback(self, msg):
        # Convert msg to dict
        data = {
            "joint_angles": list(msg.joint_angles),
            "tcp_pose": list(msg.tcp_pose),
            "is_moving": msg.is_moving,
            "is_connected": msg.is_connected,
            "is_enabled": msg.is_enabled,
            "error_code": msg.error_code
        }
        
        # Publish via callback
        if self.publish_callback:
            self.publish_callback(self.mqtt_status_topic, data)
