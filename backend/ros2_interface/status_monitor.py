import rclpy
from rclpy.node import Node
from arm_msgs.msg import RobotStatus
import time
import math
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy

class StatusMonitor(Node):
    def __init__(self, publish_callback):
        super().__init__('status_monitor')
        self.publish_callback = publish_callback
        self._seq = 0
        self._latest_msg = None

        self.declare_parameter('topic_prefix', '/roco_arm')
        self.declare_parameter('robot_status_topic', 'robot_status')
        self.declare_parameter('mqtt_status_topic', 'roco_arm/status')
        self.declare_parameter('mqtt_status_qos', 0)
        self.declare_parameter('mqtt_status_retain', True)
        self.declare_parameter('mqtt_status_period_ms', 100)
        self.declare_parameter('mqtt_status_precision', 2)
        self.declare_parameter('joint_angles_unit', 'deg')

        topic_prefix = self.get_parameter('topic_prefix').get_parameter_value().string_value
        robot_status_topic = self.get_parameter('robot_status_topic').get_parameter_value().string_value
        self.mqtt_status_topic = self.get_parameter('mqtt_status_topic').get_parameter_value().string_value
        self.mqtt_status_qos = int(self.get_parameter('mqtt_status_qos').get_parameter_value().integer_value)
        self.mqtt_status_retain = bool(self.get_parameter('mqtt_status_retain').get_parameter_value().bool_value)
        self.mqtt_status_period_ms = int(self.get_parameter('mqtt_status_period_ms').get_parameter_value().integer_value)
        self.mqtt_status_precision = int(self.get_parameter('mqtt_status_precision').get_parameter_value().integer_value)
        self.joint_angles_unit = self.get_parameter('joint_angles_unit').get_parameter_value().string_value.strip().lower()

        sub_topic = self._join_name(topic_prefix, robot_status_topic)

        qos = QoSProfile(depth=10)
        qos.reliability = ReliabilityPolicy.BEST_EFFORT
        qos.durability = DurabilityPolicy.VOLATILE
        
        self.sub = self.create_subscription(
            RobotStatus,
            sub_topic,
            self.status_callback,
            qos
        )

        period_s = max(self.mqtt_status_period_ms, 10) / 1000.0
        self._timer = self.create_timer(period_s, self._publish_latest)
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
        self._latest_msg = msg

    def _publish_latest(self):
        msg = self._latest_msg
        if msg is None:
            return

        precision = max(self.mqtt_status_precision, 0)

        if self.joint_angles_unit == 'rad':
            joint_angles_raw = [float(x) * 180.0 / math.pi for x in msg.joint_angles]
        else:
            joint_angles_raw = [float(x) for x in msg.joint_angles]

        joint_angles = [round(x, precision) for x in joint_angles_raw]
        tcp_pose = [round(float(x), precision) for x in msg.tcp_pose]

        self._seq += 1
        data = {
            "type": "robot_status",
            "seq": self._seq,
            "ts": int(time.time() * 1000),
            "joint_angles": joint_angles,
            "tcp_pose": tcp_pose,
            "is_moving": bool(msg.is_moving),
            "is_connected": bool(msg.is_connected),
            "is_enabled": bool(msg.is_enabled),
            "error_code": int(msg.error_code),
        }
        
        if self.publish_callback:
            self.publish_callback(
                self.mqtt_status_topic,
                data,
                qos=self.mqtt_status_qos,
                retain=self.mqtt_status_retain,
            )
