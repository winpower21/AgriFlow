import { ref, computed } from "vue";
import { defineStore } from "pinia";
import api from "@/utils/api";
import { useDemoStore } from "@/stores/demo";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

const DEMO_EXPIRES_KEY = "demo_expires_at";

function persistDemoExpiry(isoString) {
  // Only store once — never overwrite so timer survives login/logout cycles
  if (isoString && !localStorage.getItem(DEMO_EXPIRES_KEY)) {
    localStorage.setItem(DEMO_EXPIRES_KEY, isoString);
  }
}

export const useAuthStore = defineStore("auth", () => {
  const token = ref(localStorage.getItem("token") || null);
  const user = ref(JSON.parse(localStorage.getItem("user") || null));
  const userRoles = ref(JSON.parse(localStorage.getItem("userRoles") || null));

  function isTokenExpired() {
    if (!token.value) return true;
    try {
      const payload = JSON.parse(atob(token.value.split(".")[1]));
      return Date.now() >= payload.exp * 1000;
    } catch {
      return true;
    }
  }

  const isAuthenticated = computed(() => !!token.value && !isTokenExpired());
  const name = computed(() => user.value?.full_name || user.value?.email || "");

  function setAuth(tokenValue, userData) {
    token.value = tokenValue;
    user.value = userData;
    userRoles.value = Array.isArray(userData.role) ? userData.role : [userData.role];
    localStorage.setItem("token", tokenValue);
    localStorage.setItem("user", JSON.stringify(userData));
    localStorage.setItem("userRoles", JSON.stringify(userRoles.value));
  }

  function logout() {
    token.value = null;
    user.value = null;
    userRoles.value = null;
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    localStorage.removeItem("userRoles");
    // Keep demo_expires_at — timer must survive logout/login
    const demo = useDemoStore();
    demo.resumeCountdown();
  }

  async function login(email, password) {
    const formData = new URLSearchParams();
    formData.append("username", email);
    formData.append("password", password);

    const res = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: formData,
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || "Login failed");
    }

    const data = await res.json();
    setAuth(data.access_token, data.user);

    // Persist operation expiry once (never overwrites existing value)
    persistDemoExpiry(data.user?.operation_expires_at);
    const demo = useDemoStore();
    demo.resumeCountdown();

    return data;
  }

  async function register(payload) {
    const demo = useDemoStore();
    const endpoint = demo.isDemoDeployment ? "/demo/register" : "/users/register";
    const res = await api.post(endpoint, payload);
    return res.data;
  }

  async function joinOperation(payload) {
    const res = await api.post("/users/join", payload);
    return res.data;
  }

  return {
    token,
    user,
    userRoles,
    isAuthenticated,
    isTokenExpired,
    name,
    login,
    register,
    joinOperation,
    logout,
    setAuth,
  };
});
