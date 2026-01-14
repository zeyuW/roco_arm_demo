# ros2_ws/src/arm_control/arm_control/arm_control_node.py
import rclpy
from rclpy.node import Node
from arm_msgs.srv import ExecuteCmd
import json


class ArmControlNode(Node):
    def __init__(self):
        super().__init__('arm_control_node')
        
        # 注册唯一的万能指令接口
        self.execute_srv = self.create_service(ExecuteCmd, 'execute_arm_cmd', self.handle_execute_cmd)

        # 映射表：使用明确的语义化命名
        self.handlers = {
            "arm_enable":  self.arm_enable,
            "arm_disable": self.arm_disable,
            # 以后新增功能示例:
            "arm_move_joint": self.arm_move_joint,
            # "arm_get_status": self.arm_get_status,
        }
        
        self.get_logger().info("Arm Control Node started")

    def handle_execute_cmd(self, request, response):
        """核心分发逻辑"""
        cmd = request.cmd
        try:
            params = json.loads(request.params) if request.params else {}
        except json.JSONDecodeError:
            response.success = False
            response.message = f"Invalid JSON params for command: {cmd}"
            return response

        # 根据明确的命令名称调用对应方法
        if cmd in self.handlers:
            self.get_logger().info(f"[EXECUTE] {cmd}")
            return self.handlers[cmd](params, response)
        else:
            response.success = False
            response.message = f"Command '{cmd}' is not recognized by this node."
            return response

    # --- 明确命名的功能模块 ---

    def arm_enable(self, params, response):
        """执行机械臂硬件使能"""
        # TODO: 调用硬件驱动 SDK
        self.get_logger().info("Hardware Request: Enable Arm")
        response.success = True
        response.message = "Arm hardware enabled"
        return response

    def arm_disable(self, params, response):
        """执行机械臂硬件去使能"""
        # TODO: 调用硬件驱动 SDK
        self.get_logger().info("Hardware Request: Disable Arm")
        response.success = True
        response.message = "Arm hardware disabled"
        return response

    # --- 以后新增功能只需按此格式添加 ---
    def arm_move_joint(self, params, response):
        """执行机械臂关节移动"""
        self.get_logger().info("Hardware Request: Move Joint")
        response.success = True
        response.message = "Move Arm Joint "
        return response

    
def main():
    rclpy.init()
    node = ArmControlNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        rclpy.shutdown()