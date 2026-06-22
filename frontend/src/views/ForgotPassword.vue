<script setup>
import { ref } from 'vue'
import { showNotification } from '../utils/notify'
import { Mail, Key, ArrowLeft, Terminal } from 'lucide-vue-next'

const email = ref('')
const loading = ref(false)
const success = ref(false)
const devBypassToken = ref('')

const handleForgotPassword = async () => {
  if (!email.value) {
    showNotification('Please enter your email address', 'error')
    return
  }
  
  loading.value = true
  devBypassToken.value = ''
  try {
    const res = await fetch('/api/auth/forgot-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.value })
    })
    
    const data = await res.json()
    if (!res.ok) {
      throw new Error(data.detail || 'Failed to submit password recovery')
    }
    
    success.value = true
    showNotification('Password recovery instructions generated.', 'success')
    
    // Capture the development token bypass from API
    if (data.dev_token_bypass) {
      devBypassToken.value = data.dev_token_bypass
    }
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
          Recover password
        </h2>
        <p class="text-xs text-zinc-400">
          Enter your email to receive recovery instructions
        </p>
      </div>

      <div v-if="success" class="space-y-6">
        <div class="bg-cyan-950/30 border border-cyan-800/40 rounded-xl p-4 text-center">
          <Mail class="h-8 w-8 text-cyan-400 mx-auto mb-2" />
          <p class="text-sm font-semibold text-zinc-100 mb-1">
            Recovery Email Simulated
          </p>
          <p class="text-xs text-zinc-400">
            A password reset link was generated. In a production environment, this is dispatched to your mailbox.
          </p>
        </div>

        <!-- Dev Bypass Helper UI -->
        <div v-if="devBypassToken" class="bg-zinc-900 border border-zinc-800 rounded-xl p-4 space-y-3">
          <div class="flex items-center gap-2 text-xs font-semibold text-zinc-300 font-mono">
            <Terminal class="h-4 w-4 text-cyan-400" />
            <span>LOCAL DEV BYPASS LOGGER</span>
          </div>
          <p class="text-[11px] text-zinc-400">
            Since this is a local module, you can click below to reset the password immediately using the generated token:
          </p>
          <router-link 
            :to="`/reset-password?token=${devBypassToken}`"
            class="block text-center w-full bg-cyan-950/60 border border-cyan-800 text-cyan-400 hover:bg-cyan-950 text-xs font-semibold py-2 rounded-lg transition-colors"
          >
            Reset Password with Dev Token
          </router-link>
        </div>

        <!-- Return to Login -->
        <router-link 
          to="/login"
          class="w-full bg-zinc-900 hover:bg-zinc-850 border border-zinc-800 text-zinc-200 text-sm font-semibold py-2 rounded-xl active:scale-[0.98] transition-transform duration-100 flex items-center justify-center gap-2 cursor-pointer"
        >
          <ArrowLeft class="h-4 w-4" />
          <span>Back to sign in</span>
        </router-link>
      </div>

      <!-- Forgot Password Form -->
      <form v-else @submit.prevent="handleForgotPassword" class="space-y-4">
        <div>
          <label class="block text-xs font-medium text-zinc-400 mb-1.5 uppercase tracking-wider">
            Email Address
          </label>
          <div class="relative">
            <Mail class="absolute left-3 top-2.5 h-4 w-4 text-zinc-500" />
            <input 
              v-model="email" 
              type="email" 
              placeholder="name@example.com"
              required
              class="w-full bg-zinc-900 border border-zinc-800 focus:border-cyan-600 rounded-xl py-2 pl-10 pr-4 text-sm text-zinc-100 placeholder-zinc-500 outline-none transition-colors"
            />
          </div>
        </div>

        <!-- Action Button -->
        <div class="pt-4">
          <button 
            type="submit" 
            :disabled="loading"
            class="w-full bg-zinc-100 hover:bg-white text-zinc-950 text-sm font-semibold py-2 rounded-xl active:scale-[0.98] transition-transform duration-100 flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <Key class="h-4 w-4" />
            <span v-if="loading">Processing...</span>
            <span v-else>Generate Reset Token</span>
          </button>
        </div>
      </form>

      <!-- Return Link -->
      <div v-if="!success" class="text-center mt-8 pt-4 border-t border-zinc-900">
        <router-link 
          to="/login" 
          class="text-xs text-cyan-400 hover:text-cyan-300 font-semibold flex items-center justify-center gap-1.5"
        >
          <ArrowLeft class="h-3.5 w-3.5" />
          <span>Return to login</span>
        </router-link>
      </div>
    </div>
  </div>
</template>
