import sys
import pytest
from unittest.mock import MagicMock

# 0. 在导入 ros2_interface 之前 Mock 掉 rclpy
sys.modules["rclpy"] = MagicMock()
sys.modules["rclpy.node"] = MagicMock()

# 引入真实模块
from command_dispatcher.handlers import auto_register_handlers
from command_dispatcher.dispatcher import CommandDispatcher
from ros2_interface.registry import Ros2ClientRegistry

# 模拟 ROS2 客户端
class FakeRosClient:
    def call(self, params, config):
        return {"success": True, "message": f"Called with {params}"}

@pytest.fixture
def fake_ros_registry():
    # 创建一个 Mock 对象替代 Ros2ClientRegistry
    registry = MagicMock(spec=Ros2ClientRegistry)
    
    # 模拟配置 (模拟 services.yaml 的内容)
    registry.config = {
        "test_method": {
            "srv_name": "test_service",
            "srv_type": "test/Srv",
            "defaults": {"val": 1}
        }
    }
    
    # 模拟 get_client_by_config 方法
    # 返回 (FakeClient, config_dict)
    registry.get_client_by_config.side_effect = lambda name: (FakeRosClient(), registry.config[name])
    
    return registry

@pytest.fixture
def dispatcher():
    return CommandDispatcher()

def test_auto_register_handlers(dispatcher, fake_ros_registry):
    """
    验证：
    1. auto_register_handlers 能从 registry.config 读取方法名
    2. 能正确注册到 dispatcher
    3. 调用 dispatcher 能触发 registry.get_client_by_config
    """
    # 执行自动注册
    auto_register_handlers(dispatcher, fake_ros_registry)

    # 1. 检查 handler 是否已注册
    assert "test_method" in dispatcher._handlers
    
    # 2. 模拟 MQTT 调用
    mqtt_params = {"input": 123}
    result = dispatcher.dispatch("test_method", mqtt_params)
    
    # 3. 验证结果
    assert result["success"] is True
    assert "Called with {'input': 123}" in result["message"]
    
    # 4. 验证 registry 交互
    fake_ros_registry.get_client_by_config.assert_called_with("test_method")

def test_handler_execution_flow(dispatcher, fake_ros_registry):
    """
    验证 handler 闭包是否正确捕获了配置信息
    """
    auto_register_handlers(dispatcher, fake_ros_registry)
    
    # 调用
    dispatcher.dispatch("test_method", {})
    
    # 确认 get_client_by_config 被正确调用
    fake_ros_registry.get_client_by_config.assert_called_with("test_method")
