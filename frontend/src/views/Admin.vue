<template>
  <div class="layout">
    <!-- 左侧菜单栏 -->
    <div class="sidebar">
      <div class="logo">
        <el-icon><Monitor /></el-icon> 管理中台
      </div>
      <el-menu :default-active="activeMenu" @select="handleSelect" background-color="#1d2b42" text-color="#aeb9c8" active-text-color="#fff">
        <template v-for="item in menuConfig" :key="item.index">
          <!-- 没有 children，渲染为普通菜单 -->
          <el-menu-item v-if="!item.children" :index="item.index">
            <el-icon><component :is="item.icon" /></el-icon> {{ item.title }}
          </el-menu-item>
          
          <!-- 有 children，渲染为下拉菜单 -->
          <el-sub-menu v-else :index="item.index">
            <template #title>
              <el-icon><component :is="item.icon" /></el-icon> {{ item.title }}
            </template>
            <el-menu-item v-for="child in item.children" :key="child.index" :index="child.index">
              {{ child.title }}
            </el-menu-item>
          </el-sub-menu>
        </template>
      </el-menu>
    </div>

    <!-- 右侧主区域 -->
    <div class="main">
      <!-- 顶栏 -->
      <div class="header">
        <el-breadcrumb separator="/">
          <el-breadcrumb-item>首页</el-breadcrumb-item>
          <!-- 自动根据配置计算面包屑 -->
          <el-breadcrumb-item v-for="(title, index) in breadcrumbList" :key="index">{{ title }}</el-breadcrumb-item>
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
          <el-button size="small" type="primary" @click="fetchRss" style="margin-right:20px">获取资讯</el-button>
          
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
        <!-- 动态渲染对应的视图组件 -->
        <component :is="currentViewComponent" v-if="currentViewComponent" :key="activeMenu" :subModule="activeMenu" @update:subModule="(val: string) => activeMenu = val" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from "vue"
import { useRouter } from "vue-router"
import { ElMessage } from "element-plus"
import api from "../utils/api"

import { Odometer, DataLine, Grid, Cpu, Setting, Monitor, Moon } from "@element-plus/icons-vue"

import Dashboard from "./Stock.vue"
import Config from "./config.vue"
import GenericDataTable from "./GenericDataTable.vue"
import Automation from "./Automation.vue"
import Settings from "./Settings.vue"
import Test from "./Test.vue"

const menuConfig = [
  { index: "dashboard", title: "仪表盘", icon: Odometer, component: Dashboard },
  { index: "test", title: "测试管理", icon: DataLine, children: [
      { index: "test_list", title: "用例列表", component: Test },
      { index: "test_type", title: "用例区块", component: Test },
      { index: "test_material", title: "用例生成", component: Test },
  ]},
  { index: "config", title: "模块管理", icon: DataLine, children: [
      { index: "config_list", title: "H5页面列表", component: Config },
      { index: "config_material", title: "组件素材库", component: Config },
      { index: "config_assemble", title: "页面配置", component: Config },
  ]},
  { index: "data", title: "数据管理", icon: Grid, children: [
      { index: "learn", title: "故事", component: GenericDataTable },
      { index: "novel", title: "资料", component: GenericDataTable },
      { index: "video", title: "影视", component: GenericDataTable },
      { index: "gallery", title: "图库", component: GenericDataTable },
      { index: "star", title: "明星", component: GenericDataTable },
  ]},
  { index: "automation", title: "自动化工具", icon: Cpu, component: Automation },
  { index: "settings", title: "系统设置", icon: Setting, component: Settings },
]

const router = useRouter()
const activeMenu = ref(localStorage.getItem("admin_active_menu") || "dashboard")

const currentViewComponent = computed(() => {
  for (const item of menuConfig) {
    if (item.index === activeMenu.value) return item.component
    if (item.children) {
      const child = item.children.find(c => c.index === activeMenu.value)
      if (child) return child.component
    }
  }
  return null
})

const breadcrumbList = computed(() => {
  for (const item of menuConfig) {
    if (item.index === activeMenu.value) return [item.title]
    if (item.children) {
      const child = item.children.find(c => c.index === activeMenu.value)
      if (child) return [item.title, child.title]
    }
  }
  return []
})

function handleSelect(index: string) {
  activeMenu.value = index
}

const currentUserId = ref(1) 
const bgUrl = ref("") 
const bgUrlInput = ref("") 
const currentAvatar = ref("https://cube.elemecdn.com/3/7c/3ea6beec64369c2642b92c6726f1epng.png")
const defaultPink = "linear-gradient(135deg, #fce3ec 0%, #ffc0cb 100%)"

const contentStyle = computed(() => {
  if (!bgUrl.value) return { background: defaultPink }
  return {
    backgroundImage: `url(${bgUrl.value})`,
    backgroundSize: 'cover',
    backgroundPosition: 'center',
    backgroundRepeat: 'no-repeat'
  }
})

async function applyBackground() {
  let url = bgUrlInput.value.trim()
  if (/^[a-zA-Z]:\\/.test(url)) {
    url = "file:///" + url.replace(/\\/g, "/")
  }
  bgUrl.value = url
  try {
    await api.updateUser(currentUserId.value, { bg_image: url })
    ElMessage.success("背景已更新")
  } catch (e) {
    ElMessage.error("背景保存失败")
  }
}

function handleCommand(command: string) {
  if (command === "logout") {
    localStorage.clear()
    router.push("/login")
  }
}

const currentNews = ref<any>(null)
let newsList = ref<any[]>([])
let newsTimer: any = null

async function initNews() {
  try {
    const res = await api.getDataList("rss")
    if (res.data && res.data.length > 0) {
      newsList.value = res.data
      currentNews.value = newsList.value[0]
      if (newsTimer) clearInterval(newsTimer)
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
    await api.fetchRss()
    ElMessage.success("获取成功")
    await initNews()
  } catch (e: any) {
    ElMessage.warning(e?.response?.data?.detail || "获取失败")
  }
}

watch(activeMenu, (newVal) => {
  localStorage.setItem("admin_active_menu", newVal)
})

onMounted(async () => {
  try {
    const res = await api.getUsers()
    const me = res.data.find((u: any) => u.username === "admin")
    initNews() 
    if (me) {
      currentUserId.value = me.id
      if (me.avatar) currentAvatar.value = me.avatar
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
.sidebar { width: 220px; background-color: #1d2b42; display: flex; flex-direction: column; color: #fff; z-index: 100; height: 100%; overflow-y: auto; }
.sidebar::-webkit-scrollbar { width: 0px; }
.logo { height: 60px; line-height: 60px; padding-left: 20px; font-size: 18px; font-weight: bold; display: flex; align-items: center; gap: 8px; }
.main { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
.header { height: 60px; backdrop-filter: blur(8px); display: flex; align-items: center; justify-content: space-between; padding: 0 12px; }
.header-right { display: flex; align-items: center; }
.content { padding: 12px; overflow-y: auto; flex: 1; }

.news-ticker { width: 700px; margin-right: 15px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.news-ticker a { color: red; text-decoration: none; font-size: 14px; text-align: center; display: block; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.5s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>