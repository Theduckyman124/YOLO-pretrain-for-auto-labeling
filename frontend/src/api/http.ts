import type { ApiErrorEnvelope } from '@/types/api'

export class ApiClientError extends Error {
  readonly status: number
  readonly code: string
  readonly details?: Record<string, unknown> | string[]

  constructor(
    status: number,
    code: string,
    message: string,
    details?: Record<string, unknown> | string[],
  ) {
    super(message)
    this.name = 'ApiClientError'
    this.status = status
    this.code = code
    this.details = details
  }
}

export function getApiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL as string | undefined
  return (configured && configured.trim() ? configured : 'http://localhost:8000').replace(
    /\/+$/,
    '',
  )
}

export async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  timeoutMs = 15000,
): Promise<T> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), timeoutMs)

  try {
    const url = `${getApiBaseUrl()}${path.startsWith('/') ? path : `/${path}`}`
    const headers = new Headers(init.headers)
    if (!(init.body instanceof FormData) && !headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json')
    }

    const res = await fetch(url, {
      ...init,
      headers,
      signal: controller.signal,
    })

    const contentType = res.headers.get('content-type') ?? ''
    const isJson = contentType.includes('application/json')

    if (!res.ok) {
      let envelope: ApiErrorEnvelope = {
        code: `HTTP_${res.status}`,
        message: res.statusText || `HTTP error ${res.status}`,
      }
      if (isJson) {
        try {
          const parsed = (await res.json()) as Partial<ApiErrorEnvelope> & { detail?: string }
          envelope = {
            code: parsed.code ?? `HTTP_${res.status}`,
            message: parsed.message ?? parsed.detail ?? envelope.message,
            details: parsed.details,
          }
        } catch {
          // Keep default error envelope when body cannot be parsed
        }
      }
      throw new ApiClientError(res.status, envelope.code, envelope.message, envelope.details)
    }

    if (res.status === 204) {
      return undefined as T
    }

    return (await res.json()) as T
  } catch (err) {
    if (err instanceof ApiClientError) {
      throw err
    }
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiClientError(408, 'REQUEST_TIMEOUT', `Request timed out after ${timeoutMs}ms`)
    }
    const message = err instanceof Error ? err.message : 'Network error'
    throw new ApiClientError(0, 'NETWORK_ERROR', `Không thể kết nối Backend: ${message}`)
  } finally {
    window.clearTimeout(timer)
  }
}
