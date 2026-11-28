<template>
  <div class="h5-page">
    <van-tabs active="active">
      <van-tab title="标签 1" />
      <van-tab title="标签 2" />
      <van-tab title="标签 3" />
      <van-tab title="标签 4" />
    </van-tabs>
    <van-tabs active="active">
      <van-tab title="标签 1" />
      <van-tab title="标签 2" />
      <van-tab title="标签 3" />
      <van-tab title="标签 4" />
    </van-tabs>
    <van-grid :gutter="10">
    <van-grid-item icon="photo-o" text="文字" />
    </van-grid>
    <van-tabbar>
      <van-tabbar-item icon="home-o">首页</van-tabbar-item>
      <van-tabbar-item icon="search">搜索</van-tabbar-item>
      <van-tabbar-item icon="friends-o">好友</van-tabbar-item>
      <van-tabbar-item icon="setting-o">设置</van-tabbar-item>
    </van-tabbar>
    <van-nav-bar title="标题" leftText="返回" rightText="按钮" leftArrow />
  </div>
</template>

<script setup>
import { ref } from 'vue'
</script>

<style scoped>
.h5-page {
  min-height: 100vh;
  background-color: #f7f8fa;
}
</style>
