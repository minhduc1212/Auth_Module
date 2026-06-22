<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { authStore } from '../store/auth'
import { showNotification } from '../utils/notify'
import { 
  prepareAuthenticationOptions, 
  serializeAuthenticationCredential 
} from '../utils/webauthn'
import { Key, Lock, Mail, Fingerprint, Chrome, Github, ShieldAlert } from 'lucide-vue-next'

const router = useRouter()
const email = ref('')
const password = ref('')
const loading = ref(false)
const passkeyLoading = ref(false)

const handleLogin = async () => {
  if (!email.value || !password.value) {
    showNotification('Please fill in all fields', 'error')
    return
  }
  
  loading.value = true
  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.value, password: password.value })
    })
    
    const data = await res.json()
    if (!res.ok) {
      throw new Error(data.detail || 'Login failed')
    }
    
    authStore.setToken(data.access_token)
    authStore.setUser(data.user)
    showNotification('Sign in successful!', 'success')
    router.push('/dashboard')
  } catch (err) {
    showNotification(err.message, 'error')
  } finally {
    loading.value = false
  }
}

// Passkey Authentication Flow
const handlePasskeyLogin = async () => {
  if (!email.value) {
    showNotification('Please enter your email to sign in with Passkey', 'error')
    return
  }
  
  passkeyLoading.value = true
  try {
    // 1. Get options from server
    const optionsRes = await fetch('/api/passkey/login/options', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email.value })
    })
    
    const optionsData = await optionsRes.json()
    if (!optionsRes.ok) {
      throw new Error(optionsData.detail || 'Failed to generate passkey options')
    }
    
    // 2. Prepare and request credential from browser authenticator
    const preparedOptions = prepareAuthenticationOptions(optionsData)
    const assertion = await navigator.credentials.get({
      publicKey: preparedOptions
    })
    
    // 3. Serialize and send assertion to server for verification
    const serializedAssertion = serializeAuthenticationCredential(assertion)
    const verifyRes = await fetch('/api/passkey/login/verify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        email: email.value,
        credential: serializedAssertion
      })
    })
    
    const verifyData = await verifyRes.json()
    if (!verifyRes.ok) {
      throw new Error(verifyData.detail || 'Passkey verification failed')
    }
    
    // 4. Log in
    authStore.setToken(verifyData.access_token)
    authStore.setUser(verifyData.user)
    showNotification('Signed in securely with Passkey!', 'success')
    router.push('/dashboard')
    
  } catch (err) {
    console.error(err)
    showNotification(err.message || 'Passkey sign-in failed', 'error')
  } finally {
    passkeyLoading.value = false
  }
}

const route = useRoute()

onMounted(async () => {
  // Check if we just returned from an OAuth redirect
  const code = route.query.code
  const state = route.query.state
  
  if (code && state) {
    loading.value = true
    try {
      showNotification(`Verifying ${state} account...`, 'info')
      const redirectUri = `${window.location.origin}/login`
      
      const response = await fetch('/api/auth/oauth', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          provider: state,
          code: code,
          redirect_uri: redirectUri
        })
      })
      
      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || 'OAuth exchange failed')
      }
      
      authStore.setToken(data.access_token)
      authStore.setUser(data.user)
      showNotification(`Successfully signed in with ${state}!`, 'success')
      
      // Clean query parameters from URL
      router.replace({ path: '/login', query: {} })
      
      router.push('/dashboard')
    } catch (err) {
      showNotification(err.message, 'error')
      router.replace({ path: '/login', query: {} })
    } finally {
      loading.value = false
    }
  }
})

