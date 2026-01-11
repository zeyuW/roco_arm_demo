# backend/ros2_interface/registry.py


import yaml
import os
import rclpy
from .generic_client import GenericServiceClient

class Ros2ClientRegistry:
    def __init__(self):
        # 核心改变：按 srv_name 存储，实现同服务名下的节点复用
        self._clients = {} 
        self._initialized = False
        self.config = self._load_config()

    def _load_config(self):
        config_path = os.path.join(os.path.dirname(__file__), '../config/services.yaml')
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Config file not found: {config_path}")
        with open(config_path, 'r') as f:
            return yaml.safe_load(f) or {}

    def init(self):
        """显式初始化 ROS2"""
        if not self._initialized:
            rclpy.init()
            self._initialized = True

    def get(self, method: str):
        """
        根据 method 获取 Client
        优化点：如果多个 method 对应同一个 srv_name，则返回同一个实例
        """
        info = self.config.get(method)
        if not info:
            raise ValueError(f"No config entry found for method: {method}")

        srv_name = info['srv_name']
        srv_type = info['srv_type']

        # 以 srv_name 为 key，确保 execute_arm_cmd 只会创建一个 GenericServiceClient 实例
        if srv_name not in self._clients:
            print(f"[REGISTRY] Creating new client for service: {srv_name} ({srv_type})")
            self._clients[srv_name] = GenericServiceClient(srv_type, srv_name)
        
        return self._clients[srv_name]

    def get_mapping(self, method: str):
        """获取指定 method 的参数映射表"""
        return self.config.get(method, {}).get('mapping', {})

    def shutdown(self):
        """销毁所有节点并关闭 ROS2"""
        if self._initialized:
            for srv_name, client in self._clients.items():
                print(f"[REGISTRY] Destroying client: {srv_name}")
                client.destroy_node()
            rclpy.shutdown()
            self._initialized = False