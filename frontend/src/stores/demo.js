import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import api from '@/utils/api'

const DEMO_EXPIRES_KEY = 'demo_expires_at'

export const useDemoStore = defineStore('demo', () => {
  const isDemoDeployment = ref(false)
  const ttlMinutes = ref(45)
  const expiresAt = ref(null)
  const _ticker = ref(null)
  const secondsRemaining = ref(0)

  async function fetchConfig() {
    try {
      const res = await api.get('/demo/config')
      const data = res.data?.data ?? res.data
      isDemoDeployment.value = !!data.is_demo_deployment
      ttlMinutes.value = data.demo_ttl_minutes ?? 45
    } catch {
      // non-demo or network error — stay false
    }
    // Always try to resume countdown from localStorage (covers page refresh)
    resumeCountdown()
  }

  function resumeCountdown() {
    const stored = localStorage.getItem(DEMO_EXPIRES_KEY)
    if (!stored) return
    const expiry = new Date(stored)
    if (isNaN(expiry.getTime())) return
    _startTicker(expiry)
  }

  function _startTicker(expiry) {
    expiresAt.value = expiry
    if (_ticker.value) clearInterval(_ticker.value)
    const tick = () => {
      const diff = Math.max(0, Math.floor((expiresAt.value - Date.now()) / 1000))
      secondsRemaining.value = diff
    }
    tick()
    _ticker.value = setInterval(tick, 1000)
  }

  function stopCountdown() {
    if (_ticker.value) { clearInterval(_ticker.value); _ticker.value = null }
    expiresAt.value = null
    secondsRemaining.value = 0
    localStorage.removeItem(DEMO_EXPIRES_KEY)
  }

  const showBanner = computed(() => isDemoDeployment.value)

  const timeLabel = computed(() => {
    if (!expiresAt.value) return '--:--'
    const s = secondsRemaining.value
    if (s <= 0) return '00:00'
    const m = Math.floor(s / 60)
    const sec = s % 60
    return `${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`
  })

  return {
    isDemoDeployment,
    ttlMinutes,
    expiresAt,
    secondsRemaining,
    timeLabel,
    showBanner,
    fetchConfig,
    resumeCountdown,
    stopCountdown,
  }
})
