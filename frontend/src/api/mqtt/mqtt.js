import mqtt from 'mqtt'
import { v4 as uuidv4 } from 'uuid'
import { getConfig } from '../../utils/config'

// V2.0 协议定义的主题
const COMMAND_TOPIC = 'roco_arm/rpc/request'
const RESPONSE_TOPIC = 'roco_arm/rpc/response'
// const LOG_TOPIC = 'roco_arm/log' // 暂未定义，预留

/**
 * MQTT通信插件
 * 适配 roco_arm_demo 项目 V3.0 协议
 */

class MQTTClient {
  constructor() {
    this.client = null
    this.isConnected = false
    this.subscriptions = new Map()
    this.pendingCommands = new Map()
    this.eventCallbacks = new Map()
    this.connectionCallbacks = new Map()
    this.autoReconnect = true
    this.reconnectAttempts = 0
    this.maxReconnectAttempts = 10
  }

  async connect(options = {}) {
    const {
      username = '',
      password = '',
      clientId = `mqtt_${uuidv4()}`
    } = options

    return new Promise((resolve, reject) => {
      const config = getConfig()
      const brokerUrl = config.MQTT_SERVER
      
      console.log(`[MQTT] 正在连接到 ${brokerUrl}...`)

      this.client = mqtt.connect(brokerUrl, {
        clientId,
        username,
        password,
        clean: true,
        reconnectPeriod: 5000,
        connectTimeout: 30 * 1000,
        keepalive: 60
      })

      this.client.on('connect', () => {
        console.log(`[MQTT] 已连接到 ${brokerUrl}`)
        this.isConnected = true
        this.reconnectAttempts = 0
        
        this.autoSubscribe()
        this.triggerConnectionCallbacks('connected')
        resolve()
      })

      this.client.on('error', (error) => {
        console.error('[MQTT] 连接错误:', error)
        this.isConnected = false
        this.triggerConnectionCallbacks('error', error)
        reject(error)
      })

      this.client.on('disconnect', () => {
        console.log('[MQTT] 连接断开')
        this.isConnected = false
        this.triggerConnectionCallbacks('disconnected')
        if (this.autoReconnect && this.reconnectAttempts < this.maxReconnectAttempts) {
          this.scheduleReconnect()
        }
      })

      this.client.on('reconnect', () => {
        console.log('[MQTT] 重新连接中...')
        this.reconnectAttempts++
        this.triggerConnectionCallbacks('reconnecting')
      })

      this.client.on('message', (topic, message) => {
        this.handleMessage(topic, message)
      })
    })
  }

  autoSubscribe() {
    const coreTopics = [RESPONSE_TOPIC]
    
    coreTopics.forEach(topic => {
      this.client.subscribe(topic, { qos: 1 }, (error) => {
        if (error) {
          console.error(`[MQTT] 自动订阅失败: ${topic}`, error)
        } else {
          console.log(`[MQTT] 已自动订阅: ${topic}`)
        }
      })
    })

    this.subscriptions.forEach((value, topic) => {
      if (coreTopics.includes(topic)) return
      this.client.subscribe(topic, { qos: value?.options?.qos ?? 0 }, (error) => {
        if (error) {
          console.error(`[MQTT] 重新订阅失败: ${topic}`, error)
        } else {
          console.log(`[MQTT] 已重新订阅: ${topic}`)
        }
      })
    })

    this.eventCallbacks.forEach((_callbacks, topic) => {
      if (!topic) return
      if (coreTopics.includes(topic)) return
      if (this.subscriptions.has(topic)) return
      this.client.subscribe(topic, { qos: 0 }, (error) => {
        if (error) {
          console.error(`[MQTT] 事件主题订阅失败: ${topic}`, error)
        } else {
          console.log(`[MQTT] 已订阅事件主题: ${topic}`)
          this.subscriptions.set(topic, { options: { qos: 0 } })
        }
      })
    })
  }

