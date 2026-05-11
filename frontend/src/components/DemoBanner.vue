<script setup>
import { useDemoStore } from '@/stores/demo'
const demo = useDemoStore()
</script>

<template>
  <div v-if="demo.showBanner" class="demo-banner">
    <span class="demo-label">DEMO MODE</span>
    <span class="demo-divider">|</span>
    <span class="demo-timer-label">SESSION TIME:</span>
    <span class="demo-timer" :class="{ 'demo-timer-urgent': demo.secondsRemaining <= 300 }">
      {{ demo.timeLabel }}
    </span>
  </div>
</template>

<style scoped>
.demo-banner {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 9999;
  height: 36px;
  background: var(--loam);
  color: var(--parchment);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.08em;
  border-bottom: 1px solid var(--loam-soft);
}

.demo-label {
  color: var(--harvest);
  letter-spacing: 0.12em;
}

.demo-divider {
  color: var(--loam-soft);
  font-weight: 300;
}

.demo-timer-label {
  color: #9a9c9a;
  font-weight: 500;
  letter-spacing: 0.06em;
}

.demo-timer {
  font-family: 'Courier New', Courier, monospace;
  font-size: 0.88rem;
  color: var(--parchment);
  min-width: 44px;
  text-align: center;
  transition: color 0.3s;
}

.demo-timer-urgent {
  color: var(--sienna);
}
</style>
