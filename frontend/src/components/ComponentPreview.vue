<template>
  <div>
    <!-- 如果组件加载成功，就渲染它 -->
    <component :is="dynamicComponent" v-if="dynamicComponent" />
    
    <!-- 如果没找到文件，给个提示 -->
    <div v-else style="text-align: center; margin-top: 100px; font-size: 18px; color: #999;">
      找不到对应的 Vue 文件 (components/{{ route.params.page_key }}.vue)
    </div>
  </div>
</template>

<script setup>
import { ref, shallowRef, watch } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const dynamicComponent = shallowRef(null)

// 👇 核心修复：因为当前文件就在 components 下，所以用 ./ 匹配同级文件
const modules = import.meta.glob('./*.vue')

async function loadComponent(pageKey) {
  // 拼接出我们要找的文件路径，比如 './home.vue'
  const targetPath = `./${pageKey}.vue`
  
  // 为了防止它把自己也当成页面加载了，排除自己
  if (pageKey === 'ComponentPreview') {
    console.warn('不能预览中转页自身')
    dynamicComponent.value = null
    return
  }
  
  if (modules[targetPath]) {
    // 如果文件存在，动态加载并挂载
    const module = await modules[targetPath]()
    dynamicComponent.value = module.default
  } else {
    dynamicComponent.value = null
    console.error('未找到对应的组件文件:', targetPath)
  }
}

// 监听路由参数变化
watch(() => route.params.page_key, (newVal) => {
  if (newVal) loadComponent(newVal)
}, { immediate: true })
</script>