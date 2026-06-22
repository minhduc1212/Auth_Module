<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { showNotification } from '../utils/notify'
import { Mail, Lock, User, UserPlus } from 'lucide-vue-next'

const router = useRouter()
const fullName = ref('')
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const loading = ref(false)

const handleRegister = async () => {
  if (!email.value || !password.value || !confirmPassword.value) {
    showNotification('Please fill in all required fields', 'error')
    return
  }
  
  if (password.value.length < 6) {
    showNotification('Password must be at least 6 characters', 'error')
    return
  }
  
  if (password.value !== confirmPassword.value) {
    showNotification('Passwords do not match', 'error')
    return
  }
  
  loading.value = true
  try {
    const res = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: email.value,
        password: password.value,
        full_name: fullName.value || null
      })
    })
    
    const data = await res.json()
    if (!res.ok) {
      throw new Error(data.detail || 'Registration failed')
    }
    
    showNotification('Account created successfully! You can now log in.', 'success')
    router.push('/login')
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
          Create account
        </h2>
        <p class="text-xs text-zinc-400">
          Get started with our unified authentication system
        </p>
      </div>

      <!-- Registration Form -->
      <form @submit.prevent="handleRegister" class="space-y-4">
        <!-- Full Name -->
        <div>
          <label class="block text-xs font-medium text-zinc-400 mb-1.5 uppercase tracking-wider">
            Full Name
          </label>
          <div class="relative">
            <User class="absolute left-3 top-2.5 h-4 w-4 text-zinc-500" />
            <input 
              v-model="fullName" 
              type="text" 
              placeholder="Alex Johnson"
              class="w-full bg-zinc-900 border border-zinc-800 focus:border-cyan-600 rounded-xl py-2 pl-10 pr-4 text-sm text-zinc-100 placeholder-zinc-500 outline-none transition-colors"
            />
          </div>
        </div>

        <!-- Email -->
        <div>
          <label class="block text-xs font-medium text-zinc-400 mb-1.5 uppercase tracking-wider">
            Email Address *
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

        <!-- Password -->
        <div>
          <label class="block text-xs font-medium text-zinc-400 mb-1.5 uppercase tracking-wider">
            Password *
          </label>
          <div class="relative">
            <Lock class="absolute left-3 top-2.5 h-4 w-4 text-zinc-500" />
            <input 
              v-model="password" 
              type="password" 
              placeholder="•••••••• (Min 6 chars)"
              required
              class="w-full bg-zinc-900 border border-zinc-800 focus:border-cyan-600 rounded-xl py-2 pl-10 pr-4 text-sm text-zinc-100 placeholder-zinc-500 outline-none transition-colors"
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
            <UserPlus class="h-4 w-4" />
            <span v-if="loading">Creating account...</span>
            <span v-else>Register Account</span>
          </button>
        </div>
      </form>

      <!-- Footer Link -->
      <div class="text-center mt-8 pt-4 border-t border-zinc-900">
        <p class="text-xs text-zinc-400">
          Already have an account? 
          <router-link 
            to="/login" 
            class="text-cyan-400 hover:text-cyan-300 font-semibold"
          >
            Sign in
          </router-link>
        </p>
      </div>
    </div>
  </div>
</template>
