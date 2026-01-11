import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 9000, // 自定义端口，改为你需要的数值（如3000、9090等）
    open: true
  }
})
