# backend/ros2_interface/registry.py
import yaml
import os
import rclpy
from .generic_client import GenericServiceClient

class Ros2ClientRegistry:
    def __init__(self, executor=None):
        self._clients = {} 
        self._initialized = False
        self.executor = executor
        self.config = self._load_config()

    def _load_config(self):
        # 修正路径：从 ros2_interface/ 向上跳一级到 config/
        base_dir = os.path.dirname(__file__)
        config_path = os.path.join(base_dir, '../config/services.yaml')
        
        if not os.path.exists(config_path):
            print(f"[WARN] Config file not found at: {config_path}")
            return {}
            
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f) or {}

    def init(self):
        if not self._initialized:
            try:
                rclpy.init()
            except Exception:
                pass 
            self._initialized = True

    def get_client_by_config(self, method_name: str):
        """
        根据方法名获取 (客户端对象, 配置字典)
        """
        info = self.config.get(method_name)
        if not info:
            raise ValueError(f"Method '{method_name}' not defined in services.yaml")

        srv_name = info.get('srv_name')
        srv_type = info.get('srv_type')

        if not srv_name or not srv_type:
            raise ValueError(f"Incomplete config for '{method_name}'")

        # 复用客户端连接
        client_key = f"{srv_type}::{srv_name}"
        
        if client_key not in self._clients:
            print(f"[Registry] Creating new client for: {srv_name} ({srv_type})")
            new_client = GenericServiceClient(srv_type, srv_name)
            self._clients[client_key] = new_client
            
            # 如果提供了 executor，立即将新节点加入
            if self.executor:
                self.executor.add_node(new_client)
        
        # 返回 (客户端, 配置信息)
        return self._clients[client_key], info

    def shutdown(self):
        for client in self._clients.values():
            client.destroy_node()
        if self._initialized:
            rclpy.shutdown()
            self._initialized = False
