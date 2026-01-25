# backend/ros2_interface/generic_client.py
import importlib
import rclpy
from rclpy.node import Node
import math

class GenericServiceClient(Node):
    def __init__(self, srv_type_str, srv_name):
        safe_name = f"client_{srv_name.replace('/', '_')}"
        super().__init__(safe_name)
        
        self.declare_parameter('topic_prefix', '/roco_arm')
        topic_prefix = self.get_parameter('topic_prefix').get_parameter_value().string_value
        self.srv_name = self._join_name(topic_prefix, srv_name)
        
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

        self.cli = self.create_client(self.srv_class, self.srv_name)

    @staticmethod
    def _join_name(prefix: str, name: str) -> str:
        if not name:
            return name
        if name.startswith('/'):
            return name
        if not prefix:
            return name
        p = prefix if prefix.startswith('/') else f'/{prefix}'
        p = p.rstrip('/')
        n = name.lstrip('/')
        return f'{p}/{n}'

    def call(self, mqtt_params: dict, config_info: dict = None, timeout_sec=5.0):
        """
        智能调用：自动匹配 MQTT 参数到 ROS 请求字段
        """
        # 1. 检查服务在线
        if not self.cli.wait_for_service(timeout_sec=3.0):
            print(f"[ROS] 服务未就绪: {self.srv_name} (wait_for_service timeout)")
            return {"success": False, "message": f"ROS服务未就绪: {self.srv_name}"}

        # 2. 创建请求对象
        req = self.srv_class.Request()
        
        # 3. 智能填充字段 (核心逻辑)
        try:
            # 获取 ROS 服务的所有字段类型
            ros_fields = req.get_fields_and_field_types()
            defaults = config_info.get('defaults', {}) if config_info else {}
            joints_unit = (config_info.get('joints_unit', '') if config_info else '').strip().lower()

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

                    if field_name == 'joints' and isinstance(value, list) and joints_unit == 'rad':
                        value = [float(x) * math.pi / 180.0 for x in value]

                    setattr(req, field_name, value)
            
            print(f"[ROS] 发送请求 -> {self.srv_name}: {req}")

        except Exception as e:
            return {"success": False, "message": f"参数构造失败: {str(e)}"}

        # 4. 异步发送并等待结果
        future = self.cli.call_async(req)
        
        # ⚠️ 关键修改：不能在回调线程中再次调用 spin (这会导致死锁或崩溃)
        # 使用手动循环等待 future 完成，以支持 timeout
        import time
        start_time = time.time()
        while not future.done():
            time.sleep(0.05)
            if time.time() - start_time > timeout_sec:
                return {"success": False, "message": f"服务调用超时 ({timeout_sec}s)"}
        
        try:
            result = future.result()
            return {
                "success": getattr(result, 'success', True),
                "message": getattr(result, 'message', '执行完成')
            }
        except Exception as e:
             return {"success": False, "message": f"服务调用异常/超时: {str(e)}"}
