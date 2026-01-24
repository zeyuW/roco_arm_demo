# backend/command_dispatcher/handlers/__init__.py
from gc import disable
import os
import yaml
from command_dispatcher.dispatcher import CommandDispatcher

def auto_register_handlers(dispatcher: CommandDispatcher, ros_registry):
    """
    自动注册所有 services.yaml 中定义的指令
    """
    # 遍历配置中的所有 key (例如 arm_enable, move_joint)
    for method_name in ros_registry.config.keys():
        
        # 使用闭包捕获 method_name
        def create_handler(m_name=method_name):
            def handler_func(mqtt_params):
                # 1. 调用刚才修复的 get_client_by_config
                client, config_info = ros_registry.get_client_by_config(m_name)
                
                # 2. 执行调用 (generic_client 会处理参数填充)
                return client.call(mqtt_params, config_info)
            return handler_func
        
        dispatcher.register(method_name, create_handler())
        print(f"[Handler] Registered: {method_name}")