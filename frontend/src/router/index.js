import { createRouter, createWebHistory } from 'vue-router'
import ArmControl from '../views/ArmControl.vue'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: ArmControl
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router
