import type { ApiErrorEnvelope, DownloadedFile } from '@/types/api'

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
  return (configured && configured.trim() ? configured : 'http://localhost:8001').replace(
    /\/+$/,
    '',
  )
}

function formatDetailsHint(details: Record<string, unknown> | string[] | undefined): string {
  if (!details || Array.isArray(details)) return ''
  const rawErrors = details.errors
  if (!Array.isArray(rawErrors) || rawErrors.length === 0) return ''
  const first = rawErrors[0] as { loc?: unknown[]; msg?: string }
  if (first && typeof first.msg === 'string') {
    const loc = Array.isArray(first.loc) ? first.loc.join('.') : ''
    return loc ? ` (${loc}: ${first.msg})` : ` (${first.msg})`
  }
  return ''
}

export async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  timeoutMs = 30000,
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
          const parsed = (await res.json()) as Partial<ApiErrorEnvelope> & {
            error_code?: string
            detail?: string | { msg?: string }[]
          }
          const code = parsed.error_code ?? parsed.code ?? `HTTP_${res.status}`
          const detailText =
            typeof parsed.detail === 'string'
              ? parsed.detail
              : Array.isArray(parsed.detail) && parsed.detail[0]?.msg
                ? parsed.detail[0].msg
                : undefined
          const baseMsg = parsed.message ?? detailText ?? envelope.message
          const hint = formatDetailsHint(parsed.details)
          envelope = {
            code,
            error_code: code,
            message: `${baseMsg}${hint}`,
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

function extractFilenameFromDisposition(
  header: string | null,
  fallbackFilename: string,
): string {
  if (!header) return fallbackFilename
  const match = header.match(/filename\*?=(?:UTF-8'')?"?([^";\r\n]+)"?/i)
  return match && match[1] ? decodeURIComponent(match[1].trim()) : fallbackFilename
}

export async function requestBlob(
  path: string,
  fallbackFilename: string,
  init: RequestInit = {},
  timeoutMs = 60000,
): Promise<DownloadedFile> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), timeoutMs)

  try {
    const url = `${getApiBaseUrl()}${path.startsWith('/') ? path : `/${path}`}`
    const res = await fetch(url, {
      ...init,
      signal: controller.signal,
    })

    const contentType = res.headers.get('content-type') ?? 'application/octet-stream'

    if (!res.ok) {
      let envelope: ApiErrorEnvelope = {
        code: `HTTP_${res.status}`,
        message: res.statusText || `HTTP error ${res.status}`,
      }
      if (contentType.includes('application/json')) {
        try {
          const parsed = (await res.json()) as Partial<ApiErrorEnvelope> & {
            error_code?: string
            detail?: string | { msg?: string }[]
          }
          const code = parsed.error_code ?? parsed.code ?? `HTTP_${res.status}`
          const detailText =
            typeof parsed.detail === 'string'
              ? parsed.detail
              : Array.isArray(parsed.detail) && parsed.detail[0]?.msg
                ? parsed.detail[0].msg
                : undefined
          const baseMsg = parsed.message ?? detailText ?? envelope.message
          const hint = formatDetailsHint(parsed.details)
          envelope = {
            code,
            error_code: code,
            message: `${baseMsg}${hint}`,
            details: parsed.details,
          }
        } catch {
          // Keep default error envelope when body cannot be parsed
        }
      }
      throw new ApiClientError(res.status, envelope.code, envelope.message, envelope.details)
    }

    const blob = await res.blob()
    const filename = extractFilenameFromDisposition(
      res.headers.get('content-disposition'),
      fallbackFilename,
    )
    return { blob, filename, contentType }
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
