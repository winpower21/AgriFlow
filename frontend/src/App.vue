<script setup>
import { computed, ref, onMounted, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
import Navbar from '@/components/Navbar.vue'
import Sidebar from '@/components/Sidebar.vue'
import NotificationToast from '@/components/NotificationToast.vue'
import DemoBanner from '@/components/DemoBanner.vue'
import { useDemoStore } from '@/stores/demo'

const route = useRoute()
const sidebarExpanded = ref(false)
const mobileMenuExpanded = ref(false)
const demo = useDemoStore()

const isPublicLayout = computed(() => {
    return route.meta?.layout === 'public'
})

onMounted(() => {
    demo.fetchConfig()
})

watchEffect(() => {
    document.documentElement.style.setProperty(
        '--demo-banner-height',
        demo.showBanner ? '36px' : '0px'
    )
})
</script>

<template>
    <DemoBanner />
    <NotificationToast />
    <div class="app-root" :class="{ 'demo-offset': demo.showBanner }">
        <!-- Public layout: Navbar + full-width content -->
        <template v-if="isPublicLayout">
            <Navbar />
            <main class="public-content">
                <RouterView />
            </main>
        </template>

        <!-- App layout: Sidebar + offset content -->
        <template v-else>
            <Sidebar v-model:expanded="sidebarExpanded" v-model:mobileMenuExpanded="mobileMenuExpanded" />
            <main class="app-content" :class="{ 'sidebar-expanded': sidebarExpanded }">
                <RouterView />
            </main>
        </template>
    </div>
</template>

<style scoped>
.app-root {
    min-height: 100vh;
}

.demo-offset {
    padding-top: var(--demo-banner-height, 0px);
}

.public-content {
    padding-top: var(--navbar-height);
}

.app-content {
    padding: 24px 28px;
    min-height: 100vh;
    transition: margin-left var(--transition-smooth);
    margin-left: calc(var(--sidebar-collapsed) + 20px);
    margin-right: 12px;
}

.app-content.sidebar-expanded {
    margin-left: calc(var(--sidebar-expanded) + 20px);
}

@media (max-width: 767.98px) {
    .app-content {
        margin-left: 0;
        margin-right: 0;
        padding: 16px;
        padding-bottom: calc(var(--sidebar-bottom-height, 64px) + 16px);
    }

    .app-content.sidebar-expanded {
        margin-left: 0;
    }
}
</style>
