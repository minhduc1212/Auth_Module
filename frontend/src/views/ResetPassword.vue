<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showNotification } from '../utils/notify'
import { Lock, Check, ShieldCheck } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const token = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const loading = ref(false)
const success = ref(false)

onMounted(() => {
  if (route.query.token) {
    token.value = route.query.token
  } else {
    showNotification('No password reset token was provided in the link', 'error')
  }
})

const handleResetPassword = async () => {
  if (!token.value) {
    showNotification('Reset token is missing', 'error')
    return
  }
  
  if (!newPassword.value || !confirmPassword.value) {
    showNotification('Please fill in all fields', 'error')
    return
  }
  
  if (newPassword.value.length < 6) {
    showNotification('Password must be at least 6 characters', 'error')
    return
  }
  
  if (newPassword.value !== confirmPassword.value) {
    showNotification('Passwords do not match', 'error')
    return
  }
  
  loading.value = true
  try {
    const res = await fetch('/api/auth/reset-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        token: token.value,
        new_password: newPassword.value
      })
    })
    
    const data = await res.json()
    if (!res.ok) {
      throw new Error(data.detail || 'Reset password failed')
    }
    
    success.value = true
    showNotification('Password updated successfully!', 'success')
    setTimeout(() => {
      router.push('/login')
    }, 3000)
  } catch (err) {
    showNotification(err.message, 'error')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="w-full max-w-md animate-fade-in">
    <!-- Card Container -->
    <div class="bg-zinc-950/80 border border-zinc-800/80 rounded-2xl p-6 md:p-8 shadow-2xl backdrop-blur-md">
      <!-- Header -->
      <div class="text-center mb-8">
        <h2 class="text-2xl md:text-3xl font-bold tracking-tight text-zinc-100 mb-1">
          Reset password
        </h2>
        <p class="text-xs text-zinc-400">
          Enter and confirm your new password below
        </p>
      </div>

      <div v-if="success" class="space-y-6 text-center">
        <div class="bg-cyan-950/30 border border-cyan-800/40 rounded-xl p-6">
          <ShieldCheck class="h-12 w-12 text-cyan-400 mx-auto mb-3" />
          <p class="text-sm font-semibold text-zinc-100 mb-1.5">
            Password Updated!
          </p>
          <p class="text-xs text-zinc-400">
            Your credentials have been updated securely. Redirecting you back to the sign in page...
          </p>
        </div>
      </div>

      <!-- Password Reset Form -->
      <form v-else @submit.prevent="handleResetPassword" class="space-y-4">
        <!-- Token Check Alert if missing -->
        <div v-if="!token" class="bg-rose-950/20 border border-rose-900/40 text-rose-400 rounded-xl p-3 text-xs">
          Warning: Reset token is not found in the URL. Ensure you have copied the correct URL parameter <code class="bg-rose-950 border border-rose-800 text-[10px]">?token=...</code>.
        </div>

        <!-- New Password -->
        <div>
          <label class="block text-xs font-medium text-zinc-400 mb-1.5 uppercase tracking-wider">
            New Password *
          </label>
          <div class="relative">
            <Lock class="absolute left-3 top-2.5 h-4 w-4 text-zinc-500" />
            <input 
              v-model="newPassword" 
              type="password" 
              placeholder="•••••••• (Min 6 chars)"
              required
              :disabled="!token"
              class="w-full bg-zinc-900 border border-zinc-800 focus:border-cyan-600 rounded-xl py-2 pl-10 pr-4 text-sm text-zinc-100 placeholder-zinc-500 outline-none transition-colors disabled:opacity-50"
            />
          </div>
        </div>

        <!-- Confirm Password -->
        <div>
          <label class="block text-xs font-medium text-zinc-400 mb-1.5 uppercase tracking-wider">
            Confirm Password *
          </label>
          <div class="relative">
            <Lock class="absolute left-3 top-2.5 h-4 w-4 text-zinc-500" />
            <input 
              v-model="confirmPassword" 
              type="password" 
              placeholder="••••••••"
              required
              :disabled="!token"
              class="w-full bg-zinc-900 border border-zinc-800 focus:border-cyan-600 rounded-xl py-2 pl-10 pr-4 text-sm text-zinc-100 placeholder-zinc-500 outline-none transition-colors disabled:opacity-50"
            />
          </div>
        </div>

        <!-- Action Button -->
        <div class="pt-4">
          <button 
            type="submit" 
            :disabled="loading || !token"
            class="w-full bg-zinc-100 hover:bg-white text-zinc-950 text-sm font-semibold py-2 rounded-xl active:scale-[0.98] transition-transform duration-100 flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Check class="h-4 w-4" />
            <span v-if="loading">Saving password...</span>
            <span v-else>Update Password</span>
          </button>
        </div>
      </form>
    </div>
  </div>
</template>
