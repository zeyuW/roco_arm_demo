# backend/ros2_interface/generic_client.py

import json
import importlib
import rclpy
from rclpy.node import Node
from rclpy.task import Future

class GenericServiceClient(Node):
    def __init__(self, srv_type_str, srv_name):
        # 命名节点，替换掉非法字符
        node_name = f'gen_client_{srv_name.replace("/", "_")}'
        super().__init__(node_name)
        
        # 1. 动态加载 ROS2 服务类
        try:
            pkg_name, _, srv_name_part = srv_type_str.replace('/', '.').rpartition('.')
            module = importlib.import_module(pkg_name)
            self.srv_class = getattr(module, srv_name_part)
        except (ImportError, AttributeError) as e:
            self.get_logger().error(f"Failed to load service {srv_type_str}: {e}")
            raise

        # 2. 创建客户端
        self.cli = self.create_client(self.srv_class, srv_name)
        self.srv_name = srv_name
        self.is_execute_cmd_type = (srv_name_part == "ExecuteCmd")

    def call(self, params: dict, mapping: dict, timeout_sec: float = 10.0):
        """
        统一调用接口
        :param params: MQTT 传来的原始参数字典
        :param mapping: services.yaml 中的映射配置
        :param timeout_sec: 整体超时时间
        """
        
        # 1. 等待服务上线（防止在服务启动瞬间调用失败）
        if not self.cli.wait_for_service(timeout_sec=2.0):
            return {"success": False, "message": f"ROS2 Service [{self.srv_name}] offline"}

        # 2. 构造请求对象
        req = self.srv_class.Request()

        try:
            if self.is_execute_cmd_type:
                # 万能指令封装逻辑
                req.cmd = mapping.get("_cmd_name", "unknown")
                # 将 params 整个打包成字符串
                req.params = json.dumps(params)
            else:
                # 标准服务映射逻辑 (如 SetBool, Trigger 等)
                for mqtt_key, ros_key in mapping.items():
                    if mqtt_key in params:
                        setattr(req, ros_key, params[mqtt_key])
        except Exception as e:
            return {"success": False, "message": f"Request mapping error: {str(e)}"}

        # 3. 发送异步请求
        self.get_logger().info(f"Calling service {self.srv_name} with cmd: {getattr(req, 'cmd', 'N/A')}")
        future = self.cli.call_async(req)
        
        # 4. 阻塞等待结果（带超时保护）
        # 注意：在单线程后端中，spin_until_future_complete 会驱动当前节点处理回调
        rclpy.spin_until_future_complete(self, future, timeout_sec=timeout_sec)

        if future.done():
            try:
                res = future.result()
                return self._process_response(res)
            except Exception as e:
                return {"success": False, "message": f"Service call exception: {str(e)}"}
        else:
            # 如果超时，取消该任务（ROS2 中 Future 无法直接 cancel 硬件执行，但能释放后端等待）
            return {"success": False, "message": f"Service call timeout after {timeout_sec}s"}

    def _process_response(self, res):
        """解析 ROS2 返回的结果，并处理 payload JSON"""
        success = getattr(res, 'success', False)
        message = getattr(res, 'message', 'No message returned')
        data_payload = None

        # 如果存在 payload 字段且不为空，尝试进行 JSON 反序列化
        if hasattr(res, 'payload') and res.payload:
            try:
                data_payload = json.loads(res.payload)
            except json.JSONDecodeError:
                data_payload = res.payload # 解析失败则保留原字符串
                self.get_logger().warn(f"Failed to decode payload JSON: {res.payload}")

        return {
            "success": success,
            "message": message,
            "data": data_payload  # 这里的 data 会直接返回给前端 Vue
        }