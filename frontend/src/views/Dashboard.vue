<script setup>
import { ref, onMounted, computed } from 'vue'
import { authStore } from '../store/auth'
import { showNotification } from '../utils/notify'
import { 
  prepareRegistrationOptions, 
  serializeRegistrationCredential 
} from '../utils/webauthn'
import { 
  User, Shield, Fingerprint, Users, Clock, Mail, 
  UserCheck, UserMinus, ShieldAlert, Trash2, ShieldCheck, 
  Plus, Check, HelpCircle
} from 'lucide-vue-next'

const currentUser = computed(() => authStore.user)
const userList = ref([])
const loadingUsers = ref(false)
const registeringPasskey = ref(false)
const actionLoading = ref(null) // Keeps track of ID being modified to show loaders

const fetchUsers = async () => {
  if (currentUser.value?.role !== 'admin') return
  
  loadingUsers.value = true
  try {
    const res = await fetch('/api/admin/users', {
      headers: { 'Authorization': `Bearer ${authStore.token}` }
    })
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail || 'Failed to fetch users')
    userList.value = data
  } catch (err) {
    showNotification(err.message, 'error')
  } finally {
    loadingUsers.value = false
  }
}

// Refresh current user data (to update passkey indicators etc)
const refreshProfile = async () => {
  try {
    const res = await fetch('/api/auth/me', {
      headers: { 'Authorization': `Bearer ${authStore.token}` }
    })
    const data = await res.json()
    if (res.ok) {
      authStore.setUser(data)
    }
  } catch (err) {
    console.error('Profile refresh failed', err)
  }
}

onMounted(() => {
  fetchUsers()
  refreshProfile()
})

// WebAuthn Passkey Registration Flow
const registerPasskey = async () => {
  registeringPasskey.value = true
  try {
    // 1. Fetch challenge/options from server
    const optionsRes = await fetch('/api/passkey/register/options', {
      method: 'POST',
      headers: { 
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authStore.token}`
      }
    })
    
    const optionsData = await optionsRes.json()
    if (!optionsRes.ok) {
      throw new Error(optionsData.detail || 'Failed to get passkey options')
    }
    
    // 2. Format options for browser API
    const preparedOptions = prepareRegistrationOptions(optionsData)
    
    // 3. Prompt user for biometric scan / security key
    const credential = await navigator.credentials.create({
      publicKey: preparedOptions
    })
    
    // 4. Serialize credential for transmission
    const serializedCredential = serializeRegistrationCredential(credential)
    
    // 5. Submit validation to server
    const verifyRes = await fetch('/api/passkey/register/verify', {
      method: 'POST',
      headers: { 
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authStore.token}`
      },
      body: JSON.stringify({
        email: currentUser.value.email,
        credential: serializedCredential
      })
    })
    
    const verifyData = await verifyRes.json()
    if (!verifyRes.ok) {
      throw new Error(verifyData.detail || 'Passkey verification failed')
    }
    
    showNotification('Passkey (Face ID/Touch ID) linked successfully!', 'success')
    refreshProfile() // reload user profile
  } catch (err) {
    console.error(err)
    showNotification(err.message || 'Passkey registration cancelled', 'error')
  } finally {
    registeringPasskey.value = false
  }
}

