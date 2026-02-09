/**
 * API Client - Axios wrapper with error handling and interceptors.
 *
 * This client provides:
 * - Type-safe API requests
 * - Request/response interceptors
 * - Error handling with retry logic
 * - Request ID tracking
 * - Configurable base URL
 *
 * Reference: TO_DO_LIST.md Phase 3 D3.1
 */

import axios, {
  type AxiosInstance,
  type AxiosError,
  type InternalAxiosRequestConfig,
  type AxiosResponse,
} from 'axios'

// =============================================================================
// Configuration
// =============================================================================

/**
 * API configuration from environment or defaults.
 */
export const API_CONFIG = {
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: Number(import.meta.env.VITE_API_TIMEOUT) || 30000,
  withCredentials: false,
} as const

// =============================================================================
// Error Types
// =============================================================================

/**
 * API error response structure from backend.
 */
export interface ApiErrorResponse {
  success: false
  error: string
  errorCode?: string
  details?: Array<{
    loc: (string | number)[]
    msg: string
    type: string
  }>
  requestId?: string
}

/**
 * Structured API error with additional context.
 */
export class ApiError extends Error {
  public readonly status: number
  public readonly statusText: string
  public readonly errorCode?: string
  public readonly details?: ApiErrorResponse['details']
  public readonly requestId?: string
  public readonly isNetworkError: boolean
  public readonly isTimeout: boolean

  constructor(
    message: string,
    status: number,
    statusText: string,
    options?: {
      errorCode?: string
      details?: ApiErrorResponse['details']
      requestId?: string
      isNetworkError?: boolean
      isTimeout?: boolean
    }
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.statusText = statusText
    this.errorCode = options?.errorCode
    this.details = options?.details
    this.requestId = options?.requestId
    this.isNetworkError = options?.isNetworkError ?? false
    this.isTimeout = options?.isTimeout ?? false
  }

  /**
   * Check if error is a specific HTTP status.
   */
  isStatus(status: number): boolean {
    return this.status === status
  }

  /**
   * Check if error is a client error (4xx).
   */
  isClientError(): boolean {
    return this.status >= 400 && this.status < 500
  }

  /**
   * Check if error is a server error (5xx).
   */
  isServerError(): boolean {
    return this.status >= 500 && this.status < 600
  }
}

// =============================================================================
// Request ID Generator
// =============================================================================

/**
 * Generate a unique request ID for tracking.
 */
function generateRequestId(): string {
  return `req_${Date.now().toString(36)}_${Math.random().toString(36).substring(2, 9)}`
}

// =============================================================================
// Axios Instance
// =============================================================================

/**
 * Create configured axios instance.
 */
function createApiClient(): AxiosInstance {
  const client = axios.create({
    baseURL: API_CONFIG.baseURL,
    timeout: API_CONFIG.timeout,
    withCredentials: API_CONFIG.withCredentials,
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
  })

  // Request interceptor - Add request ID and logging
  client.interceptors.request.use(
    (config: InternalAxiosRequestConfig) => {
      const requestId = generateRequestId()
      config.headers.set('X-Request-ID', requestId)

      // Store request start time for logging
      ;(config as { _startTime?: number })._startTime = Date.now()

      // Development logging
      if (import.meta.env.DEV) {
        console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`, {
          requestId,
          params: config.params,
        })
      }

      return config
    },
    (error: AxiosError) => {
      console.error('[API] Request setup error:', error.message)
      return Promise.reject(error)
    }
  )

  // Response interceptor - Error handling and logging
  client.interceptors.response.use(
    (response: AxiosResponse) => {
      // Log successful responses in development
      if (import.meta.env.DEV) {
        const config = response.config as InternalAxiosRequestConfig & { _startTime?: number }
        const duration = config._startTime ? Date.now() - config._startTime : 0
        console.log(`[API] ${response.status} ${config.url} (${duration}ms)`)
      }
      return response
    },
    (error: AxiosError<ApiErrorResponse>) => {
      // Transform axios error to ApiError
      const apiError = transformAxiosError(error)

      // Log error in development
      if (import.meta.env.DEV) {
        console.error('[API] Error:', {
          status: apiError.status,
          message: apiError.message,
          errorCode: apiError.errorCode,
          requestId: apiError.requestId,
        })
      }

      return Promise.reject(apiError)
    }
  )

  return client
}

/**
 * Transform Axios error to structured ApiError.
 */
function transformAxiosError(error: AxiosError<ApiErrorResponse>): ApiError {
  const requestId = error.config?.headers?.['X-Request-ID'] as string | undefined

  // Network error (no response received)
  if (!error.response) {
    if (error.code === 'ECONNABORTED') {
      return new ApiError(
        'Request timeout - server did not respond in time',
        0,
        'Timeout',
        { requestId, isTimeout: true }
      )
    }
    return new ApiError(
      'Network error - unable to connect to server',
      0,
      'Network Error',
      { requestId, isNetworkError: true }
    )
  }

  // Server responded with error
  const { status, statusText, data } = error.response

  // Extract error message from response
  let message = data?.error || error.message || 'An unexpected error occurred'

  // Provide user-friendly messages for common status codes
  if (status === 401) {
    message = 'Authentication required'
  } else if (status === 403) {
    message = 'Access denied'
  } else if (status === 404) {
    message = 'Resource not found'
  } else if (status === 422) {
    message = data?.error || 'Validation error'
  } else if (status === 429) {
    message = 'Too many requests - please try again later'
  } else if (status >= 500) {
    message = 'Server error - please try again later'
  }

  return new ApiError(message, status, statusText, {
    errorCode: data?.errorCode,
    details: data?.details,
    requestId: data?.requestId || requestId,
  })
}

// =============================================================================
// Singleton Instance
// =============================================================================

/**
 * Singleton API client instance.
 */
export const apiClient = createApiClient()

// =============================================================================
// Helper Functions
// =============================================================================

/**
 * Type-safe GET request.
 */
export async function apiGet<T>(
  url: string,
  params?: Record<string, unknown>
): Promise<T> {
  const response = await apiClient.get<T>(url, { params })
  return response.data
}

/**
 * Type-safe POST request.
 */
export async function apiPost<T, D = unknown>(
  url: string,
  data?: D
): Promise<T> {
  const response = await apiClient.post<T>(url, data)
  return response.data
}

/**
 * Type-safe PUT request.
 */
export async function apiPut<T, D = unknown>(
  url: string,
  data?: D
): Promise<T> {
  const response = await apiClient.put<T>(url, data)
  return response.data
}

/**
 * Type-safe DELETE request.
 */
export async function apiDelete<T>(url: string): Promise<T> {
  const response = await apiClient.delete<T>(url)
  return response.data
}

/**
 * Type-safe PATCH request.
 */
export async function apiPatch<T, D = unknown>(
  url: string,
  data?: D
): Promise<T> {
  const response = await apiClient.patch<T>(url, data)
  return response.data
}

// =============================================================================
// Exports
// =============================================================================

export default apiClient
