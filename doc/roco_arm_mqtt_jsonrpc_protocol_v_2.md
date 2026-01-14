
### 一、 架构演进对比与优缺点分析

#### 1. 对比维度

| 维度 | **V1.0 (旧架构：万能指令)** | **V2.0 (新架构：强类型契约)** |
| :--- | :--- | :--- |
| **ROS 接口** | `ExecuteCmd.srv` (string cmd, string params) | `SetEnable.srv`, `MoveJoint.srv` (float64[], bool) |
| **数据流向** | MQTT JSON -> Python(透传) -> C++(解析) | MQTT JSON -> Python(解析/填充) -> C++(执行) |
| **驱动角色** | **胖驱动 (Fat Driver)**：既管硬件，又管协议解析 | **瘦驱动 (Thin Driver)**：只管硬件，接收标准数据 |
| **安全性** | **低**：C++ 解析错误 JSON 可能导致 Core Dump | **高**：Python 在发送前拦截格式错误，C++ 只收合法数据 |
| **业务逻辑** | 耦合在 C++ 底层代码中 | 上移至 Python Backend (通过 YAML 配置默认值) |

#### 2. 新架构（V2.0）的优缺点

**优点 (Pros):**
1.  **极高的稳定性**：C++ 驱动不再处理脆弱的字符串解析，彻底消除了因 JSON 格式错误导致驱动崩溃的风险。
2.  **配置驱动开发**：像“默认速度”这样的业务逻辑，现在写在 `services.yaml` 里，改默认值不需要重新编译 C++。
3.  **符合 ROS2 标准**：使用标准的 `.srv` 定义，方便未来与其他 ROS 工具（如 MoveIt, Rviz）集成，也方便调试（`ros2 service call` tab补全更友好）。
4.  **职责分离**：Python 擅长处理数据和逻辑（大脑），C++ 擅长实时控制（肌肉），分工最优化。

**缺点 (Cons):**
1.  **前期开发稍繁琐**：每加一个新指令，需要在 `arm_msgs` 定义一个新的 `.srv` 文件，而不能像以前那样随便发个字符串就行。
2.  **文件依赖增加**：Backend 和 Driver 都强依赖 `arm_msgs` 的编译结果。

---

### 二、 ROCO Arm MQTT JSON-RPC 通信协议 (v2.0)

以下是根据最新架构生成的正式协议文档。

--- START OF FILE roco_arm_mqtt_jsonrpc_protocol_v_2.md ---

# ROCO Arm MQTT JSON-RPC 通信协议 (v2.0)

**文档状态**: `Debug`
**最后更新**: 2026-01-14
**适用范围**: 前端 (Vue/HMI) <--> Python 后端
**架构版本**: 强类型分层架构 (Strongly Typed Layered Architecture)

## 1. 概述 (Overview)
本协议定义了上位机前端与机械臂后端控制系统之间的异步通信标准。系统采用 **MQTT** 作为传输层，数据载荷遵循 **JSON-RPC 2.0** 规范。

与 v1.0 相比，v2.0 后端采用了**强类型 ROS2 服务**。Python 后端充当“智能网关”，负责将 MQTT JSON 参数自动映射并填充到 ROS2 的标准数据结构中，C++ 驱动层不再处理原始 JSON 字符串。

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
  "id": "req_001",          // [必填] 唯一ID
  "method": "move_joint",   // [必填] 方法名，严格对应 services.yaml 中的键
  "params": {               // [选填] 参数对象，后端将根据 key 自动填充 ROS 字段
      "joints": [10.0, 20.0, ...]
  }
}
```

### 3.2 响应包 (Response)
后端处理完 ROS2 请求后，发送至 `response` Topic。

**执行成功 (Success):**
```json
{
  "jsonrpc": "2.0",
  "id": "req_001",
  "result": {
      "success": true,      // 对应 ROS .srv 中的 bool success
      "message": "运动指令已发送" // 对应 ROS .srv 中的 string message
  }
}
```

**发生错误 (Error):**
```json
{
  "jsonrpc": "2.0",
  "id": "req_001",
  "error": {
      "code": -32603,       // 标准 JSON-RPC 错误码
      "message": "参数构造失败: joints必须是6个浮点数" // 具体的错误描述
  }
}
```

---

## 4. API 方法字典 (Methods)
> **配置中心**: `backend/config/services.yaml`
> **底层实现**: `ros2_ws/src/roco_arm_driver`

### 4.1 机械臂使能 (Arm Enable)

将机械臂切换至伺服使能状态（松抱闸）。

*   **Method**: `"arm_enable"`
*   **Params**: 无需传参
*   **后端处理逻辑**:
    *   映射服务: `arm_msgs/srv/SetEnable`
    *   自动填充: `request.enable = true` (读取自 `services.yaml` defaults)

**请求示例**:
```json
{
  "jsonrpc": "2.0",
  "method": "arm_enable",
  "params": {},
  "id": "enable_01"
}
```

### 4.2 机械臂去使能 (Arm Disable)

将机械臂切换至下电状态（锁抱闸）。

*   **Method**: `"arm_disable"`
*   **Params**: 无需传参
*   **后端处理逻辑**:
    *   映射服务: `arm_msgs/srv/SetEnable`
    *   自动填充: `request.enable = false`

**请求示例**:
```json
{
  "jsonrpc": "2.0",
  "method": "arm_disable",
  "params": {},
  "id": "disable_01"
}
```

### 4.3 关节空间运动 (Move Joint)

控制机械臂 6 个关节运动到指定角度。

*   **Method**: `"move_joint"`
*   **Params**:
    *   `joints` (Array<number>): **[必填]** 6个关节角度值 (单位: 度)。
    *   `speed` (number): **[选填]** 运动速度 (0-100)。如果不传，后端默认填充 `20.0`。
*   **后端处理逻辑**:
    *   映射服务: `arm_msgs/srv/MoveJoint`
    *   类型转换: Python List -> ROS `float64[6]`

**请求示例 (完整参数)**:
```json
{
  "jsonrpc": "2.0",
  "method": "move_joint",
  "params": {
      "joints": [0.0, -90.0, 90.0, 0.0, 90.0, 0.0],
      "speed": 50.0
  },
  "id": "mv_01"
}
```

**请求示例 (使用默认速度)**:
```json
{
  "jsonrpc": "2.0",
  "method": "move_joint",
  "params": {
      "joints": [10.0, 20.0, 30.0, 40.0, 50.0, 60.0]
  },
  "id": "mv_02"
}
```

---

## 5. 错误码说明 (Error Codes)

| 错误码 | 含义 | 常见原因 |
| :--- | :--- | :--- |
| **-32601** | Method not found | 请求了 `services.yaml` 中未定义的方法名。 |
| **-32602** | Invalid params | 参数缺失或类型错误（例如 `joints` 长度不为6）。 |
| **-32603** | Internal error | ROS2 服务未就绪、C++ 驱动离线或 SDK 报错。 |

## 6. 开发与调试指南

1.  **参数缺失**: 如果前端未发送 `speed`，Python 后端会自动从配置文件注入默认值。
2.  **类型校验**: 后端会尝试将字符串转换为浮点数（例如 `"20"` -> `20.0`），但建议前端严格发送 Number 类型。
3.  **日志追踪**:
    *   前端发出指令后，可在 Backend 终端看到 `[ROS] 发送请求...`。
    *   C++ Driver 终端会打印 `[接收数据] ...`。
    *   如果 Backend 报错 `参数构造失败`，请检查 JSON 字段名是否与 ROS `.srv` 定义一致。