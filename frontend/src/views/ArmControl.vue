<template>
    <div>
      <h2>机械臂控制</h2>
      <button @click="enableArm">使能</button>
      <button @click="disableArm">去使能</button>
      <p>{{ status }}</p>
    </div>
  </template>
  
  <script>
  import mqttService from '../services/mqttService'
  
  export default {
    data() {
      return { status: '' }
    },
    methods: {
      enableArm() {
        mqttService.sendMethod('arm_enable', { value: true })
          .then(() => { this.status = '已使能' })
          .catch(err => { this.status = '错误：' + err })
      },
      disableArm() {
      mqttService.sendMethod('arm_disable', { value: false })
        .then(() => { this.status = '已去使能' })
        .catch(err => { this.status = '错误：' + err })
      }
    }
  }
  </script>
  