// Admin Actions
const handleUpdateUser = async (userId, payload) => {
  actionLoading.value = userId
  try {
    const res = await fetch(`/api/admin/users/${userId}`, {
      method: 'PUT',
      headers: { 
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authStore.token}`
      },
      body: JSON.stringify(payload)
    })
    
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail || 'Failed to update user')
    
    showNotification('User updated successfully', 'success')
    
    // Update local list
    const index = userList.value.findIndex(u => u.id === userId)
    if (index !== -1) {
      userList.value[index] = data
    }
    
    // If updating self, refresh profile
    if (userId === currentUser.value.id) {
      refreshProfile()
    }
  } catch (err) {
    showNotification(err.message, 'error')
  } finally {
    actionLoading.value = null
  }
}

const handleDeleteUser = async (userId) => {
  if (!confirm('Are you sure you want to permanently delete this user account?')) return
  
  actionLoading.value = userId
  try {
    const res = await fetch(`/api/admin/users/${userId}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${authStore.token}` }
    })
    
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail || 'Failed to delete user')
    
    showNotification('User deleted successfully', 'success')
    userList.value = userList.value.filter(u => u.id !== userId)
  } catch (err) {
    showNotification(err.message, 'error')
  } finally {
    actionLoading.value = null
  }
}

const formatDate = (dateStr) => {
  return new Date(dateStr).toLocaleDateString(undefined, {
    year: 'numeric', month: 'short', day: 'numeric'
  })
}
</script>

<template>
  <div class="w-full max-w-5xl space-y-8 animate-fade-in">
    <!-- Top Welcome Grid -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
      
      <!-- Profile Detail Panel -->
      <div class="bg-zinc-950/80 border border-zinc-800/80 rounded-2xl p-6 shadow-xl backdrop-blur-md md:col-span-2 flex flex-col justify-between">
        <div>
          <div class="flex items-center gap-4 mb-4">
            <div class="h-12 w-12 rounded-full bg-zinc-900 border border-zinc-800 flex items-center justify-center text-cyan-400 font-bold text-lg uppercase shadow-inner">
              {{ currentUser.full_name?.charAt(0) || currentUser.email.charAt(0) }}
            </div>
            <div>
              <h2 class="text-xl font-bold text-zinc-100 tracking-tight">
                {{ currentUser.full_name || 'Active Member' }}
              </h2>
              <p class="text-xs text-zinc-400 flex items-center gap-1">
                <Mail class="h-3 w-3 text-zinc-500" />
                <span>{{ currentUser.email }}</span>
              </p>
            </div>
          </div>
          
          <div class="grid grid-cols-2 gap-4 mt-6 pt-6 border-t border-zinc-900 text-xs">
            <div class="space-y-1">
              <span class="text-zinc-500 block uppercase tracking-wider font-mono">Account ID</span>
              <span class="text-zinc-200 font-medium">#{{ currentUser.id }}</span>
            </div>
            <div class="space-y-1">
              <span class="text-zinc-500 block uppercase tracking-wider font-mono">Role Tier</span>
              <span class="text-zinc-200 font-medium capitalize">{{ currentUser.role }}</span>
            </div>
            <div class="space-y-1">
              <span class="text-zinc-500 block uppercase tracking-wider font-mono">Status</span>
              <span class="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-semibold bg-emerald-950/45 text-emerald-400 border border-emerald-900/60 uppercase tracking-widest font-mono">
                {{ currentUser.status }}
              </span>
            </div>
            <div class="space-y-1">
              <span class="text-zinc-500 block uppercase tracking-wider font-mono">Date Registered</span>
              <span class="text-zinc-200 font-medium">{{ formatDate(currentUser.created_at) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- WebAuthn Passkeys Manager Panel -->
      <div class="bg-zinc-950/80 border border-zinc-800/80 rounded-2xl p-6 shadow-xl backdrop-blur-md flex flex-col justify-between">
        <div>
          <div class="flex items-center gap-2 mb-3">
            <Fingerprint class="h-5 w-5 text-cyan-400" />
            <h3 class="font-bold text-zinc-100 tracking-tight">Passwordless Keys</h3>
          </div>
          <p class="text-xs text-zinc-400 leading-relaxed mb-4">
            Link this browser/device via face, fingerprint scanner, or physical security key for instant cryptographic login next time.
          </p>
        </div>

        <div class="pt-4 border-t border-zinc-900 space-y-3">
          <button 
            @click="registerPasskey"
            :disabled="registeringPasskey"
            class="w-full bg-cyan-950/45 border border-cyan-800 hover:bg-cyan-950 text-cyan-400 text-xs font-semibold py-2 px-3 rounded-xl transition-all duration-100 flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
          >
            <Plus class="h-3.5 w-3.5" />
            <span v-if="registeringPasskey">Connecting...</span>
            <span v-else>Register New Passkey</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Admin Panel (Only visible to admin role users) -->
    <div 
      v-if="currentUser.role === 'admin'" 
      class="bg-zinc-950/80 border border-zinc-800/80 rounded-2xl shadow-xl overflow-hidden backdrop-blur-md"
    >
      <!-- Admin Header -->
      <div class="px-6 py-5 border-b border-zinc-900 flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-zinc-900/10">
        <div class="flex items-center gap-3">
          <div class="h-8 w-8 rounded-lg bg-cyan-950/80 border border-cyan-800 flex items-center justify-center text-cyan-400">
            <Users class="h-4.5 w-4.5" />
          </div>
          <div>
            <h3 class="font-bold text-zinc-100 tracking-tight">Admin Console</h3>
            <p class="text-xs text-zinc-400">Manage registered user accounts, statuses, and roles</p>
          </div>
        </div>
        
        <button 
          @click="fetchUsers" 
          :disabled="loadingUsers"
          class="text-xs text-cyan-400 hover:text-cyan-300 font-semibold cursor-pointer border border-zinc-800 bg-zinc-900 px-3 py-1.5 rounded-lg active:scale-95 duration-100"
        >
          {{ loadingUsers ? 'Syncing...' : 'Reload Accounts' }}
        </button>
      </div>

      <!-- Admin List -->
      <div class="overflow-x-auto">
        <!-- Loader -->
        <div v-if="loadingUsers" class="p-12 text-center text-zinc-500 text-xs flex flex-col items-center gap-2">
          <div class="animate-spin rounded-full h-5 w-5 border-t border-cyan-400 border-r border-transparent"></div>
          <span>Loading database accounts...</span>
        </div>
        
        <div v-else-if="userList.length === 0" class="p-12 text-center text-zinc-500 text-xs">
          No registered user accounts found.
        </div>

        <!-- Sleek Custom List -->
        <div v-else class="divide-y divide-zinc-900">
          <div 
            v-for="item in userList" 
            :key="item.id"
            class="px-6 py-4 flex flex-col md:flex-row md:items-center justify-between gap-4 hover:bg-zinc-900/20 transition-colors"
          >
            <!-- User Info -->
            <div class="flex items-center gap-3 min-w-0">
              <div class="h-8 w-8 rounded-full bg-zinc-900 border border-zinc-800 flex items-center justify-center font-semibold text-xs text-zinc-300">
                {{ item.full_name?.charAt(0) || item.email.charAt(0) }}
              </div>
              <div class="min-w-0">
                <div class="flex items-center gap-2">
                  <span class="text-sm font-semibold text-zinc-200 truncate">{{ item.full_name || 'No Name Provided' }}</span>
                  <span class="text-[10px] text-zinc-500 font-mono">#{{ item.id }}</span>
                </div>
                <span class="text-xs text-zinc-400 truncate block">{{ item.email }}</span>
              </div>
            </div>

            <!-- Role & Status Badges -->
            <div class="flex items-center gap-3 flex-wrap">
              <!-- Role Badge -->
              <span 
                class="text-[10px] font-semibold uppercase px-2 py-0.5 rounded font-mono tracking-wider border"
                :class="{
                  'bg-cyan-950/80 text-cyan-400 border-cyan-800/80': item.role === 'admin',
                  'bg-zinc-900 text-zinc-400 border-zinc-800': item.role !== 'admin'
                }"
              >
                {{ item.role }}
              </span>

              <!-- Status Badge -->
              <span 
                class="text-[10px] font-semibold uppercase px-2 py-0.5 rounded font-mono tracking-wider border"
                :class="{
                  'bg-emerald-950/50 text-emerald-400 border-emerald-900/50': item.status === 'active',
                  'bg-rose-950/50 text-rose-400 border-rose-900/50': item.status === 'suspended'
                }"
              >
                {{ item.status }}
              </span>
            </div>

            <!-- Actions Controls -->
            <div class="flex items-center gap-2 justify-end">
              <!-- Toggle Role -->
              <button 
                v-if="item.id !== currentUser.id"
                @click="handleUpdateUser(item.id, { role: item.role === 'admin' ? 'user' : 'admin' })"
                :disabled="actionLoading === item.id"
                class="px-2.5 py-1.5 rounded-lg border border-zinc-800 hover:border-zinc-700 bg-zinc-900 text-[11px] font-medium text-zinc-300 hover:text-zinc-100 transition-colors cursor-pointer disabled:opacity-50"
                title="Toggle Admin role privileges"
              >
                {{ item.role === 'admin' ? 'Revoke Admin' : 'Grant Admin' }}
              </button>

              <!-- Toggle Status (Suspend / Activate) -->
              <button 
                v-if="item.id !== currentUser.id"
                @click="handleUpdateUser(item.id, { status: item.status === 'active' ? 'suspended' : 'active' })"
                :disabled="actionLoading === item.id"
                class="px-2.5 py-1.5 rounded-lg border text-[11px] font-medium transition-colors cursor-pointer disabled:opacity-50"
                :class="{
                  'border-rose-950 hover:border-rose-800 bg-rose-950/10 text-rose-400 hover:text-rose-300': item.status === 'active',
                  'border-emerald-950 hover:border-emerald-800 bg-emerald-950/10 text-emerald-400 hover:text-emerald-300': item.status !== 'active'
                }"
              >
                {{ item.status === 'active' ? 'Suspend' : 'Activate' }}
              </button>

              <!-- Delete User -->
              <button 
                v-if="item.id !== currentUser.id"
                @click="handleDeleteUser(item.id)"
                :disabled="actionLoading === item.id"
                class="p-1.5 rounded-lg border border-zinc-850 hover:border-rose-900/50 text-zinc-500 hover:text-rose-400 bg-zinc-900/20 hover:bg-rose-950/10 transition-colors cursor-pointer disabled:opacity-50"
                title="Permanently remove user"
              >
                <Trash2 class="h-3.5 w-3.5" />
              </button>
              
              <!-- Self Reference indicator -->
              <span v-else class="text-[10px] text-zinc-500 font-mono italic px-4">
                Current User (You)
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
