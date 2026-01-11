# backend/command_dispatcher/dispatcher.py
class CommandDispatcher:
    def __init__(self):
        self._handlers = {}


    def register(self, method: str, handler):
        if method in self._handlers:
            # 给dispatcher加保护，防止后注册的 handler 静默覆盖前一个（相同方法冲突时）
            raise RuntimeError(
                f"Handler already registered: {method} "
                f"({type(self._handlers[method]).__name__} vs {type(handler).__name__})"
            )
        self._handlers[method] = handler
    
    def register_or_update(self, method: str, handler):
        """
        注册或更新 Handler（支持覆盖已存在的handler，用于自定义配置覆盖通用配置）
        无需新建任何文件，仅通过配置文件即可完成覆盖
        """
        self._handlers[method] = handler  # 直接覆盖，无异常抛出


    def dispatch(self, method: str, params: dict):
        if method not in self._handlers:
            raise ValueError(f"Unknown method: {method}")
        return self._handlers[method](params)
