import mqtt from 'mqtt'
import { v4 as uuidv4 } from 'uuid'
import { getConfig } from './config'

// V2.0 协议定义的主题
const COMMAND_TOPIC = 'roco_arm/rpc/request'
const RESPONSE_TOPIC = 'roco_arm/rpc/response'
const EVENT_TOPIC = 'roco_arm/event'
// const LOG_TOPIC = 'roco_arm/log' // 暂未定义，预留

/**
 * MQTT通信插件
 * 适配 roco_arm_demo 项目 V2.0 协议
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
    const coreTopics = [RESPONSE_TOPIC, EVENT_TOPIC]
    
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
      if (!topic || topic === EVENT_TOPIC || topic === '/event') return
      if (coreTopics.includes(topic)) return
      if (this.subscriptions.has(topic)) return
      this.client.subscribe(topic, { qos: 0 }, (error) => {
        if (error) {
          console.error(`[MQTT] 事件主题订阅失败: ${topic}`, error)
        } else {
          console.log(`[MQTT] 已订阅事件主题: ${topic}`)
        }
      })
    })
  }

  triggerConnectionCallbacks(status, data = null) {
    this.connectionCallbacks.forEach((callback) => {
      try {
        callback(status, data)
      } catch (error) {
        console.error('[MQTT] 连接状态回调错误:', error)
      }
    })
  }

  scheduleReconnect() {
    const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000)
    console.log(`[MQTT] ${delay}ms后尝试重连 (第${this.reconnectAttempts + 1}次)`)
    setTimeout(() => {
      if (!this.isConnected && this.autoReconnect) {
        this.connect().catch(error => console.error('[MQTT] 重连失败:', error))
      }
    }, delay)
  }

  disconnect() {
    if (this.client && this.isConnected) {
      this.client.end()
      this.isConnected = false
      console.log('[MQTT] 已断开连接')
    }
  }

  handleMessage(topic, message) {
    try {
      const messageStr = message.toString()
      const data = JSON.parse(messageStr)

      // console.log(`[MQTT] 收到消息 - 主题: ${topic}`, data)

      if (topic === RESPONSE_TOPIC) {
        this.handleResponseMessage(data)
        return
      }

      if (topic === EVENT_TOPIC) {
        this.handleEventMessage(topic, data)
      }

      if (this.eventCallbacks.has(topic)) {
        this.eventCallbacks.get(topic).forEach(callback => {
          if (callback) {
            try {
              callback(data)
            } catch (error) {
              console.error('[MQTT] 事件回调错误:', error)
            }
          }
        })
      }

      if (this.subscriptions.has(topic)) {
        const { callback } = this.subscriptions.get(topic)
        if (callback) {
          try {
            callback(data, topic)
          } catch (error) {
            console.error('[MQTT] 订阅回调错误:', error)
          }
        }
      }
    } catch (error) {
      console.error('[MQTT] 消息解析错误:', error)
    }
  }


  handleEventMessage(topic, data) {
    // 触发注册的事件回调
    // 这里假设注册时使用 topic 或 '/event' (别名)
    const dispatchTopics = [topic, '/event']
    
    dispatchTopics.forEach(t => {
      if (this.eventCallbacks.has(t)) {
        this.eventCallbacks.get(t).forEach(callback => {
          if (callback) {
            try {
              callback(data)
            } catch (error) {
              console.error('[MQTT] 事件回调错误:', error)
            }
          }
        })
      }
    })
  }

  handleResponseMessage(data) {
    // JSON-RPC 2.0 响应处理
    if (data.id && this.pendingCommands.has(data.id)) {
      const { resolve, reject } = this.pendingCommands.get(data.id)
      this.pendingCommands.delete(data.id)
      
      if (data.error) {
        reject(new Error(data.error.message || '命令执行失败'))
      } else {
        // JSON-RPC 成功响应通常在 result 字段中
        resolve(data.result)
      }
    }
  }

  /**
   * 发送 JSON-RPC 2.0 命令
   */
  async command(method, params = {}, options = { timeout: 30000 }) {
    if (!this.isConnected) {
      throw new Error('MQTT客户端未连接')
    }

    const { timeout } = options

    return new Promise((resolve, reject) => {
      const id = uuidv4()
      const message = {
        jsonrpc: '2.0',
        method,
        params,
        id
      }

      this.pendingCommands.set(id, { resolve, reject })

      // 默认发布到指令主题
      const publishTopic = options.topic || COMMAND_TOPIC

      this.client.publish(publishTopic, JSON.stringify(message), { qos: 1 }, (error) => {
        if (error) {
          this.pendingCommands.delete(id)
          reject(error)
          return
        }
        console.log(`[MQTT] 发送命令 (${method}):`, message)
      })

      setTimeout(() => {
        if (this.pendingCommands.has(id)) {
          this.pendingCommands.delete(id)
          reject(new Error(`命令执行超时 (${method})`))
        }
      }, timeout)
    })
  }

  publish(topic, data, options = {}) {
    if (!this.isConnected) {
      throw new Error('MQTT客户端未连接')
    }
    this.client.publish(topic, JSON.stringify(data), {
      qos: options.qos || 0,
      retain: options.retain || false
    })
  }

  subscribe(topic, callback, options = {}) {
    if (!this.isConnected) {
      throw new Error('MQTT客户端未连接')
    }
    this.client.subscribe(topic, { qos: options.qos || 0 }, (error) => {
      if (error) {
        console.error(`[MQTT] 订阅失败: ${topic}`, error)
        throw error
      }
      console.log(`[MQTT] 已订阅: ${topic}`)
    })
    this.subscriptions.set(topic, { callback, options })
  }

  unsubscribe(topic) {
    if (!this.isConnected) {
      throw new Error('MQTT客户端未连接')
    }
    this.client.unsubscribe(topic)
    this.subscriptions.delete(topic)
  }

  /**
   * 注册事件监听
   * @param {string} topic - 主题或别名 (如 '/event')
   * @param {Function} callback 
   */
  onEvent(topic, callback) {
    // 如果用户订阅的是通用别名，映射到实际主题
    const key = topic === '/event' ? EVENT_TOPIC : topic
    if (!this.eventCallbacks.has(key)) {
      this.eventCallbacks.set(key, [])
    }
    this.eventCallbacks.get(key).push(callback)

    if (this.isConnected && key && key !== EVENT_TOPIC && key !== '/event' && key !== RESPONSE_TOPIC) {
      if (!this.subscriptions.has(key)) {
        this.client.subscribe(key, { qos: 0 }, (error) => {
          if (error) {
            console.error(`[MQTT] 事件主题订阅失败: ${key}`, error)
          } else {
            console.log(`[MQTT] 已订阅事件主题: ${key}`)
          }
        })
      }
    }
  }

  offEvent(topic, callback) {
    const key = topic === '/event' ? EVENT_TOPIC : topic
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
