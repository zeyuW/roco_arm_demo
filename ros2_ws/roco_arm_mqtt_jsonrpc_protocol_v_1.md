# roco_arm MQTT + JSON-RPC 2.0 协议规范（v1）

> **适用阶段**：roco_arm_demo 阶段 2（Vue → MQTT → ROS2）  
> **目标**：定义一套长期可演进、前后端解耦、可映射 ROS2 的通信协议

---

## 1. 设计目标

- 前端（Vue）**不感知 ROS2**
- 后端作为 **MQTT ↔ ROS2 业务中枢**
- MQTT Topic 具备**明确语义**，可被订阅、过滤、监控
- Payload 采用 **JSON-RPC 2.0 风格**，提供标准化请求 / 响应
- 支持：
  - 多机械臂（arm_id）
  - 控制 / 状态 / 事件分离
  - 后续阶段扩展（权限、版本、仿真）

---

## 2. MQTT Topic 命名规范

### 2.1 总体结构

```
roco_arm/{arm_id}/{channel}/{resource}
```

| 字段 | 含义 |
|----|----|
| arm_id | 机械臂唯一 ID（如 arm_01） |
| channel | 通信通道类型 |
| resource | 资源 / 动作名称 |

---

### 2.2 channel 定义

| channel | 含义 | 方向 |
|--------|------|------|
| cmd | 控制指令 | Vue → Backend |
| response | RPC 响应 | Backend → Vue |
| state | 状态流 | Backend → Vue |
| event | 异步事件 | Backend → Vue |
| system | 系统级信息 | Backend → Vue |
| config | 参数配置 | 双向 |

---

## 3. JSON-RPC 2.0 Payload 规范（裁剪版）

> 本协议 **遵循 JSON-RPC 2.0 核心思想**，但不强制所有字段在所有场景出现。

---

### 3.1 RPC 请求（Request）

**适用 channel**：`cmd` / `config`

```json
{
  "jsonrpc": "2.0",
  "id": "uuid-v4",
  "method": "enable",
  "params": {
    "value": true
  }
}
```

#### 字段说明

| 字段 | 必选 | 说明 |
|----|----|----|
| jsonrpc | 是 | 固定为 "2.0" |
| id | 是 | 请求唯一 ID（UUID v4） |
| method | 是 | 方法名，**必须与 Topic resource 一致** |
| params | 否 | 参数对象 |

---

### 3.2 RPC 响应（Response）

**适用 channel**：`response`

#### 成功响应

```json
{
  "jsonrpc": "2.0",
  "id": "uuid-v4",
  "result": {
    "success": true
  }
}
```

#### 失败响应

```json
{
  "jsonrpc": "2.0",
  "id": "uuid-v4",
  "error": {
    "code": 1002,
    "message": "arm not enabled"
  }
}
```

---

### 3.3 状态 / 事件消息（Publish Only）

**特点**：
- 无 `id`
- 无 response
- `method` 仅作为语义标签

```json
{
  "jsonrpc": "2.0",
  "method": "joint_state",
  "params": {
    "joint": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
    "velocity": [0, 0, 0, 0, 0, 0]
  }
}
```

---

## 4. 核心 Topic 与 Method 定义

### 4.1 机械臂使能 / 去使能

**CMD**
```
roco_arm/{arm_id}/cmd/enable
```

```json
{
  "jsonrpc": "2.0",
  "id": "uuid",
  "method": "enable",
  "params": { "value": true }
}
```

**RESPONSE**
```
roco_arm/{arm_id}/response/enable
```

---

### 4.2 急停（E-Stop）

```
roco_arm/{arm_id}/cmd/estop
```

```json
{
  "jsonrpc": "2.0",
  "id": "uuid",
  "method": "estop",
  "params": { "value": true }
}
```

---

### 4.3 关节运动控制

```
roco_arm/{arm_id}/cmd/move_joint
```

```json
{
  "jsonrpc": "2.0",
  "id": "uuid",
  "method": "move_joint",
  "params": {
    "joint": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
    "speed": 0.5
  }
}
```

---

### 4.4 关节状态（高频）

```
roco_arm/{arm_id}/state/joint
```

```json
{
  "jsonrpc": "2.0",
  "method": "joint_state",
  "params": {
    "joint": [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
    "velocity": [0, 0, 0, 0, 0, 0]
  }
}
```

---

### 4.5 TCP 位姿状态

```
roco_arm/{arm_id}/state/pose
```

---

### 4.6 错误事件

```
roco_arm/{arm_id}/event/error
```

```json
{
  "jsonrpc": "2.0",
  "method": "error",
  "params": {
    "code": 2013,
    "level": "FATAL",
    "message": "Joint 3 over current"
  }
}
```

---

## 5. 错误码规范（v1）

### 5.1 系统错误（1000–1999）

| code | 含义 |
|------|------|
| 1000 | 未知错误 |
| 1001 | 参数非法 |
| 1002 | 机械臂未使能 |
| 1003 | 系统忙 |

### 5.2 运动错误（2000–2999）

| code | 含义 |
|------|------|
| 2001 | 轨迹规划失败 |
| 2002 | 关节超限 |
| 2013 | 关节过流 |

---

## 6. RPC 使用边界（强制）

### 必须使用 RPC 的场景
- enable / disable
- estop
- move_joint / move_pose
- config/get / config/set

### 禁止使用 RPC 的场景
- joint_state
- pose_state
- heartbeat
- log / telemetry

---

## 7. ROS2 映射建议

| MQTT | ROS2 |
|------|------|
| cmd/enable | Service |
| cmd/move_joint | Action |
| state/joint | Topic |
| event/error | Topic |

---

## 8. 版本说明

- **v1.0**：基础控制 + 状态 + JSON-RPC 风格（当前）
- v2.x：权限 / 用户 / 仿真 / 多源控制

---

> 本文档为 roco_arm MQTT 通信协议的**唯一权威定义**，修改需评审。

