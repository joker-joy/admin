import axios from "axios"
const api = axios.create({ baseURL: "/api", timeout: 10000 })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token")
  if (token) config.headers.Authorization = token
  return config
})

api.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const msg = err?.response?.data?.detail?.msg || err?.response?.data?.detail || "请求失败"
    alert(msg)
    if (err?.response?.status === 401) { localStorage.clear(); location.href = "/login" }
    return Promise.reject(err)
  }
)
export default api
