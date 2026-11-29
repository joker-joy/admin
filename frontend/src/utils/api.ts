import axios from "axios"

const instance = axios.create({ baseURL: "/api", timeout: 10000 })

instance.interceptors.request.use((config) => {
  const token = localStorage.getItem("token")
  if (token) config.headers.Authorization = token
  return config
})

instance.interceptors.response.use(
   (res) => res.data as any, 
  (err) => {
    const msg = err?.response?.data?.detail?.msg || err?.response?.data?.detail || "请求失败"
    alert(msg)
    if (err?.response?.status === 401) { localStorage.clear(); location.href = "/login" }
    return Promise.reject(err)
  }
)

// ================= 所有接口统一收拢 =================
// 直接 return instance.get，不需要写泛型，TS 也不会报错
export const api = {
  // 认证
  login: (data: any) => instance.post("/auth/login", data),
  register: (data: any) => instance.post("/auth/register", data),

  // 账号管理
  getUsers: () => instance.get("/admin/users"),
  updateUser: (id: number, data: any) => instance.put(`/admin/users/${id}`, data),
  deleteUser: (id: number) => instance.delete(`/admin/users/${id}`),

  // 通用数据（故事/小说/影视/图库/明星）
  getDataList: (module: string, params?: any) => instance.get(`/admin/data/${module}`, { params }),
  getDataOptions: (module: string) => instance.get(`/admin/data/${module}/options`),
  addData: (module: string, data: any) => instance.post(`/admin/data/${module}`, data),
  updateData: (module: string, id: number, data: any) => instance.put(`/admin/data/${module}/${id}`, data),
  deleteData: (module: string, id: number) => instance.delete(`/admin/data/${module}/${id}`),

  // 页面配置 / 低代码
  getConfigs: (params?: any) => instance.get("/admin/configs", { params }),
  addConfig: (data: any) => instance.post("/admin/configs", data),
  updateConfig: (key: string, data: any) => instance.put(`/admin/configs/${key}`, data),
  deleteConfig: (key: string) => instance.delete(`/admin/configs/${key}`),
  getGeneratedList: (path: string, ext: string) => instance.get("/admin/assemble/generated_list", { params: { path, ext } }),
  getAssemblyDetail: (key: string) => instance.get(`/admin/assemble/get_detail/${key}`),
  deleteAssemblyFile: (key: string) => instance.delete(`/admin/assemble/delete_file/${key}`),
  generateVue: (data: any) => instance.post("/admin/assemble/generate_vue", data),
  getPreviewUrl: (path: string) => `http://127.0.0.1:8000/api/admin/assemble/preview_html?path=${encodeURIComponent(path)}`,

  // 股票
  getStocks: (params?: any) => instance.get("/admin/stocks", { params }),
  fetchStocks: () => instance.post("/admin/fetch-stocks", null, { timeout: 0 }),
  deleteStock: (id: number) => instance.delete(`/admin/stocks/${id}`),

  // 测试
  getTestCases: () => instance.get("/admin/test/case_list"),
  addTestCase: (data: any) => instance.post("/admin/test/case", data),
  updateTestCase: (id: number, data: any) => instance.put(`/admin/test/case/${id}`, data),
  deleteTestCase: (id: number) => instance.delete(`/admin/test/case/${id}`),
  runTestCase: (case_id: number) => instance.post("/admin/test/run_case", { case_id }),

  // 自动化
  runAutomation: (data: any) => instance.post("/admin/automation/run", data),
  stopAutomation: (data: any) => instance.post("/admin/automation/stop", data),

  // RSS
  fetchRss: () => instance.post("/admin/rss/fetch-now")
}

export default api