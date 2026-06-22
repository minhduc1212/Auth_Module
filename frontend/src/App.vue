<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { authStore } from './store/auth'
import { notification } from './utils/notify'
import { LogOut, Shield, User, AlertCircle, CheckCircle } from 'lucide-vue-next'

const router = useRouter()

const isLoggedIn = computed(() => !!authStore.token)
const user = computed(() => authStore.user)

const handleLogout = () => {
  authStore.logout()
  router.push('/login')
}
</script>

<template>
  <div class="min-h-screen flex flex-col font-sans text-zinc-100 bg-[#09090b]">
    <!-- Navbar (Only shown when logged in) -->
    <header 
      v-if="isLoggedIn && user" 
      class="h-16 border-b border-zinc-800/80 bg-zinc-950/60 backdrop-blur-md sticky top-0 z-40 px-4 md:px-8 flex items-center justify-between"
    >
      <div class="flex items-center gap-3">
        <div class="h-8 w-8 rounded-lg bg-gradient-to-tr from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
          <Shield class="h-4 w-4 text-white" />
        </div>
        <span class="font-semibold text-zinc-100 tracking-tight">AuthModule</span>
        <span 
          v-if="user.role === 'admin'" 
          class="text-[10px] uppercase font-mono tracking-widest bg-cyan-950/80 text-cyan-400 border border-cyan-800 px-2 py-0.5 rounded"
        >
          Admin
        </span>
      </div>

      <nav class="flex items-center gap-6">
        <div class="hidden md:flex items-center gap-2 text-zinc-400 text-sm">
          <User class="h-4 w-4" />
          <span>{{ user.full_name || user.email }}</span>
        </div>
        
        <button 
          @click="handleLogout" 
          class="flex items-center gap-2 text-xs font-medium text-zinc-400 hover:text-zinc-100 transition-colors bg-zinc-900 border border-zinc-850 hover:border-zinc-700 px-3 py-1.5 rounded-lg active:scale-95 duration-150"
        >
          <LogOut class="h-3.5 w-3.5" />
          <span>Sign Out</span>
        </button>
      </nav>
    </header>

    <!-- Main Content Area -->
    <main class="flex-1 flex flex-col items-center justify-center p-4 md:p-8">
      <router-view v-slot="{ Component }">
        <transition 
          name="fade" 
          mode="out-in"
        >
          <component :is="Component" />
        </transition>
      </router-view>
    </main>

    <!-- Toast Notification Banner -->
    <transition name="toast">
      <div 
        v-if="notification" 
        class="fixed bottom-6 right-6 z-50 flex items-center gap-3 px-4 py-3 rounded-xl border shadow-xl backdrop-blur-md max-w-sm"
        :class="{
          'bg-zinc-950/90 border-cyan-800/80 text-cyan-400': notification.type === 'success',
          'bg-zinc-950/90 border-rose-900/85 text-rose-400': notification.type === 'error',
          'bg-zinc-950/90 border-zinc-800 text-zinc-400': notification.type === 'info'
        }"
      >
        <CheckCircle v-if="notification.type === 'success'" class="h-5 w-5 shrink-0" />
        <AlertCircle v-else class="h-5 w-5 shrink-0" />
        <p class="text-sm font-medium leading-tight text-zinc-200">
          {{ notification.message }}
        </p>
      </div>
    </transition>
  </div>
</template>

<style>
/* Transition Animations */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s cubic-bezier(0.16, 1, 0.3, 1), transform 0.2s cubic-bezier(0.16, 1, 0.3, 1);
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(4px);
}

/* Toast Transitions */
.toast-enter-active {
  transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
}
.toast-leave-active {
  transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
}
.toast-enter-from {
  opacity: 0;
  transform: translateY(12px) scale(0.95);
}
.toast-leave-to {
  opacity: 0;
  transform: translateY(12px) scale(0.95);
}
</style>
