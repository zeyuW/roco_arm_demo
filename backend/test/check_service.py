import threading
import rclpy
from rclpy.executors import MultiThreadedExecutor

from command_dispatcher.dispatcher import CommandDispatcher
from command_dispatcher.handlers import auto_register_handlers
from ros2_interface.registry import Ros2ClientRegistry

def main():
    rclpy.init()

    executor = MultiThreadedExecutor()
    registry = Ros2ClientRegistry(executor=executor, topic_prefix='/roco_arm')
    dispatcher = CommandDispatcher()
    auto_register_handlers(dispatcher, registry)

    spin_thread = threading.Thread(target=executor.spin, daemon=True)
    spin_thread.start()

    try:
        print("[SelfCheck] 1) arm_enable -> /roco_arm/set_enable")
        r1 = dispatcher.dispatch("arm_enable", {})
        print(r1)

        print("[SelfCheck] 2) move_joint -> /roco_arm/move_joint")
        r2 = dispatcher.dispatch("move_joint", {"joints": [0.0, -10.0, 10.0, 0.0, 0.0, 0.0], "speed": 30.0})
        print(r2)

        print("[SelfCheck] 3) arm_disable -> /roco_arm/set_enable")
        r3 = dispatcher.dispatch("arm_disable", {})
        print(r3)
    finally:
        executor.shutdown()
        registry.shutdown()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
