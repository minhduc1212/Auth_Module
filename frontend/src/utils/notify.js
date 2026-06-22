import { ref } from 'vue'

export const notification = ref(null)

export function showNotification(message, type = 'success') {
  notification.value = { message, type }
  setTimeout(() => {
    notification.value = null
  }, 4000)
}
