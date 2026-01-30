import '../../styles/global.css'

import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import mqttClient, { MQTTPlugin } from '../api/mqtt/mqtt'

const app = createApp(App)
app.use(router)
app.use(MQTTPlugin)

mqttClient.connect().catch(err => {
  console.error('[Main] Failed to connect to MQTT:', err)
})

app.mount('#app')

