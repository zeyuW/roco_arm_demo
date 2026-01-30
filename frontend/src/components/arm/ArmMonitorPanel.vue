<template>
  <div class="tab-content">
    <div class="action-section">
      <div class="status-indicator">
        <span class="status-dot" :class="{ active: robotEnabled }"></span>
        <span class="status-text">{{ robotEnabled ? '已使能' : '未使能' }}</span>
      </div>
      <div class="action-buttons">
        <button class="action-btn success" @click="onEnable" v-if="!robotEnabled">使能</button>
        <button class="action-btn warning" @click="onDisable" v-else>去使能</button>
        <button class="action-btn danger" @click="onEmergencyStop">急停</button>
      </div>
    </div>

    <div class="joint-item" v-for="(joint, index) in joints" :key="index">
      <span class="joint-name">{{ joint.name }}</span>
      <input
        type="number"
        class="joint-input"
        v-model.number="joint.target"
        step="0.001"
        @change="onInputChange(index)"
        @keydown.enter="$event.target.blur()"
      />

      <span class="joint-actual">A: {{ formatActual(joint.actual) }}</span>

      <button class="ctrl-btn minus" @click="onAdjustJoint(index, -stepSize)">
        -
      </button>

      <div class="slider-container">
        <span class="range-text">{{ joint.name }}: {{ joint.min }}~{{ joint.max }}</span>
        <input
          type="range"
          class="joint-slider"
          :min="joint.min"
          :max="joint.max"
          step="0.1"
          :value="joint.target"
          @input="onSliderInput(index, $event)"
        />
      </div>

      <button class="ctrl-btn plus" @click="onAdjustJoint(index, stepSize)">
        +
      </button>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ArmMonitorPanel',
  props: {
    joints: {
      type: Array,
      required: true,
    },
    stepSize: {
      type: Number,
      required: true,
    },
    robotEnabled: {
      type: Boolean,
      required: true,
    },
    formatActual: {
      type: Function,
      required: true,
    },
    onEnable: {
      type: Function,
      required: true,
    },
    onDisable: {
      type: Function,
      required: true,
    },
    onEmergencyStop: {
      type: Function,
      required: true,
    },
    onInputChange: {
      type: Function,
      required: true,
    },
    onSliderInput: {
      type: Function,
      required: true,
    },
    onAdjustJoint: {
      type: Function,
      required: true,
    },
  },
}
</script>

