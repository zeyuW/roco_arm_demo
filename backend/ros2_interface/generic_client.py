# backend/ros2_interface/generic_client.py
import importlib
import rclpy
from rclpy.node import Node

class GenericServiceClient(Node):
    def __init__(self, srv_type_str, srv_name):
        safe_name = f"client_{srv_name.replace('/', '_')}"
        super().__init__(safe_name)
        
        self.srv_name = srv_name
        
        # 动态加载服务类型
        try:
            # 处理 "arm_msgs/srv/SetEnable" 格式
            pkg, _, srv = srv_type_str.partition('/srv/')
            if not srv:
                # 兼容 "arm_msgs/SetEnable" 格式
                pkg, _, srv = srv_type_str.rpartition('/')
                
            module = importlib.import_module(f'{pkg}.srv')
            self.srv_class = getattr(module, srv)
        except Exception as e:
            self.get_logger().error(f"无法加载服务类型 {srv_type_str}: {e}")
            raise

        self.cli = self.create_client(self.srv_class, srv_name)

    def call(self, mqtt_params: dict, config_info: dict = None, timeout_sec=5.0):
        """
        智能调用：自动匹配 MQTT 参数到 ROS 请求字段
        """
        # 1. 检查服务在线
        if not self.cli.wait_for_service(timeout_sec=1.0):
            print(f"[ROS] 服务未就绪: {self.srv_name}")
            return {"success": False, "message": f"ROS服务未就绪: {self.srv_name}"}

        # 2. 创建请求对象
        req = self.srv_class.Request()
        
        # 3. 智能填充字段 (核心逻辑)
        try:
            # 获取 ROS 服务的所有字段类型
            ros_fields = req.get_fields_and_field_types()
            defaults = config_info.get('defaults', {}) if config_info else {}

            for field_name, field_type in ros_fields.items():
                value = None
                
                # A. 优先使用 MQTT 传来的参数
                if field_name in mqtt_params:
                    value = mqtt_params[field_name]
                
                # B. 否则使用 YAML 默认值
                elif field_name in defaults:
                    value = defaults[field_name]
                
                # 赋值并进行简单的类型转换
                if value is not None:
                    if 'double' in field_type or 'float' in field_type:
                        if isinstance(value, list):
                            value = [float(x) for x in value]
                        else:
                            value = float(value)
                    setattr(req, field_name, value)
            
            print(f"[ROS] 发送请求 -> {self.srv_name}: {req}")

        except Exception as e:
            return {"success": False, "message": f"参数构造失败: {str(e)}"}

        # 4. 异步发送并等待结果
        future = self.cli.call_async(req)
        
        # 在 spin 中等待直到完成或超时
        rclpy.spin_until_future_complete(self, future, timeout_sec=timeout_sec)

        if future.done():
            try:
                res = future.result()
                return {
                    "success": getattr(res, 'success', True),
                    "message": getattr(res, 'message', '执行完成')
                }
            except Exception as e:
                return {"success": False, "message": f"服务回调异常: {str(e)}"}
        else:
            return {"success": False, "message": "服务调用超时"}