// OAuth trigger (detects config, redirects to provider, falls back to Mock if unconfigured)
const handleOAuthLogin = async (provider) => {
  loading.value = true
  try {
    const redirectUri = `${window.location.origin}/login`
    
    // 1. Fetch public OAuth configurations from backend
    const configRes = await fetch('/api/auth/oauth/config')
    const config = await configRes.json()
    
    const clientId = provider === 'google' ? config.google_client_id : config.github_client_id
    
    if (clientId) {
      // Real OAuth flow - redirect to provider
      showNotification(`Redirecting to ${provider}...`, 'info')
      if (provider === 'google') {
        window.location.href = `https://accounts.google.com/o/oauth2/v2/auth?client_id=${clientId}&redirect_uri=${encodeURIComponent(redirectUri)}&response_type=code&scope=openid%20profile%20email&state=google`
      } else if (provider === 'github') {
        window.location.href = `https://github.com/login/oauth/authorize?client_id=${clientId}&redirect_uri=${encodeURIComponent(redirectUri)}&scope=user:email&state=github`
      }
      return
    }
    
    // Fallback: If not configured, perform a mock authentication instantly
    showNotification(`OAuth credentials not configured in .env. Falling back to Demo Mock Mode.`, 'info')
    
    const response = await fetch('/api/auth/oauth', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        provider,
        code: `mock_${provider}_code_${Math.random().toString(36).substr(2, 9)}`,
        redirect_uri: redirectUri
      })
    })
    
    const data = await response.json()
    if (!response.ok) {
      throw new Error(data.detail || 'OAuth Login failed')
    }
    
    authStore.setToken(data.access_token)
    authStore.setUser(data.user)
    showNotification(`Signed in with mock ${provider} profile!`, 'success')
    router.push('/dashboard')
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
          Welcome back
        </h2>
        <p class="text-xs text-zinc-400">
          Secure, modern auth module with Passkeys & OAuth
        </p>
      </div>

      <!-- Traditional Credentials Form -->
      <form @submit.prevent="handleLogin" class="space-y-4">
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

        <div>
          <div class="flex items-center justify-between mb-1.5">
            <label class="block text-xs font-medium text-zinc-400 uppercase tracking-wider">
              Password
            </label>
            <router-link 
              to="/forgot-password" 
              class="text-xs text-cyan-400 hover:text-cyan-300 hover:underline"
            >
              Forgot password?
            </router-link>
          </div>
          <div class="relative">
            <Lock class="absolute left-3 top-2.5 h-4 w-4 text-zinc-500" />
            <input 
              v-model="password" 
              type="password" 
              placeholder="••••••••"
              required
              class="w-full bg-zinc-900 border border-zinc-800 focus:border-cyan-600 rounded-xl py-2 pl-10 pr-4 text-sm text-zinc-100 placeholder-zinc-500 outline-none transition-colors"
            />
          </div>
        </div>

        <!-- Action Buttons -->
        <div class="pt-2 space-y-2">
          <!-- Traditional Sign In Button -->
          <button 
            type="submit" 
            :disabled="loading"
            class="w-full bg-zinc-100 hover:bg-white text-zinc-950 text-sm font-semibold py-2 rounded-xl active:scale-[0.98] transition-transform duration-100 flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <span v-if="loading">Signing in...</span>
            <span v-else>Sign In with Password</span>
          </button>
          
          <!-- Passkey Login Button -->
          <button 
            type="button"
            @click="handlePasskeyLogin"
            :disabled="passkeyLoading || !email"
            class="w-full bg-zinc-900 border border-zinc-850 hover:border-cyan-800/80 hover:bg-cyan-950/20 text-cyan-400 text-xs font-semibold py-2 rounded-xl active:scale-[0.98] transition-all duration-100 flex items-center justify-center gap-2 cursor-pointer disabled:opacity-30 disabled:cursor-not-allowed"
          >
            <Fingerprint class="h-4 w-4" />
            <span v-if="passkeyLoading">Checking device...</span>
            <span v-else>Sign In with Passkey (Touch ID / Face ID)</span>
          </button>
        </div>
      </form>

      <!-- Social Logins Divider -->
      <div class="relative flex py-5 items-center">
        <div class="flex-grow border-t border-zinc-850"></div>
        <span class="flex-shrink mx-4 text-[10px] text-zinc-500 uppercase tracking-widest font-mono">
          or login with
        </span>
        <div class="flex-grow border-t border-zinc-850"></div>
      </div>

      <!-- OAuth Social Actions -->
      <div class="grid grid-cols-2 gap-3">
        <button 
          type="button" 
          @click="handleOAuthLogin('google')"
          class="flex items-center justify-center gap-2 py-2 px-4 rounded-xl border border-zinc-850 hover:border-zinc-700 bg-zinc-900/50 hover:bg-zinc-900 text-xs font-medium text-zinc-300 transition-colors active:scale-[0.98] duration-100 cursor-pointer"
        >
          <Chrome class="h-3.5 w-3.5" />
          <span>Google</span>
        </button>

        <button 
          type="button" 
          @click="handleOAuthLogin('github')"
          class="flex items-center justify-center gap-2 py-2 px-4 rounded-xl border border-zinc-850 hover:border-zinc-700 bg-zinc-900/50 hover:bg-zinc-900 text-xs font-medium text-zinc-300 transition-colors active:scale-[0.98] duration-100 cursor-pointer"
        >
          <Github class="h-3.5 w-3.5" />
          <span>GitHub</span>
        </button>
      </div>

      <!-- Footer Info -->
      <div class="text-center mt-8 pt-4 border-t border-zinc-900">
        <p class="text-xs text-zinc-400">
          Don't have an account? 
          <router-link 
            to="/register" 
            class="text-cyan-400 hover:text-cyan-300 font-semibold"
          >
            Create account
          </router-link>
        </p>
      </div>
    </div>
    
    <!-- Local Admin setup helper banner -->
    <div class="mt-4 flex items-start gap-2 bg-cyan-950/20 border border-cyan-900/40 rounded-xl p-3 text-cyan-500 text-[11px]">
      <ShieldAlert class="h-4 w-4 shrink-0 mt-0.5" />
      <div>
        <span class="font-semibold">Local Dev Helper:</span> The first account registered on this system (whether via traditional credentials or OAuth buttons) will automatically receive the <span class="font-semibold text-zinc-200">Admin</span> role to grant immediate access to the dashboard database console.
      </div>
    </div>
  </div>
</template>
