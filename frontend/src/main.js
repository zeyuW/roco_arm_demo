import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { MQTTPlugin } from './plugins/mqtt'
import mqttClient from './plugins/mqtt'

const app = createApp(App)
app.use(router)
app.use(MQTTPlugin)

// 启动 MQTT 连接
// 默认连接到 localhost:9001，可通过环境变量 VITE_MQTT_SERVER 修改
mqttClient.connect().catch(err => {
  console.error('[Main] Failed to connect to MQTT:', err)
})

app.mount('#app')
