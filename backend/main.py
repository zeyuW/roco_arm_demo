# backend/main.py
from mqtt_bridge.mqtt_client import MqttBridge
from command_dispatcher.dispatcher import CommandDispatcher
from command_dispatcher.handlers import auto_register_handlers
from ros2_interface.registry import Ros2ClientRegistry


def main():
    ros_registry = Ros2ClientRegistry() #Ros2的客户端注册中心，机械臂使能/去使能等
    ros_registry.init() 

    dispatcher = CommandDispatcher()    #命令调度器，存储命令与对应的处理函数
    auto_register_handlers(dispatcher, ros_registry)    #自动注册，提前把handler中的命令与处理函数注册到command Dispatcher

    bridge = MqttBridge(dispatcher)     #MQTT桥接器：连接MQTT服务器、接受MQTT外部指令，调用调度器指令

    try:
        bridge.spin()
    except KeyboardInterrupt:
        ros_registry.shutdown()


if __name__ == "__main__":
    main()
