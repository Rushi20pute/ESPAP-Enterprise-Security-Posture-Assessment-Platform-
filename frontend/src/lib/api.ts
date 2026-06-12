import axios, { AxiosError } from "axios"

const api = axios.create({
  baseURL: "/api/v1",
  headers: {
    "Content-Type": "application/json",
  },
})

let isRefreshing = false
let failedQueue: Array<{ resolve: (token: string) => void; reject: (err: any) => void }> = []

function processQueue(error: any, token: string | null = null) {
  failedQueue.forEach((prom) => {
    if (error) prom.reject(error)
    else prom.resolve(token!)
  })
  failedQueue = []
}

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("accessToken")
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as any

    if (error.response?.status === 401 && !originalRequest._retry) {
      const refreshToken = localStorage.getItem("refreshToken")
      if (!refreshToken) {
        localStorage.removeItem("accessToken")
        localStorage.removeItem("refreshToken")
        window.location.href = "/login"
        return Promise.reject(error)
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject })
        }).then((token) => {
          originalRequest.headers.Authorization = `Bearer ${token}`
          return api(originalRequest)
        })
      }

      originalRequest._retry = true
      isRefreshing = true

      try {
        const res = await axios.post("/api/v1/auth/refresh", { refresh_token: refreshToken })
        const newToken = res.data.access_token
        localStorage.setItem("accessToken", newToken)
        processQueue(null, newToken)
        originalRequest.headers.Authorization = `Bearer ${newToken}`
        return api(originalRequest)
      } catch {
        processQueue(error, null)
        localStorage.removeItem("accessToken")
        localStorage.removeItem("refreshToken")
        window.location.href = "/login"
        return Promise.reject(error)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(error)
  }
)

export const authApi = {
  login: (email: string, password: string) =>
    api.post("/auth/login", { email, password }),
  register: (data: { email: string; username: string; password: string; full_name?: string }) =>
    api.post("/auth/register", data),
  refresh: (refreshToken: string) =>
    api.post("/auth/refresh", { refresh_token: refreshToken }),
  me: () => api.get("/auth/me"),
  changePassword: (currentPassword: string, newPassword: string) =>
    api.put("/auth/password", { current_password: currentPassword, new_password: newPassword }),
}

export const scansApi = {
  create: (data: { target_type: string; target_value: string; scan_type: string }) =>
    api.post("/scans", data),
  list: (skip = 0, limit = 20) => api.get(`/scans?skip=${skip}&limit=${limit}`),
  get: (id: string) => api.get(`/scans/${id}`),
  delete: (id: string) => api.delete(`/scans/${id}`),
  getResults: (id: string) => api.get(`/scans/${id}/results`),
  getFindings: (id: string) => api.get(`/scans/${id}/findings`),
  getSummary: () => api.get("/scans/summary"),
}

export const dashboardApi = {
  overview: () => api.get("/dashboard/overview"),
  modules: () => api.get("/dashboard/modules"),
  trends: (days = 30) => api.get(`/dashboard/trends?days=${days}`),
  heatmap: () => api.get("/dashboard/heatmap"),
}

export const executiveApi = {
  compliance: (scanId: string) => api.get(`/reports/executive/${scanId}/compliance`),
  recommendations: (scanId: string) => api.get(`/reports/executive/${scanId}/recommendations`),
  maturity: (scanId: string) => api.get(`/reports/executive/${scanId}/maturity`),
}

export const reportsApi = {
  generate: (scanId: string, type: string, format: string) =>
    api.post("/reports/generate", { scan_id: scanId, type, format }),
  list: () => api.get("/reports"),
  get: (id: string) => api.get(`/reports/${id}`),
  download: (id: string) => api.get(`/reports/${id}/download`, { responseType: "blob" }),
  delete: (id: string) => api.delete(`/reports/${id}`),
}

export const assetsApi = {
  list: () => api.get("/assets"),
  get: (id: string) => api.get(`/assets/${id}`),
  create: (data: { asset_type: string; value: string; owner?: string; environment?: string; tags?: string[] }) =>
    api.post("/assets", data),
  delete: (id: string) => api.delete(`/assets/${id}`),
}

export const findingsApi = {
  list: (scanId: string) => api.get(`/scans/${scanId}/findings`),
  all: (params?: Record<string, any>) => api.get("/findings", { params }),
}

export const trendsApi = {
  global: (days = 90) => api.get(`/trends?days=${days}`),
}

export const adminApi = {
  users: (skip = 0, limit = 50) => api.get(`/admin/users?skip=${skip}&limit=${limit}`),
  updateRole: (userId: string, role: string) => api.put(`/admin/users/${userId}/role`, { role }),
  deactivateUser: (userId: string) => api.put(`/admin/users/${userId}/deactivate`),
  stats: () => api.get("/admin/stats"),
}

export default api
