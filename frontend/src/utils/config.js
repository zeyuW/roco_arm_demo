const DEFAULT_CONFIG = {
  HTTP_SERVER: import.meta.env.VITE_HTTP_SERVER || 'http://localhost:8000',
  MQTT_SERVER: import.meta.env.VITE_MQTT_SERVER || 'ws://localhost:9001',
}

let CONFIG = { ...DEFAULT_CONFIG }

function getConfig() {
  return { ...CONFIG }
}

export { getConfig }
export default CONFIG

