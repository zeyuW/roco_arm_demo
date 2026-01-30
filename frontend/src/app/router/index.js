import { createRouter, createWebHistory } from 'vue-router'
import ArmControlPage from '../../pages/ArmControlPage.vue'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: ArmControlPage,
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router

