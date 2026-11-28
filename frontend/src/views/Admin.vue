<template>
  <div class="layout">
    <!-- 左侧菜单栏 -->
    <div class="sidebar">
      <div class="logo">
        <el-icon><Monitor /></el-icon> 管理中台
      </div>
      <el-menu :default-active="activeMenu" @select="handleSelect" @open="handleOpen" background-color="#1d2b42" text-color="#aeb9c8" active-text-color="#fff">
        <el-menu-item index="dashboard"><el-icon><Odometer /></el-icon> 仪表盘</el-menu-item>
        
        <el-sub-menu index="config">
          <template #title><el-icon><DataLine /></el-icon> 模块管理</template>
          <el-menu-item index="config_list">H5页面列表</el-menu-item>
          <el-menu-item index="config_type">类型管理</el-menu-item>
          <el-menu-item index="config_material">组件素材库</el-menu-item>
          <el-menu-item index="config_assemble">页面配置</el-menu-item>
        </el-sub-menu>
        
        <el-sub-menu index="data">
          <template #title ><el-icon><Grid /></el-icon> 数据管理</template>
          <el-menu-item index="learn">故事</el-menu-item>
          <el-menu-item index="novel">资料</el-menu-item>
          <el-menu-item index="video">影视</el-menu-item>
          <el-menu-item index="gallery">图库</el-menu-item>
          <el-menu-item index="star">明星</el-menu-item>
        </el-sub-menu>
        <el-menu-item index="automation"><el-icon><Cpu /></el-icon> 自动化工具</el-menu-item>
        <el-menu-item index="settings"><el-icon><Setting /></el-icon> 系统设置</el-menu-item>
      </el-menu>
    </div>

    <!-- 右侧主区域 -->
    <div class="main">
      <!-- 顶栏 -->
      <div class="header">
        <el-breadcrumb separator="/">
          <el-breadcrumb-item>首页</el-breadcrumb-item>
          <el-breadcrumb-item>{{ breadcrumbTitle }}</el-breadcrumb-item>
        </el-breadcrumb>
        
        <div class="header-right">
          
          <!-- 轮播新闻区 -->
          <Transition name="fade" mode="out-in">
            <div v-if="currentNews" class="news-ticker" :key="currentNews.id">
              <a :href="currentNews.content" target="_blank" :title="currentNews.name">
                {{ currentNews.name }}
              </a>
            </div>
          </Transition>
          <!-- 铃铛开关 -->
          <el-button size="small" type="primary" @click="fetchRss" style="margin-right:20px">获取资讯</el-button>
          <!-- <el-icon size="18" style="margin-right: 20px; cursor: pointer;" @click="showTicker = !showTicker"><Bell v-if="showTicker" /><MuteNotification v-else /></el-icon> -->
          <el-popover placement="bottom-end" :width="320" trigger="click" :teleported="true" popper-style="z-index: 9999;">
            <template #reference>
              <el-icon size="18" style="margin-right: 20px; cursor: pointer; color: #666;"><Moon /></el-icon>
            </template>
            <div>
              <p style="margin-bottom: 8px; font-size: 13px; color: #666;">输入背景图地址（留空则使用默认粉色）</p>
              <el-input v-model="bgUrlInput" placeholder="如 https://... 或 D:\image.jpg" @keyup.enter="applyBackground" clearable>
                <template #append>
                  <el-button @click="applyBackground">确认</el-button>
                </template>
              </el-input>
            </div>
          </el-popover>

          <!-- 右上角：头像下拉菜单 -->
          <el-dropdown @command="handleCommand">
            <span class="el-dropdown-link" style="display: flex; align-items: center; cursor: pointer; width: 70px;">
              <el-avatar :size="32" :src="currentAvatar" />
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>

      <!-- 内容区，背景图绑在这里 -->
      <div class="content" :style="contentStyle">
        <!-- 1. 仪表盘视图 -->
        <div v-show="activeMenu === 'dashboard'">
          <Dashboard />
        </div>

        <div v-show="['config_type', 'config_material', 'config_assemble', 'config_list'].includes(activeMenu)">
          <Config :subModule="activeMenu" @update:subModule="(val) => activeMenu = val" />
        </div>

        <div v-show="activeMenu === 'automation'">
          <Automation />
        </div>

        <div v-show="activeMenu === 'settings'">
          <Settings />
        </div>

        <!-- 3. 通用数据列表 -->
        <GenericDataTable 
          v-show="['learn', 'novel', 'video', 'gallery', 'star'].includes(activeMenu)"  
          :moduleKey="activeMenu" 
          @navigate="handleNavigate" 
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch} from "vue"
import { useRouter } from "vue-router"
import { ElMessage } from "element-plus"
import api from "../utils/api"
import Dashboard from "./Dashboard.vue"
import Config from "./config.vue"
import GenericDataTable from "./GenericDataTable.vue"
import Automation from "./Automation.vue"
import Settings from "./Settings.vue"

const router = useRouter()
const activeMenu = ref(localStorage.getItem("admin_active_menu") || "dashboard")

// 当前登录用户的 ID（假设是 admin，动态获取更稳）
const currentUserId = ref(1) 

// ================== 背景图逻辑 ==================
const bgUrl = ref("") // 当前背景图
const bgUrlInput = ref("") // 弹窗输入框
const currentAvatar = ref("https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png")

// 默认粉色
const defaultPink = "linear-gradient(135deg, #fce3ec 0%, #ffc0cb 100%)"

const contentStyle = computed(() => {
  // 如果用户设置了图，用图，否则用粉色渐变
  if (!bgUrl.value) return { background: defaultPink }
  return {
    backgroundImage: `url(${bgUrl.value})`,
    backgroundSize: 'cover',
    backgroundPosition: 'center',
    backgroundRepeat: 'no-repeat'
  }
})

