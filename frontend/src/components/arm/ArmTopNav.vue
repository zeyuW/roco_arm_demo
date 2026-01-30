<template>
  <header class="nav-bar">
    <div class="nav-group">
      <div class="nav-left">
        <div class="nav-title-top">ROBOT</div>
        <div class="nav-title-bottom">CONTROL</div>
      </div>
      <div class="divider"></div>
      <div class="nav-tabs" style="z-index: 1000; position: relative;">
        <button
          class="nav-btn"
          :class="{ active: currentTab === 'monitor' }"
          @click.stop="$emit('switchTab', 'monitor')"
        >
          监测
        </button>
        <button
          class="nav-btn"
          :class="{ active: currentTab === 'config' }"
          @click.stop="$emit('switchTab', 'config')"
        >
          配置
        </button>
      </div>
    </div>
    <div class="nav-right">
      <span class="console-link">控制台</span>
    </div>
  </header>
</template>

<script>
export default {
  name: 'ArmTopNav',
  props: {
    currentTab: {
      type: String,
      required: true,
    },
  },
  emits: ['switchTab'],
}
</script>

