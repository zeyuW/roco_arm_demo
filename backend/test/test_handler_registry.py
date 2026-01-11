import types
import pytest
from unittest.mock import MagicMock

# 引入你真实的 auto_register_handlers
from command_dispatcher.handlers import auto_register_handlers
from command_dispatcher.dispatcher import CommandDispatcher
from ros2_interface.registry import Ros2ClientRegistry

# 这里我们用 MagicMock 替代真实 ROS2 client，避免 rclpy 初始化
class FakeRosClient:
    def call(self, value):
        return f"called_with_{value}"

@pytest.fixture
def fake_ros_registry():
    registry = Ros2ClientRegistry()
    # mock get 方法
    registry.get = MagicMock(side_effect=lambda name: FakeRosClient())
    return registry

@pytest.fixture
def dispatcher():
    return CommandDispatcher()

def test_auto_register_handlers(dispatcher, fake_ros_registry):
    """
    验证：
    1️⃣ handlers/__init__.py 自动发现 handler
    2️⃣ handler 自动注册到 dispatcher
    3️⃣ dispatcher 调用 handler 不依赖真实 ROS2
    """
    auto_register_handlers(dispatcher, fake_ros_registry)

    # 检查 dispatcher 已经注册了 arm.enable
    assert "arm.enable" in dispatcher._handlers

    # 检查注册的 handler 可以被调用
    result = dispatcher.dispatch("arm.enable", {"value": 123})
    assert result == "called_with_123"

    # 确认 ros_registry.get 被调用过
    fake_ros_registry.get.assert_called_with("arm_enable")


def test_method_conflict_should_raise(dispatcher, fake_ros_registry):
    from command_dispatcher.handlers import auto_register_handlers

    # 第一次自动注册（正常）
    auto_register_handlers(dispatcher, fake_ros_registry)

    # 第二次自动注册（模拟重复加载 / 冲突）
    import pytest
    with pytest.raises(RuntimeError, match="Handler already registered"):
        auto_register_handlers(dispatcher, fake_ros_registry)
