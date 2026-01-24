# backend/main.py
from mqtt_bridge.mqtt_client import MqttBridge
from command_dispatcher.dispatcher import CommandDispatcher
from command_dispatcher.handlers import auto_register_handlers
from ros2_interface.registry import Ros2ClientRegistry
from ros2_interface.status_monitor import StatusMonitor
import rclpy
from rclpy.executors import MultiThreadedExecutor

def main():
    # 显式初始化 ROS2
    rclpy.init()

    # 使用多线程执行器，避免 MQTT 线程回调 ROS 服务时阻塞主线程
    executor = MultiThreadedExecutor()

    # 将 executor 传入 registry，以便自动添加动态创建的节点
    ros_registry = Ros2ClientRegistry(executor=executor) 
    # ros_registry.init() # 已在外部初始化

    # 将 registry 中的所有 clients 加入到 executor
    # 注意：此时 clients 还是空的，需要在 registry 动态创建 client 后手动 add_node (需要修改 registry)
    # 或者我们在这里不处理，改为在 GenericServiceClient 中不使用 spin_until_future_complete

    dispatcher = CommandDispatcher()    #命令调度器，存储命令与对应的处理函数
    auto_register_handlers(dispatcher, ros_registry)    #自动注册，提前把handler中的命令与处理函数注册到command Dispatcher

    bridge = MqttBridge(dispatcher)     #MQTT桥接器：连接MQTT服务器、接受MQTT外部指令，调用调度器指令
    bridge.start() # 启动 MQTT 后台线程

    # 初始化状态监控节点
    status_monitor = StatusMonitor(bridge.publish)
    executor.add_node(status_monitor)

    print("[Backend] 服务已启动 (MQTT + ROS2 Monitor)")

    try:
        # 使用 MultiThreadedExecutor 运行
        executor.spin()
    except KeyboardInterrupt:
        print("正在停止服务...")
    finally:
        bridge.stop()
        status_monitor.destroy_node()
        ros_registry.shutdown()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
