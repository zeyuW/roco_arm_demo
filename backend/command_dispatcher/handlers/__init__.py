# backend/command_dispatcher/handlers/__init__.py
import os
import yaml

def auto_register_handlers(dispatcher, ros_registry):
    """
    配置驱动核心逻辑：
    1. 优先从 services.yaml 加载所有 Generic Handler。
    2. 允许在同一文件中通过 type: custom 定义高级逻辑。
    """
    
    config_path = os.path.join(os.path.dirname(__file__), "../../config/services.yaml")
    
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在：{config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        services_config = yaml.safe_load(f) or {}
    
    for method, info in services_config.items():
        handler_type = info.get("type", "generic") # 默认为通用型

        # --- 情况 A：通用型 (Generic) ---
        if handler_type == "generic":
            def create_generic_handler(m=method, i=info):
                def generic_handler(params):
                    client = ros_registry.get(m)
                    # 修正点：直接使用参数 i
                    mapping = i.get('mapping', {})
                    return client.call(params, mapping)
                return generic_handler
            
            dispatcher.register(method, create_generic_handler())
            print(f"[CONFIG REGISTER] 通用 -> {method}")

        # --- 情况 B：自定义配置型 (Custom) ---
        elif handler_type == "custom":
            def create_custom_handler(m=method, i=info):
                def custom_handler(params):
                    # 1. 参数合并与校验
                    default_params = i.get("default_params", {})
                    merged_params = {**default_params, **params}
                    
                    required = i.get("required_params", [])
                    for req_param in required:
                        if req_param not in merged_params:
                            raise ValueError(f"缺少必填参数：{req_param}")
                    
                    # 2. 获取客户端
                    ros_client_name = i.get("ros_client", m)
                    client = ros_registry.get(ros_client_name)
                    
                    # 3. 调用并处理结果
                    mapping = i.get('mapping', {})
                    result = client.call(merged_params, mapping)
                    
                    # 4. 后置转换
                    convert = i.get("result_convert", {})
                    if convert and isinstance(result, dict):
                        for old_key, new_key in convert.items():
                            if old_key in result:
                                result[new_key] = result.pop(old_key)
                    return result
                return custom_handler
            
            dispatcher.register_or_update(method, create_custom_handler())
            print(f"[CONFIG REGISTER] 自定义 -> {method} (已覆盖/更新)")