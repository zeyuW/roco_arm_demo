import mqtt from 'mqtt'
import { createJSONRPC } from '../utils/jsonrpc'

// ⚠️ WebSocket 端口必须和 Mosquitto 配置一致
const BROKER_URL = 'ws://localhost:9001'
const PUBLISH_TOPIC = 'roco_arm/rpc/request'

// 创建 MQTT 客户端
const client = mqtt.connect(BROKER_URL, {
  reconnectPeriod: 1000,      // 1秒重连
  connectTimeout: 5000,       // 连接超时
})

// MQTT 事件
client.on('connect', () => {
  console.log('[MQTT] connected to broker')
})

client.on('reconnect', () => {
  console.log('[MQTT] reconnecting...')
})

client.on('error', (err) => {
  console.error('[MQTT] error:', err)
})

// 发送 JSON-RPC 方法
export default {
  sendMethod(method, params) {
    return new Promise((resolve, reject) => {
      if (!client.connected) {
        reject('MQTT not connected')
        return
      }

      const msg = createJSONRPC(method, params)
      console.log('[FRONTEND] publish JSON-RPC:', msg)

      client.publish(
        PUBLISH_TOPIC,
        JSON.stringify(msg),
        { qos: 0 },
        (err) => {
          if (err) reject(err)
          else resolve({ result: 'sent' })
        }
      )
    })
  }
}
