# ROCO Arm MQTT JSON-RPC 通信协议（v3.0）

**文档状态**：已发布  
**最后更新**：2026-01-25  
**架构**：事件驱动 / 速率匹配  
**适用范围**：前端（Vue/HMI） <--> Python 后端 <--> ROS2 驱动

## 1. 概述
本协议定义了用户界面（HMI）与机器人控制系统之间的异步通信标准，解决了之前在状态同步、部署耦合和客户端一致性方面的局限性。

### v3.0 主要改进
1. **速率匹配**：ROS 驱动（20Hz）→ 后端（10Hz）→ 前端，避免混叠和冗余流量。
2. **部署标准化**：统一 MQTT TCP（1883）和 WebSockets（9001）配置，实现 Docker/本地无缝部署。
3. **统一客户端**：所有前端通信统一使用 `mqtt.js` 插件。

## 2. 连接与部署

### 2.1 标准 Broker 配置
系统需要使用以下监听器的标准 Mosquitto broker：

- **TCP 监听器**：端口 `1883`（供 Python 后端使用）
- **WebSocket 监听器**：端口 `9001`（供 Web 前端使用）

**配置文件**：`deploy/mosquitto.conf`
```conf
listener 1883
protocol mqtt
listener 9001
protocol websockets
```

### 2.2 连接参数

| 客户端          | 协议       | 端口  | Keep Alive | 重连策略                     |
|-----------------|------------|-------|------------|------------------------------|
| **前端（Vue）** | `ws://`    | 9001  | 60s        | 自动重连（2s、5s、10s 退避） |
| **后端（Python）** | `tcp://` | 1883  | 60s        | 永久循环（自动重连）         |

---

## 3. 主题结构与 QoS

### 3.1 主题定义

| 用途           | 主题名称                     | QoS | 方向          | 载荷类型                  |
|----------------|------------------------------|-----|---------------|---------------------------|
| **命令请求**   | `roco_arm/rpc/request`       | **1** | Web → Backend | JSON-RPC 2.0 请求         |
| **命令响应**   | `roco_arm/rpc/response`      | **1** | Backend → Web | JSON-RPC 2.0 响应         |
| **机器人状态** | `roco_arm/status`            | **0** | Backend → Web | 自定义 JSON 状态          |

- **QoS 1（至少一次）**：用于命令，确保按钮操作不丢失。
- **QoS 0（最多一次）**：用于 10Hz 状态流，丢包优于延迟/背压。

---

## 4. 消息载荷格式

### 4.1 控制命令（JSON-RPC 2.0）

**请求（前端 → 后端）：**
```json
{
  "jsonrpc": "2.0",
  "method": "move_joint",
  "params": {
    "joints": [0, -90, 90, 0, 90, 0],
    "speed": 50
  },
  "id": "cmd_timestamp_random"
}
```

**响应（后端 → 前端）：**
```json
{
  "jsonrpc": "2.0",
  "id": "cmd_timestamp_random",
  "result": {
    "success": true,
    "message": "命令已接受"
  }
}
```

- **错误响应**：使用 `error` 对象替代 `result`。

### 4.2 机器人状态
**主题**：`roco_arm/status`  
**频率**：10Hz（100ms）  
**格式**：
```json
{
  "type": "robot_status",
  "seq": 1024,
  "ts": 1700000000123,
  "is_connected": true,
  "is_enabled": true,
  "is_moving": false,
  "error_code": 0,
  "joint_angles": [0.0, -90.0, 90.0, 0.0, 90.0, 0.0],  // 精度：2 位小数
  "tcp_pose": [300.5, 0.0, 400.0, 180.0, 0.0, 0.0]
}
```

---

## 5. 前端实现指南

### 5.1 初始化
统一使用 `src/plugins/mqtt.js` 插件。

```javascript
// main.js
import mqttPlugin from './plugins/mqtt';
app.use(mqttPlugin);
```

### 5.2 发送命令
```javascript
// 在 Vue 组件中
try {
  const result = await this.$mqtt.sendRequest('move_joint', {
    joints: [0, 0, 0, 0, 0, 0],
    speed: 20
  });
  console.log('成功:', result);
} catch (error) {
  console.error('失败:', error);
}
```

### 5.3 订阅状态
```javascript
mounted() {
  if (this.$mqtt) {
    this.$mqtt.onEvent('roco_arm/status', (data) => {
      this.updateUI(data);
    });
  }
}
```

---

## 6. 后端与驱动适配要求

### 6.1 频率匹配策略
为保证 UI 更新平滑且不产生网络拥塞：

1. **ROS 驱动**：以 **20Hz（50ms）** 发布 `/roco_arm/robot_status`  
   配置：`driver_config.cpp` → 默认 `50` ms

2. **后端监控**：订阅 ROS 主题，但将 MQTT 发布限流到 **10Hz（100ms）**  
   配置：`backend_params.yaml` → `mqtt_status_period_ms: 100`

### 6.2 验证步骤
1. **启动 Broker**：`mosquitto -c deploy/mosquitto.conf`
2. **检查端口**：确保 1883 和 9001 端口已开放
3. **监控频率**：
   使用以下命令验证约 10 条消息/秒：
  ```txt
   mosquitto_sub -t "roco_arm/status" | awk '{print systime()}'
  ```