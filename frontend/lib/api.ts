import axios, { AxiosError, AxiosInstance } from 'axios'
import { getNeonToken } from './auth-store'
import { resolvePublicApiBaseUrl } from './backend-url'

export function getApiErrorMessage(error: unknown, fallback = 'The security service is unavailable. Please try again.') {
  if (error instanceof AxiosError) {
    const data = error.response?.data
    if (typeof data === 'string' && data.trim()) {
      const clean = data.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim()
      return clean.length > 180 ? `${clean.slice(0, 177)}...` : clean
    }
    if (data && typeof data === 'object') {
      const detail = (data as { detail?: unknown; message?: unknown }).detail ?? (data as { message?: unknown }).message
      if (typeof detail === 'string' && detail.trim()) return detail
    }
    if (error.message && !error.message.toLowerCase().includes('network error')) return error.message
  }
  return fallback
}

const RAW_PUBLIC_API_URL = resolvePublicApiBaseUrl(process.env.NEXT_PUBLIC_API_URL)
// Always route browser API requests through same-origin /api/* via Next.js rewrites
// (including Vercel -> Render deployments) so HttpOnly SameSite=Lax cookies and auth headers stay intact.
const API_BASE_URL =
  typeof window !== 'undefined' && process.env.NEXT_PUBLIC_DIRECT_API !== 'true'
    ? ''
    : RAW_PUBLIC_API_URL

class APIClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 30000,
      withCredentials: true,
      headers: {
        'Content-Type': 'application/json',
        'X-Requested-With': 'XMLHttpRequest',
      },
    })

    // Attach user JWT Bearer token (admin requests authenticate via HttpOnly admin_jwt / admin_session cookies)
    this.client.interceptors.request.use(async (config) => {
      if (typeof window !== 'undefined') {
        try {
          const currentPath = window.location.pathname || ''
          const isAdminContext = Boolean(
            currentPath.startsWith('/admin') ||
            (config.url && (
              config.url.includes('/admin') ||
              config.url.startsWith('/api/admin')
            ))
          )
          if (!isAdminContext) {
            const userToken = await getNeonToken()
            if (userToken) {
              config.headers = config.headers || {}
              config.headers.Authorization = `Bearer ${userToken}`
            }
          }
        } catch {
          // Requests using HttpOnly admin cookies or public health routes proceed without Bearer
        }
      }
      return config
    })

    // Response interceptor with safe 401 token refresh
    this.client.interceptors.response.use(
      (response) => response,
      async (error) => {
        const originalRequest = error?.config
        if (
          error instanceof AxiosError &&
          error.response?.status === 401 &&
          originalRequest &&
          !originalRequest._retry &&
          typeof window !== 'undefined'
        ) {
          const refreshToken = localStorage.getItem('azt_refresh_token')
          const isAuthEndpoint = originalRequest.url?.includes('/api/auth/login') ||
                                 originalRequest.url?.includes('/api/auth/refresh') ||
                                 originalRequest.url?.includes('/api/admin/login') ||
                                 originalRequest.url?.includes('/api/session/unlock') ||
                                 originalRequest.url?.includes('/api/auth/verify-secure-pin')
          if (refreshToken && !isAuthEndpoint) {
            originalRequest._retry = true
            try {
              const refreshRes = await axios.post(
                `${API_BASE_URL.replace(/\/$/, '')}/api/auth/refresh`,
                { refresh_token: refreshToken },
                { headers: { 'Content-Type': 'application/json' } }
              )
              if (refreshRes.data?.access_token) {
                const newAccess = refreshRes.data.access_token
                localStorage.setItem('azt_access_token', newAccess)
                if (refreshRes.data.refresh_token) {
                  localStorage.setItem('azt_refresh_token', refreshRes.data.refresh_token)
                }
                originalRequest.headers = originalRequest.headers || {}
                originalRequest.headers.Authorization = `Bearer ${newAccess}`
                return this.client(originalRequest)
              }
            } catch {
              // Refresh failed or revoked: clear stale tokens and stop background polling
              localStorage.removeItem('azt_access_token')
              localStorage.removeItem('azt_refresh_token')
              localStorage.removeItem('azt_user_profile')
              localStorage.removeItem('azt_session_id')
              window.dispatchEvent(new CustomEvent('azt:session-expired'))
            }
          }
        }

        if (
          error instanceof AxiosError &&
          error.response?.status === 423 &&
          typeof window !== 'undefined' &&
          !originalRequest?.url?.includes('/api/session/unlock')
        ) {
          window.dispatchEvent(
            new CustomEvent('azt:session-locked', {
              detail: { message: getApiErrorMessage(error, 'Session is locked due to inactivity.') },
            })
          )
        }

        if (error instanceof AxiosError) {
          error.message = getApiErrorMessage(error)
        }
        return Promise.reject(error)
      }
    )
  }

  private normalizeUrl(url: string): string {
    if (!url.startsWith('/')) {
      url = `/${url}`
    }
    if (!url.startsWith('/api/') && !url.startsWith('/openapi.json')) {
      return `/api${url}`
    }
    return url
  }

  async get<T = any>(url: string, config?: Parameters<AxiosInstance['get']>[1]) {
    return this.client.get<T>(this.normalizeUrl(url), config)
  }

  async post<T = any>(url: string, data?: unknown, config?: Parameters<AxiosInstance['post']>[2]) {
    return this.client.post<T>(this.normalizeUrl(url), data, config)
  }

  async put<T = any>(url: string, data?: unknown, config?: Parameters<AxiosInstance['put']>[2]) {
    return this.client.put<T>(this.normalizeUrl(url), data, config)
  }

  async delete<T = any>(url: string, config?: Parameters<AxiosInstance['delete']>[1]) {
    return this.client.delete<T>(this.normalizeUrl(url), config)
  }

  // ============================================================
  // Authentication & Secret PIN
  // ============================================================

  async register(email: string, password: string, secretPin: string, name?: string) {
    return this.client.post('/api/auth/register', {
      email,
      password,
      secret_pin: secretPin,
      name,
    })
  }

  async login(email: string, password: string, secretPin?: string, totpCode?: string, deviceInfo?: any) {
    return this.client.post('/api/auth/login', {
      email,
      password,
      secret_pin: secretPin,
      totp_code: totpCode,
      device_info: deviceInfo,
    })
  }

  async verifyPin(challengeToken: string, secretPin: string) {
    return this.client.post('/api/auth/verify-pin', {
      challenge_token: challengeToken,
      secret_pin: secretPin,
    })
  }

  async setupPin(currentPassword: string, newSecretPin: string) {
    return this.client.post('/api/auth/pin/setup', {
      current_password: currentPassword,
      new_secret_pin: newSecretPin,
    })
  }

  async getCurrentUser() {
    return this.client.get('/api/auth/me')
  }

  async logout() {
    return this.client.post('/api/auth/logout')
  }

  async forgotPassword(email: string) {
    return this.client.post('/api/auth/forgot-password', { email })
  }

  async verifyResetOtp(email: string, otp: string) {
    return this.client.post('/api/auth/verify-reset-otp', { email, otp })
  }

  async resetPassword(email: string, otp: string, newPassword: string) {
    return this.client.post('/api/auth/reset-password', { email, otp, new_password: newPassword })
  }

  // ============================================================
  // Continuous Behavioral Telemetry & Step-Up
  // ============================================================

  async sendContinuousTelemetry(sessionId: number, telemetry: any, deviceInfo?: any, locationInfo?: any) {
    return this.client.post('/api/continuous/events', {
      session_id: sessionId,
      telemetry,
      device_info: deviceInfo,
      location_info: locationInfo,
    })
  }

  async submitStepUpVerification(sessionId: number, secretPin?: string, totpCode?: string) {
    return this.client.post('/api/continuous/step-up', {
      session_id: sessionId,
      secret_pin: secretPin,
      totp_code: totpCode,
    })
  }

  async completeContinuousStepUp(sessionId: number, secretPin?: string) {
    return this.submitStepUpVerification(sessionId, secretPin)
  }

  async getContinuousStatus(sessionId?: number) {
    const query = sessionId ? `?session_id=${sessionId}` : ''
    return this.client.get(`/api/continuous/status${query}`)
  }

  async getTrustScore(userId: string) {
    return this.client.get(`/api/trust/score/${userId}`)
  }

  // ============================================================
  // Dashboard & Admin Telemetry
  // ============================================================

  async getDashboardSummary() {
    return this.client.get('/api/dashboard/summary')
  }

  async getAdminSummary() {
    return this.client.get('/api/admin/metrics/summary')
  }

  async getMetricsSummary(...args: any[]) {
    return this.getAdminSummary()
  }

  async getAdminAuthStats() {
    return this.client.get('/api/admin/metrics/auth-stats')
  }

  async getAuthStats(...args: any[]) {
    return this.getAdminAuthStats()
  }

  async getAdminTimeseries() {
    return this.client.get('/api/admin/metrics/timeseries')
  }

  async getTimeseriesData(...args: any[]) {
    return this.getAdminTimeseries()
  }

  async getRPS(...args: any[]) {
    return this.getAdminSummary()
  }

  async exportMetricsCSV(...args: any[]) {
    return this.client.get('/api/admin/metrics/summary')
  }

  async getAdminUsers() {
    return this.client.get('/api/admin/users')
  }

  async getAdminSessions(params?: { search?: string; sortOrder?: 'asc' | 'desc'; limit?: number }) {
    const query = new URLSearchParams()
    if (params?.search?.trim()) query.append('search', params.search.trim())
    if (params?.sortOrder) query.append('sort_order', params.sortOrder)
    if (params?.limit) query.append('limit', String(params.limit))
    const qs = query.toString()
    return this.client.get(`/api/admin/sessions${qs ? `?${qs}` : ''}`)
  }

  async getAdminSecurityEvents(limit: number = 50) {
    return this.client.get(`/api/admin/security-events?limit=${limit}`)
  }

  async getAdminAttempts(limit: number = 50) {
    return this.client.get(`/api/admin/attempts?limit=${limit}`)
  }

  async deleteAdminUser(userId: string) {
    return this.client.delete(`/api/admin/users/${userId}`)
  }

  async suspendAdminUser(userId: string, data: { reason: string; duration_hours?: number; suspended_until?: string }) {
    return this.client.post(`/api/admin/users/${userId}/suspend`, data)
  }

  async restoreAdminUser(userId: string) {
    return this.client.post(`/api/admin/users/${userId}/restore`, {})
  }

  async blockAdminUser(userId: string, data: { reason: string }) {
    return this.client.post(`/api/admin/users/${userId}/block`, data)
  }

  async unblockAdminUser(userId: string) {
    return this.client.post(`/api/admin/users/${userId}/unblock`, {})
  }

  async revokeAdminUserSessions(userId: string) {
    return this.client.post(`/api/admin/users/${userId}/revoke-sessions`, {})
  }

  async downloadActivityStatement(
    period: string = 'day',
    format: string = 'pdf',
    userId?: string,
    startDate?: string,
    endDate?: string
  ) {
    const params = new URLSearchParams()
    params.set('period', period)
    params.set('format', format)
    if (userId) params.set('user_id', userId)
    if (startDate) params.set('start_date', startDate)
    if (endDate) params.set('end_date', endDate)

    return this.client.get(`/api/admin/reports/activity-statement?${params.toString()}`, {
      responseType: format === 'json' ? 'json' : 'blob'
    })
  }

  async getAIMonitoringOverview() {
    return this.client.get('/api/admin/ai-monitoring/overview')
  }

  async trainAIModels() {
    return this.client.post('/api/admin/ai-monitoring/train', {})
  }

  async reloadAIModels() {
    return this.client.post('/api/admin/ai-monitoring/reload', {})
  }

  async getAIMonitoringEvents(limit: number = 50) {
    return this.client.get(`/api/admin/ai-monitoring/events?limit=${limit}`)
  }

  async getAdminHealth() {
    return this.client.get('/health/admin')
  }

  async adminLogin(key: string) {
    return this.client.post('/api/admin/login', { key })
  }

  async recalculateSecurity(data?: {
    user_id?: string
    session_id?: number
    telemetry?: any
    device_info?: any
    location_info?: any
  }) {
    return this.client.post('/api/security/recalculate', data || {})
  }

  async getAuditLogs(userId?: string, limit: number = 50, timeRange?: string, sortOrder?: string, scope?: string) {
    const params = new URLSearchParams()
    params.set('limit', String(limit))
    if (timeRange && timeRange !== 'all') params.set('time_range', timeRange)
    if (sortOrder) params.set('sort_order', sortOrder)
    if (scope) params.set('scope', scope)
    const base = userId ? `/api/audit/logs/${userId}` : '/api/audit/logs'
    return this.client.get(`${base}?${params.toString()}`)
  }

  // ============================================================
  // Explainable AI (XAI)
  // ============================================================

  async explainDecision(data: { decision?: string; risk_score?: number; trust_score?: number; features?: any; user_id?: string }) {
    return this.client.post('/api/explainability/decision', data)
  }

  async getFeatureImportance(features: any, riskScore: number = 50) {
    return this.client.post('/api/explainability/feature-importance', { features, risk_score: riskScore })
  }

  // ============================================================
  // Federated Learning (Simulation)
  // ============================================================

  async triggerFederatedRound() {
    return this.client.post('/api/federated/rounds/simulation/run')
  }

  async getFederatedHistory(limit: number = 10) {
    return this.client.get(`/api/federated/rounds/history?limit=${limit}`)
  }

  async getFederatedModels(limit: number = 10) {
    return this.client.get(`/api/federated/models?limit=${limit}`)
  }

  // ============================================================
  // Hybrid Cloud Security & Gateway
  // ============================================================

  async getCloudTopology() {
    return this.client.get('/api/cloud/topology')
  }

  async getActiveClouds(cloudType?: string) {
    const query = cloudType ? `?cloud_type=${cloudType}` : ''
    return this.client.get(`/api/cloud/active${query}`)
  }

  async getCloudHealth(cloudId: number) {
    return this.client.get(`/api/cloud/${cloudId}/health`)
  }

  async verifyCloudResourceAccess(resourceId: string, resourceCloud: string = 'public', sessionId?: number) {
    return this.client.post('/api/cloud/verify-access', {
      resource_id: resourceId,
      resource_cloud: resourceCloud,
      session_id: sessionId,
    })
  }

  async triggerCloudFailover(cloudType: string) {
    return this.client.post(`/api/cloud/${cloudType}/failover`, {})
  }

  // ============================================================
  // Zero Trust Policies
  // ============================================================

  async getActivePolicies(includeDisabled: boolean = false) {
    return this.client.get(includeDisabled ? '/api/policies/active?include_disabled=true' : '/api/policies/active')
  }

  async getPolicyDetails(policyId: string | number) {
    const res = await this.client.get('/api/policies/active')
    const list = Array.isArray(res.data) ? res.data : res.data?.policies ?? []
    const matched = list.find((p: any) => String(p.policy_id ?? p.id) === String(policyId))
    return { ...res, data: matched || res.data }
  }

  async createPolicy(name: string, description: string, policyType: string = 'adaptive_mfa', priority: number = 10) {
    return this.client.post('/api/policies', {
      name,
      description,
      policy_type: policyType,
      priority,
    })
  }

  async updatePolicy(
    policyId: number | string,
    payload: {
      name: string
      description: string
      policy_type?: string
      priority?: number
      enabled?: boolean
      min_trust_score?: number
      max_risk_score?: number
    }
  ) {
    return this.client.put(`/api/policies/${policyId}`, payload)
  }

  async deletePolicy(policyId: number | string) {
    return this.client.delete(`/api/policies/${policyId}`)
  }

  // ============================================================
  // Research Evaluation & Academic Benchmarks
  // ============================================================

  async getResearchMetrics() {
    return this.client.get('/api/research/metrics/latest')
  }

  async getThreatSummary() {
    return this.client.get('/api/research/threats/summary')
  }

  async getBaselineComparisonReport() {
    return this.client.get('/api/research/baseline-comparison/report')
  }

  async getResearchReport(hours?: number) {
    return this.getBaselineComparisonReport()
  }

  async getReports(hours?: number) {
    return this.getResearchMetrics()
  }

  async getReportSchedules() {
    return this.client.get('/api/admin/metrics/summary')
  }

  async getOpenApiSpec() {
    return this.client.get('/openapi.json')
  }

  async getComplianceScore() {
    return this.client.get('/api/research/compliance-score')
  }

  // ============================================================
  // Master Prompt Suite: Profile, Session Lock, XAI, Cloud Gateway,
  // Policy Audit, Threat Intelligence & Real Application Simulation
  // ============================================================

  async getUserProfile() {
    return this.client.get('/api/user/profile')
  }

  async updateUserProfile(name: string) {
    return this.client.put('/api/user/profile', { name })
  }

  async getUserSessions() {
    return this.client.get('/api/user/sessions')
  }

  async revokeUserSession(sessionId: number) {
    return this.client.post('/api/user/sessions/revoke', { session_id: sessionId })
  }

  async getUserDevices() {
    return this.client.get('/api/user/devices')
  }

  async updateInactivitySettings(thresholdSeconds: number) {
    return this.client.post('/api/user/settings/inactivity', { threshold_seconds: thresholdSeconds })
  }

  async lockSession(sessionId?: number, reason: string = 'User or Inactivity') {
    return this.client.post('/api/session/lock', { session_id: sessionId, reason })
  }

  async unlockSession(params: { sessionId?: number; secretPin?: string; password?: string }) {
    return this.client.post('/api/session/unlock', {
      session_id: params.sessionId,
      secret_pin: params.secretPin,
      password: params.password,
    })
  }

  async sendSessionHeartbeat(idleSeconds: number, sessionId?: number, activityCount: number = 0) {
    return this.client.post('/api/session/heartbeat', {
      idle_seconds: idleSeconds,
      session_id: sessionId,
      activity_count: activityCount,
    })
  }

  async getSecurityEvents(timeRange: string = '1h', limit: number = 50) {
    return this.client.get(`/api/security/events?time_range=${encodeURIComponent(timeRange)}&limit=${limit}`)
  }

  async getCommandCenterMetrics(timeRange: string = '1d') {
    return this.client.get(`/api/dashboard/command-center?time_range=${encodeURIComponent(timeRange)}`)
  }

  async getZeroTrustControlPanel() {
    return this.client.get('/api/zero-trust/control-panel')
  }

  async evaluateZeroTrustRequest(data: { resource_id: string; destination_environment?: string; session_id?: number; context?: any }) {
    return this.client.post('/api/zero-trust/evaluate-request', data)
  }

  async getXaiHistory(limit: number = 20) {
    return this.client.get(`/api/explainability/history?limit=${limit}`)
  }

  async submitGatewayRequest(data: { resource_id: string; destination_environment?: string; session_id?: number; context?: any }) {
    return this.client.post('/api/cloud/gateway/request', data)
  }

  async getGatewayTelemetry(timeRange: string = '1d') {
    return this.client.get(`/api/cloud/gateway/telemetry?time_range=${encodeURIComponent(timeRange)}`)
  }

  async getPolicyAuditLogs(params?: { time_range?: string; decision?: string; limit?: number }) {
    const query = new URLSearchParams()
    if (params?.time_range) query.append('time_range', params.time_range)
    if (params?.decision) query.append('decision', params.decision)
    if (params?.limit) query.append('limit', String(params.limit))
    return this.client.get(`/api/policies/audit?${query.toString()}`)
  }

  async getPolicyAuditStats(timeRange: string = '1d') {
    return this.client.get(`/api/policies/audit/stats?time_range=${encodeURIComponent(timeRange)}`)
  }

  async getThreatIntelligence(timeRange: string = '1d') {
    return this.client.get(`/api/threats/intelligence?time_range=${encodeURIComponent(timeRange)}`)
  }

  async getBehavioralAccuracy() {
    return this.client.get('/api/research/behavioral-accuracy')
  }

  async runSimulationScenario(scenario: string, userId?: string) {
    return this.client.post('/api/simulation/scenario', { scenario, user_id: userId })
  }

  // ============================================================
  // Session Revocation & Admin Controls
  // ============================================================

  async revokeAdminSession(sessionId: number) {
    return this.client.post(`/api/admin/sessions/${sessionId}/revoke`, {})
  }

  // ============================================================
  // Hybrid Cloud Gateway Telemetry & Test Evaluation
  // ============================================================

  async getHybridCloudGatewayTelemetry(timeRange: string = '1d') {
    return this.client.get(`/api/cloud/gateway/telemetry?time_range=${encodeURIComponent(timeRange)}`)
  }

  async executeGatewayTestEvaluation(payload: {
    resource_id: string
    destination_environment: string
    scenario: string
    action_type?: string
  }) {
    return this.client.post('/api/cloud/gateway/test-evaluate', payload)
  }

  // ============================================================
  // AI Image Intelligence & Model Monitoring
  // ============================================================

  async classifyImage(formData: FormData) {
    return this.client.post('/api/admin/ai-monitoring/image-classify', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
  }

  async getImageMonitoringOverview() {
    return this.client.get('/api/admin/ai-monitoring/image-overview')
  }

  async getImageMonitoringHistory(limit: number = 50) {
    return this.client.get(`/api/admin/ai-monitoring/image-history?limit=${limit}`)
  }

  async getImageMonitoringEvaluation() {
    return this.client.get('/api/admin/ai-monitoring/image-evaluation')
  }
}

export const apiClient = new APIClient()
export default apiClient
