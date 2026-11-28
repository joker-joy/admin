import axios from "axios"

const request = axios.create({ baseURL: "/api", timeout: 10000 })

// 请求拦截：带上 token
request.interceptors.request.use((config) => {
  const token = localStorage.getItem("token")
  if (token) config.headers.Authorization = token
  return config
})

// 响应拦截：统一解包 + 错误提示
request.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const msg = err?.response?.data?.detail?.msg || "请求失败"
    alert(msg)
    if (err?.response?.status === 401) {
      localStorage.removeItem("token")
      location.href = "/login"
    }
    return Promise.reject(err)
  }
)

export default request
