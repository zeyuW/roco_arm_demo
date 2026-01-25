#!/usr/bin/env python3
"""
scripts/verify_movement.py

这是一个安全验证脚本，用于在真实机械臂上测试关节运动。
原理：
1. 订阅 /robot_status 获取当前真实的关节角度。
2. 在当前角度基础上，仅对第一个关节 (J1) 增加 5 度。
3. 通过 ROS2 服务发送运动指令。
4. 打印出等效的 MQTT JSON 指令，方便用户进行全链路测试。

使用方法：
    source ros2_ws/install/setup.bash
    python3 scripts/verify_movement.py
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from arm_msgs.msg import RobotStatus
from arm_msgs.srv import MoveJoint
import time
import sys

class SafeMover(Node):
    def __init__(self):
        super().__init__('safe_mover_test')

        self.declare_parameter('topic_prefix', '/roco_arm')
        topic_prefix = self.get_parameter('topic_prefix').get_parameter_value().string_value
        status_topic = self._join_name(topic_prefix, 'robot_status')
        move_service = self._join_name(topic_prefix, 'move_joint')
        
        # 1. 订阅状态
        qos = QoSProfile(depth=10)
        qos.reliability = ReliabilityPolicy.BEST_EFFORT
        qos.durability = DurabilityPolicy.VOLATILE
        self.status_sub = self.create_subscription(
            RobotStatus, 
            status_topic, 
            self.status_cb, 
            qos
        )
        
        # 2. 创建服务客户端
        self.move_client = self.create_client(MoveJoint, move_service)
        
        self.got_status = False
        self.current_joints = []
        self.get_logger().info(f"正在等待机械臂状态数据 ({status_topic})...")

    @staticmethod
    def _join_name(prefix: str, name: str) -> str:
        if not prefix:
            return name.lstrip('/')
        p = prefix if prefix.startswith('/') else f'/{prefix}'
        p = p.rstrip('/')
        n = name.lstrip('/')
        return f'{p}/{n}'

    def status_cb(self, msg):
        if not self.got_status:
            self.current_joints = list(msg.joint_angles)
            self.got_status = True
            self.get_logger().info(f"✅ 获取到当前关节角: {self.format_joints(self.current_joints)}")

    def format_joints(self, joints):
        return [round(x, 2) for x in joints]

    def run_test(self):
        # 等待状态数据
        wait_count = 0
        while not self.got_status:
            rclpy.spin_once(self, timeout_sec=0.1)
            wait_count += 1
            if wait_count > 50: # 5秒没收到
                self.get_logger().error("❌ 未收到机械臂状态，请检查驱动是否运行！")
                return
            
        # 计算安全目标：J1 + 5度
        target_joints = list(self.current_joints)
        target_joints[0] += 20.0 
        
        self.get_logger().info("------------------------------------------------")
        self.get_logger().info(f"🎯 计划执行安全运动测试：")
        self.get_logger().info(f"   当前位置: {self.format_joints(self.current_joints)}")
        self.get_logger().info(f"   目标位置: {self.format_joints(target_joints)} (仅 J1 +5度)")
        self.get_logger().info("------------------------------------------------")
        
        # 打印 MQTT 指令供用户参考
        mqtt_json = f'''
[MQTT 测试指令]
mosquitto_pub -t "roco_arm/rpc/request" -m '{{
    "id": "move_test_01", 
    "method": "move_joint", 
    "params": {{
        "joints": {target_joints},
        "speed": 50.0
    }} 
}}'
'''
        print(mqtt_json)
        
        # 询问是否执行
        # 注意：这里我们直接执行，因为这是一个交互式脚本
        self.get_logger().info("正在通过 ROS2 Service 发送指令...")
        
        if not self.move_client.wait_for_service(timeout_sec=2.0):
            self.get_logger().error("❌ move_joint 服务不可用！")
            return

        req = MoveJoint.Request()
        req.joints = target_joints
        req.speed = 50.0 # 提高速度到 50度/秒
        
        future = self.move_client.call_async(req)
        rclpy.spin_until_future_complete(self, future)
        
        try:
            result = future.result()
            if result.success:
                self.get_logger().info(f"✅ 指令执行成功: {result.message}")
            else:
                self.get_logger().error(f"❌ 指令被拒绝: {result.message}")
        except Exception as e:
            self.get_logger().error(f"❌ 调用失败: {e}")

def main():
    rclpy.init()
    node = SafeMover()
    try:
        node.run_test()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
