# ROCO Arm MQTT JSON-RPC 通信协议 (v1.0)

**文档状态**: `Draft`
**最后更新**: 2025-01-12
**适用范围**: 前端 (Vue/HMI) <--> Python 后端

## 1. 概述 (Overview)
本协议定义了上位机前端与机械臂后端控制系统之间的异步通信标准。系统采用 **MQTT** 作为传输层，数据载荷遵循 **JSON-RPC 2.0** 规范。

底层 ROS2 接口采用“万能指令”模式 (`ExecuteCmd.srv`)，因此协议具有高度的可扩展性，新增指令通常无需修改后端源码，仅需更新配置文件。

## 2. 连接配置 (Connection)

| 参数项 | 值 | 说明 |
| :--- | :--- | :--- |
| **Protocol** | MQTT (TCP) | |
| **Broker Host** | `127.0.0.1` | 生产环境请替换为工控机实际 IP |
| **Port** | `1883` | 默认非加密端口 |
| **Keep Alive** | `60` | 秒 |

### 2.1 Topic 定义
> 代码来源: `backend/mqtt_bridge/mqtt_client.py`

| 用途 | Topic 名称 | 方向 | 权限 |
| :--- | :--- | :--- | :--- |
| **发送指令** | `roco_arm/rpc/request` | 前端 -> 后端 | Pub |
| **接收响应** | `roco_arm/rpc/response` | 后端 -> 前端 | Sub |

---

## 3. 消息交互格式 (Payload)

### 3.1 请求包 (Request)
前端发送至 `request` Topic。

```json
{
  "jsonrpc": "2.0",
  "id": "unique_id_123",    // [必填] 唯一ID (UUID或时间戳)，用于匹配响应
  "method": "arm_enable",   // [必填] 方法名，对应 services.yaml 中的 key
  "params": {}              // [选填] 参数对象，将透传给 ROS2
}
```

### 3.2 响应包 (Response)
后端处理完 ROS2 请求后，发送至 `response` Topic。

**执行成功 (Success):**
```json
{
  "jsonrpc": "2.0",
  "id": "unique_id_123",    // 原样返回请求的 ID
  "result": {
      "success": true,      // 对应 ExecuteCmd.srv 中的 bool success
      "message": "OK",      // 对应 ExecuteCmd.srv 中的 string message
      "data": null          // (可选) 如果 message 是 JSON 字符串，此处解析后返回
  }
}
```

**发生错误 (Error):**
```json
{
  "jsonrpc": "2.0",
  "id": "unique_id_123",
  "error": {
      "code": 1000,         // 1000: 系统内部异常
      "message": "ROS2 Service unavailable"
  }
}
```

---

## 4. API 方法字典 (Methods)
> 配置来源: `backend/config/services.yaml`
> 接口定义: `ros2_ws/src/arm_msgs/srv/ExecuteCmd.srv`

以下方法为当前系统已注册的指令。

### 4.1 机械臂使能 (Arm Enable)

将机械臂切换至伺服使能状态（松抱闸）。

*   **Method**: `"arm_enable"`
*   **Params**: `None` (空对象 `{}` 或不传)
*   **ROS2 映射逻辑**:
    *   `req.cmd` = `"arm_enable"` (来自 mapping)
    *   `req.params` = `"{}"` (序列化后的 JSON)

**请求示例**:
```json
{
  "jsonrpc": "2.0",
  "method": "arm_enable",
  "params": {},
  "id": 1
}
```

### 4.2 机械臂去使能 (Arm Disable)

将机械臂切换至下电状态（锁抱闸）。

*   **Method**: `"arm_disable"`
*   **Params**: `None`
*   **ROS2 映射逻辑**:
    *   `req.cmd` = `"arm_disable"`
    *   `req.params` = `"{}"`

**请求示例**:
```json
{
  "jsonrpc": "2.0",
  "method": "arm_disable",
  "params": {},
  "id": 2
}
```

---

## 5. 待扩展接口 (Pending Implementation)

> **注意**：以下接口在你提供的 `services.yaml` 中尚未定义，建议添加到配置文件中以支持移动功能。

### 5.1 关节空间运动 (Move Joint)
*需在 `services.yaml` 中添加 `move_joint` 配置项。*

*   **Method**: `"move_joint"`
*   **Params**:
    *   `joints` (List[float]): 6个关节角度/弧度 [J1, J2, J3, J4, J5, J6]
    *   `speed` (float): 速度百分比 (0-100)

**推荐配置 (services.yaml)**:
```yaml
move_joint:
  srv_type: "arm_msgs/srv/ExecuteCmd"
  srv_name: "execute_arm_cmd"
  mapping: { "cmd": "move_joint" }
```

**请求示例**:
```json
{
  "jsonrpc": "2.0",
  "method": "move_joint",
  "params": {
      "joints": [0.0, -1.57, 1.57, 0.0, 0.0, 0.0],
      "speed": 50.0
  },
  "id": 3
}
```

---

## 6. 开发注意事项 (Notes)

1.  **参数类型安全**: 虽然 `ExecuteCmd.srv` 接受字符串参数，但前端发送的 JSON 数据类型（如 `float` vs `int`）应保持一致，以便 C++ 端解析。
2.  **超时处理**: 建议前端设置 `5000ms` 的响应超时。如果后端未在时间内回复，前端应提示“请求超时”。
3.  **Topic 一致性**: 请务必保证前端代码中的 Topic 常量与本文档 Section 2.1 完全一致。