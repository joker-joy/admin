<template>
  <div class="h5-page">
    <van-nav-bar
      title="标题"
      left-text="返回"
      left-arrow
      @click-left="onClickLeft"
    />

    <h2 style="text-align: center; margin-top: 20px;">H5 工具箱</h2>
    
    <!-- 强行测试基础图标是否能渲染 -->
    <div style="text-align: center; margin: 10px 0;">
      <van-icon name="search" size="24" />
      <span style="margin-left: 5px;">基础图标测试</span>
    </div>

    <van-grid :column-num="4" :gutter="10" clickable>
      <van-grid-item
        v-for="tool in toolList"
        :key="tool.id"
        @click="openTool(tool.link)"
      >
        <!-- 把图标写在插槽里，最稳妥 -->
        <template #icon>
          <van-icon :name="tool.icon" size="28" />
        </template>
        <template #text>
          <span style="font-size: 12px;">{{ tool.name }}</span>
        </template>
      </van-grid-item>
    </van-grid>
    <van-tabs v-model:active="active">
      <van-tab title="标签 1">内容 1</van-tab>
      <van-tab title="标签 2">内容 2</van-tab>
      <van-tab title="标签 3">内容 3</van-tab>
      <van-tab title="标签 4">内容 4</van-tab>
    </van-tabs>

  </div>
</template>

<script setup>
const toolList = [
  { id: 1, icon: "search", name: "热点采集", link: "https://www.baidu.com" },
  { id: 2, icon: "photo-o", name: "图片工具", link: "https://www.baidu.com" },
  { id: 3, icon: "edit", name: "文案生成", link: "https://www.baidu.com" },
  { id: 4, icon: "play-circle-o", name: "浏览器任务", link: "https://www.baidu.com" },
  { id: 8, icon: "search", name: "热点采集", link: "https://www.baidu.com" },
  { id: 5, icon: "photo-o", name: "图片工具", link: "https://www.baidu.com" },
  { id: 6, icon: "edit", name: "文案生成", link: "https://www.baidu.com" },
  { id: 7, icon: "play-circle-o", name: "浏览器任务", link: "https://www.baidu.com" }
]


const onClickLeft = () => {
  // 方案 1：如果你有历史记录，直接返回上一页
  if (window.history.state?.back) {
    router.back()
  } else {
    // 方案 2：如果是直接进入的当前页面没有上一页，就返回首页
    showToast('已在首页')
    // router.push('/h5/home') // 如果有专门的首页路径可以解开注释
  }
}


const openTool = (url) => {
  window.open(url, "_blank")
}
</script>

<style scoped>
.h5-page {
  min-height: 100vh;
  background-color: #f7f8fa;
}
</style>