  scheduleReconnect() {
    const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000)
    console.log(`[MQTT] 计划在 ${delay}ms 后重连 (尝试 ${this.reconnectAttempts}/${this.maxReconnectAttempts})`)
    setTimeout(() => {
      if (this.client && !this.isConnected) {
        this.client.reconnect()
      }
    }, delay)
  }

  disconnect() {
    this.autoReconnect = false
    if (this.client) {
      this.client.end(true)
      this.isConnected = false
      console.log('[MQTT] 已断开连接')
      this.triggerConnectionCallbacks('disconnected')
    }
  }

  subscribe(topic, callback, options = { qos: 0 }) {
    if (!this.client) {
      console.warn('[MQTT] 客户端未初始化，无法订阅')
      return
    }

    this.client.subscribe(topic, options, (error) => {
      if (error) {
        console.error(`[MQTT] 订阅失败: ${topic}`, error)
      } else {
        console.log(`[MQTT] 已订阅: ${topic}`)
        this.subscriptions.set(topic, { callback, options })
      }
    })
  }

  unsubscribe(topic) {
    if (!this.client) return

    this.client.unsubscribe(topic, (error) => {
      if (error) {
        console.error(`[MQTT] 取消订阅失败: ${topic}`, error)
      } else {
        console.log(`[MQTT] 已取消订阅: ${topic}`)
        this.subscriptions.delete(topic)
        this.eventCallbacks.delete(topic)
      }
    })
  }

  publish(topic, message, options = { qos: 0, retain: false }) {
    if (!this.client || !this.isConnected) {
      console.warn('[MQTT] 客户端未连接，无法发布')
      return false
    }

    const payload = typeof message === 'string' ? message : JSON.stringify(message)
    
    this.client.publish(topic, payload, options, (error) => {
      if (error) {
        console.error(`[MQTT] 发布失败: ${topic}`, error)
      }
    })
    
    return true
  }

  sendCommand(method, params = {}, timeout = 5000) {
    if (!this.client || !this.isConnected) {
      return Promise.reject(new Error('MQTT client not connected'))
    }

    const requestId = uuidv4()
    const command = {
      jsonrpc: '2.0',
      method,
      params,
      id: requestId
    }

    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pendingCommands.delete(requestId)
        reject(new Error(`Command timeout: ${method}`))
      }, timeout)

      this.pendingCommands.set(requestId, {
        resolve: (result) => {
          clearTimeout(timer)
          resolve(result)
        },
        reject: (error) => {
          clearTimeout(timer)
          reject(error)
        }
      })

      const success = this.publish(COMMAND_TOPIC, command, { qos: 1 })
      if (!success) {
        clearTimeout(timer)
        this.pendingCommands.delete(requestId)
        reject(new Error('Failed to publish command'))
      }
    })
  }

  command(method, params = {}, timeout = 5000) {
    return this.sendCommand(method, params, timeout)
  }

  handleMessage(topic, messageBuffer) {
    const message = messageBuffer.toString()
    let payload = message
    try {
      payload = JSON.parse(message)
    } catch (_e) {
      payload = message
    }

    if (topic === RESPONSE_TOPIC) {
      try {
        const response = JSON.parse(message)
        const requestId = response.id
        
        if (this.pendingCommands.has(requestId)) {
          const pending = this.pendingCommands.get(requestId)
          this.pendingCommands.delete(requestId)
          
          if (response.error) {
            pending.reject(response.error)
          } else {
            pending.resolve(response.result)
          }
        }
      } catch (error) {
        console.error('[MQTT] 解析响应失败:', error)
      }
      return
    }

    if (this.eventCallbacks.has(topic)) {
      const callbacks = this.eventCallbacks.get(topic)
      callbacks.forEach(callback => {
        try {
          callback(payload)
        } catch (error) {
          console.error(`[MQTT] 事件回调执行失败: ${topic}`, error)
        }
      })
      return
    }

    if (this.subscriptions.has(topic)) {
      const { callback } = this.subscriptions.get(topic)
      if (callback) {
        callback(payload)
      }
    }
  }

  onEvent(topic, callback) {
    const key = topic
    if (!this.eventCallbacks.has(key)) {
      this.eventCallbacks.set(key, [])
    }
    this.eventCallbacks.get(key).push(callback)

    if (this.client && this.isConnected && !this.subscriptions.has(key)) {
      this.client.subscribe(key, { qos: 0 }, (error) => {
        if (error) {
          console.error(`[MQTT] 事件主题订阅失败: ${key}`, error)
        } else {
          console.log(`[MQTT] 已订阅事件主题: ${key}`)
          this.subscriptions.set(key, { options: { qos: 0 } })
        }
      })
    }
  }

  offEvent(topic, callback) {
    const key = topic
    if (this.eventCallbacks.has(key)) {
      const callbacks = this.eventCallbacks.get(key)
      const filtered = callbacks.filter(cb => cb !== callback)
      this.eventCallbacks.set(key, filtered)
    }
  }

  onConnectionStatus(id, callback) {
    this.connectionCallbacks.set(id, callback)
  }

  offConnectionStatus(id) {
    this.connectionCallbacks.delete(id)
  }

  getConnectionStatus() {
    return this.isConnected
  }
}

const mqttClient = new MQTTClient()

export const MQTTPlugin = {
  install(app) {
    app.provide('$mqtt', mqttClient)
    app.config.globalProperties.$mqtt = mqttClient
    if (typeof window !== 'undefined') {
      window.$mqtt = mqttClient
    }
  }
}

export default mqttClient
