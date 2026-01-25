import math
import time

import rclpy
from arm_msgs.msg import RobotStatus
from arm_msgs.srv import MoveJoint, SetEnable
from rclpy.node import Node


class VirtualArm(Node):
    def __init__(self):
        super().__init__('virtual_arm_server')

        self.declare_parameter('topic_prefix', '/roco_arm')
        self.declare_parameter('robot_status_topic', 'robot_status')
        self.declare_parameter('status_rate_hz', 20.0)
        self.declare_parameter('update_rate_hz', 50.0)
        self.declare_parameter('max_speed_deg_s', 120.0)
        self.declare_parameter('default_speed_deg_s', 30.0)
        self.declare_parameter('initial_enabled', True)

        topic_prefix = self.get_parameter('topic_prefix').get_parameter_value().string_value
        robot_status_topic = self.get_parameter('robot_status_topic').get_parameter_value().string_value
        status_rate_hz = float(self.get_parameter('status_rate_hz').get_parameter_value().double_value)
        update_rate_hz = float(self.get_parameter('update_rate_hz').get_parameter_value().double_value)

        self._max_speed_deg_s = float(self.get_parameter('max_speed_deg_s').get_parameter_value().double_value)
        self._default_speed_deg_s = float(self.get_parameter('default_speed_deg_s').get_parameter_value().double_value)
        self._enabled = bool(self.get_parameter('initial_enabled').get_parameter_value().bool_value)
        self._connected = True
        self._error_code = 0

        self._current = [0.0] * 6
        self._target = [0.0] * 6
        self._speed_deg_s = self._default_speed_deg_s
        self._moving = False
        self._last_update_t = time.monotonic()

        self._srv_enable = self.create_service(
            SetEnable,
            self._join_name(topic_prefix, 'set_enable'),
            self._on_set_enable,
        )
        self._srv_move = self.create_service(
            MoveJoint,
            self._join_name(topic_prefix, 'move_joint'),
            self._on_move_joint,
        )
        self._pub_status = self.create_publisher(
            RobotStatus,
            self._join_name(topic_prefix, robot_status_topic),
            10,
        )

        self._timer_update = self.create_timer(1.0 / max(update_rate_hz, 1.0), self._tick_update)
        self._timer_status = self.create_timer(1.0 / max(status_rate_hz, 1.0), self._tick_publish)

    @staticmethod
    def _join_name(prefix: str, name: str) -> str:
        if not name:
            return name
        if name.startswith('/'):
            return name
        if not prefix:
            return name
        p = prefix if prefix.startswith('/') else f'/{prefix}'
        p = p.rstrip('/')
        n = name.lstrip('/')
        return f'{p}/{n}'

    def _on_set_enable(self, request: SetEnable.Request, response: SetEnable.Response):
        self._enabled = bool(request.enable)
        if not self._enabled:
            self._moving = False
        response.success = True
        response.message = 'enabled' if self._enabled else 'disabled'
        return response

    def _on_move_joint(self, request: MoveJoint.Request, response: MoveJoint.Response):
        if len(request.joints) != 6:
            response.success = False
            response.message = f'invalid joints length: {len(request.joints)}'
            return response

        if not self._enabled:
            response.success = False
            response.message = 'arm is not enabled'
            return response

        self._target = [float(x) for x in request.joints]
        self._speed_deg_s = self._interpret_speed(float(request.speed))
        self._moving = True
        response.success = True
        response.message = 'accepted'
        return response

    def _interpret_speed(self, speed: float) -> float:
        if not math.isfinite(speed):
            return self._default_speed_deg_s
        if speed <= 0.0:
            return self._default_speed_deg_s
        if speed <= 1.0:
            return max(speed * self._max_speed_deg_s, 1.0)
        if speed <= 100.0:
            return max((speed / 100.0) * self._max_speed_deg_s, 1.0)
        return min(speed, self._max_speed_deg_s)

    def _tick_update(self):
        now = time.monotonic()
        dt = max(now - self._last_update_t, 0.0)
        self._last_update_t = now

        if not self._enabled:
            self._moving = False
            return
        if not self._moving:
            return

        max_step = self._speed_deg_s * dt
        done = True
        for i in range(6):
            c = self._current[i]
            t = self._target[i]
            diff = t - c
            if abs(diff) <= 1e-4:
                self._current[i] = t
                continue
            done = False
            step = max(-max_step, min(max_step, diff))
            self._current[i] = c + step
        if done:
            self._moving = False

    def _tick_publish(self):
        msg = RobotStatus()
        msg.joint_angles = [float(x) for x in self._current]
        msg.tcp_pose = [0.0] * 6
        msg.error_code = int(self._error_code)
        msg.is_moving = bool(self._moving)
        msg.is_connected = bool(self._connected)
        msg.is_enabled = bool(self._enabled)
        self._pub_status.publish(msg)


def main():
    rclpy.init()
    node = VirtualArm()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
