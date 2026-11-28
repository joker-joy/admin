// import { createRouter, createWebHistory } from "vue-router"

// const router = createRouter({
//   history: createWebHistory(),
//   routes: [
//     { path: "/", redirect: "/login" },
//     { path: "/login", component: () => import("./views/Login.vue") },
//     { path: "/admin", component: () => import("./views/Admin.vue") },
//     { path: "/test11", component: () => import("./components/11.vue") },
//     { path: "/h5", component: () => import("./views/H5.vue") } 
//   ]
// })

// router.beforeEach((to) => {
//   if (to.path.startsWith("/admin")) {
//     const token = localStorage.getItem("token")
//     if (!token || !token.endsWith(":admin")) return "/login"
//   }
// })
// export default router


import { createRouter, createWebHistory } from "vue-router"

// 核心：利用 Vite 扫描 components 下所有的 .vue 文件
const modules = import.meta.glob('../components/*.vue')

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/login" },
    { path: "/login", component: () => import("./views/Login.vue") },
    { path: "/admin", component: () => import("./views/Admin.vue") },
    
    // 原有的 H5 路由保留（万一你以后还要用数据库里的 JSON 呢）
    { path: "/h5", component: () => import("./views/H5.vue") },

    // 👇 新增：直接预览 components 下的文件路由
    {
      path: '/component-preview/:page_key',
      component: () => import('./components/ComponentPreview.vue') // 我们需要建一个中转页
    }
  ]
})
export default router