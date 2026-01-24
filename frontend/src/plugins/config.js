
// 默认配置
const DEFAULT_CONFIG = {
    HTTP_SERVER: import.meta.env.VITE_HTTP_SERVER || 'http://localhost:8000',
    // 使用 import.meta.env.VITE_MQTT_SERVER 如果存在，否则使用默认值
    // 注意：旧的 mqttService.js 使用 ws://localhost:9001
    MQTT_SERVER: import.meta.env.VITE_MQTT_SERVER || 'ws://localhost:9001',
}

// 全局配置对象
let CONFIG = { ...DEFAULT_CONFIG }

/**
 * 获取配置
 */
function getConfig() {
    return { ...CONFIG }
}

export { getConfig }
export default CONFIG
