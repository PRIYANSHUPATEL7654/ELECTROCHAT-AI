export const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'
// Render free services can need more than 15 seconds to wake from a cold start.
// Keep this configurable while giving the deployed storefront a 30-second budget.
const DEFAULT_TIMEOUT_MS = Number(import.meta.env.VITE_API_TIMEOUT_MS || 30000)

export async function request(path, options = {}) {
  const {
    headers: customHeaders = {},
    timeoutMs = DEFAULT_TIMEOUT_MS,
    signal: externalSignal,
    ...otherOptions
  } = options
  const controller = new AbortController()
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs)

  if (externalSignal) {
    if (externalSignal.aborted) controller.abort()
    else externalSignal.addEventListener('abort', () => controller.abort(), {once: true})
  }

  try {
    const response = await fetch(`${API}${path}`, {
      ...otherOptions,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...customHeaders,
      },
    })

    const data = await response.json().catch(() => ({}))

    if (!response.ok) {
      const error = new Error(data.detail || 'Request failed')
      error.status = response.status
      throw error
    }

    return data
  } catch (error) {
    if (error.name === 'AbortError') {
      const timeoutError = new Error(`Request timed out after ${timeoutMs / 1000}s`)
      timeoutError.status = 408
      throw timeoutError
    }
    throw error
  } finally {
    window.clearTimeout(timeout)
  }
}

export function updateOrderStatus(orderId, nextStatus, adminKey) {
  return request(`/orders/${orderId}/status`, {
    method: 'PATCH',
    headers: {
      'X-Admin-Key': adminKey,
    },
    body: JSON.stringify({status: nextStatus}),
  })
}

export function deleteOrder(orderId, adminKey) {
  return request(`/orders/${orderId}`, {
    method: 'DELETE',
    headers: {
      'X-Admin-Key': adminKey,
    },
  })
}
