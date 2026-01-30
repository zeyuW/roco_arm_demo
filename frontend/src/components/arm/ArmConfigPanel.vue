<template>
  <div class="tab-content config-tab">
    <div class="config-group">
      <div class="config-title">运动参数</div>

      <div class="config-item">
        <label>全局速度 ({{ globalSpeed }}%)</label>
        <input
          type="range"
          :value="globalSpeed"
          min="1"
          max="100"
          class="config-slider"
          @input="$emit('update:globalSpeed', Number($event.target.value))"
        >
      </div>

      <div class="config-item">
        <label>步进幅度 ({{ stepSize }}°)</label>
        <div class="step-options">
          <button class="step-btn" :class="{ active: stepSize === 1 }" @click="$emit('update:stepSize', 1)">1°</button>
          <button class="step-btn" :class="{ active: stepSize === 5 }" @click="$emit('update:stepSize', 5)">5°</button>
          <button class="step-btn" :class="{ active: stepSize === 10 }" @click="$emit('update:stepSize', 10)">10°</button>
        </div>
      </div>
    </div>

    <div class="config-group">
      <div class="config-title">显示设置</div>
      <div class="config-item-row">
        <label>显示坐标轴</label>
        <input type="checkbox" checked @change="$emit('toggleAxesHelper')">
      </div>
      <div class="config-item-row">
        <label>显示网格</label>
        <input type="checkbox" checked @change="$emit('toggleGridHelper')">
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ArmConfigPanel',
  props: {
    globalSpeed: {
      type: Number,
      required: true,
    },
    stepSize: {
      type: Number,
      required: true,
    },
  },
  emits: ['update:globalSpeed', 'update:stepSize', 'toggleAxesHelper', 'toggleGridHelper'],
}
</script>