// 应用背景图并更新数据库
async function applyBackground() {
  let url = bgUrlInput.value.trim()
  
  // 处理 Windows 本地绝对路径
  if (/^[a-zA-Z]:\\/.test(url)) {
    url = "file:///" + url.replace(/\\/g, "/")
  }
  
  bgUrl.value = url
  
  try {
    // 调用你现有的更新用户接口，存下背景图字段
    await api.put(`/admin/users/${currentUserId.value}`, { 
      bg_image: url 
    })
    ElMessage.success("背景已更新")
  } catch (e) {
    ElMessage.error("背景保存失败")
  }
}


// 面包屑动态显示
const breadcrumbTitle = computed(() => {
  const map: Record<string, string> = {
    dashboard: "仪表盘",
    config_type: "模块管理 / 类型管理",
    config_material: "模块管理 / 组件素材库",
    config_assemble: "模块管理 / H5页面配置",
    config_list: "模块管理 / H5页面列表",
    learn: "数据管理 / 故事",
    novel: "数据管理 / 资料",
    video: "数据管理 / 影视",
    gallery: "数据管理 / 图库",
    star: "数据管理 / 明星",
    automation: "自动化工具",
    settings: "系统设置"
  }
  return map[activeMenu.value] || "首页"
})

function handleSelect(index: string) {
  activeMenu.value = index
}

function handleOpen(index: string) {
  const menuMap: Record<string, string[]> = {
    'data': ['learn', 'novel', 'video', 'gallery', 'star'],
    'config': ['config_list', 'config_assemble',  'config_type', 'config_material']
  }
  if (menuMap[index]) {
    const subMenus = menuMap[index]
    if (!subMenus.includes(activeMenu.value)) {
      activeMenu.value = subMenus[0]
    }
  }
}

function handleCommand(command: string) {
  if (command === "logout") {
    localStorage.clear()
    router.push("/login")
  }
}

function handleNavigate(moduleKey: string, id: number) {
  activeMenu.value = moduleKey
}



const currentNews = ref<any>(null)
let newsList = ref<any[]>([])
let newsTimer: any = null

// 请求现有接口，拿到数据并开启轮播
async function initNews() {
  try {
    const res: any = await api.get("/admin/data/rss")
    if (res.data && res.data.length > 0) {
      newsList.value = res.data
      currentNews.value = newsList.value[0]

      // 👇 关键：先清掉上一次的定时器，防止叠加
      if (newsTimer) {
        clearInterval(newsTimer)
        newsTimer = null
      }

      newsTimer = setInterval(() => {
        if (newsList.value.length === 0) return
        const pool = Math.random() < 0.7 ? newsList.value.slice(0, 50) : newsList.value
        const randomIndex = Math.floor(Math.random() * pool.length)
        currentNews.value = pool[randomIndex]
      }, 5000)
    }
  } catch (e) {
    console.error("获取新闻展示失败", e)
  }
}

async function fetchRss() {
  try {
    await api.post("/admin/rss/fetch-now")
    ElMessage.success("获取成功")
    await initNews()          // 👈 加 await，保证顺序，也方便排查
  } catch (e: any) {
    ElMessage.warning(e?.response?.data?.detail || "获取失败")
  }
}

// 监听菜单变化，每次点击左侧菜单，就存进浏览器缓存
watch(activeMenu, (newVal) => {
  localStorage.setItem("admin_active_menu", newVal)
})



// 页面初始化时，拉取用户信息
onMounted(async () => {
  try {
    const res: any = await api.get("/admin/users")
    // 假设当前登录的是 admin
    const me = res.data.find((u: any) => u.username === "admin")
    initNews() 
    if (me) {
      currentUserId.value = me.id
      if (me.avatar) currentAvatar.value = me.avatar
      // 👇 核心：从数据库读取背景图
      if (me.bg_image) {
        bgUrl.value = me.bg_image
        bgUrlInput.value = me.bg_image
      }
    }
  } catch (e) {
    console.error("获取用户信息失败", e)
  }
})
</script>

<style scoped>

.layout { display: flex; height: 100vh; overflow: hidden; }


.sidebar { 
  width: 220px; 
  background-color: #1d2b42; 
  display: flex; 
  flex-direction: column; 
  color: #fff; 
  z-index: 100; 
  height: 100%;
  overflow-y: auto;
}

.sidebar::-webkit-scrollbar {
  width: 0px;
}
.logo { 
  height: 60px; 
  line-height: 60px; 
  padding-left: 20px; 
  font-size: 18px; 
  font-weight: bold; 
  display: flex; 
  align-items: center; 
  gap: 8px; 
}

/* 右侧主区域 */
.main { flex: 1; display: flex; flex-direction: column; overflow: hidden; }

.header { 
  height: 60px; 
  backdrop-filter: blur(8px); 
  display: flex; 
  align-items: center; 
  justify-content: space-between; 
  padding: 0 12px;  
}
.header-right { display: flex; align-items: center; }

.content { 
  padding: 12px; 
  overflow-y: auto; 
  flex: 1; 
}

/* ================= 轮播新闻样式 ================= */
.news-ticker {
  width: 700px;
  margin-right: 15px;
  white-space: nowrap;      /* 强制单行 */
  overflow: hidden;         /* 超出隐藏 */
  text-overflow: ellipsis;  /* 省略号 */
}

.news-ticker a {
  color: red;               /* 红色字体 */
  text-decoration: none;
  font-size: 14px;
  text-align: center;         /* 靠左 */
  display: block;
}

/* 淡入淡出动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.5s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>