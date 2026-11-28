<template>
  <div class="auth-layout">
    <div class="left-banner">
      <h1>H5 配置中台</h1>
      <p>高效管理你的数据与页面</p>
    </div>
    <div class="right-form">
      <slot />
    </div>
  </div>
</template>
<style scoped>
.auth-layout { display: flex; height: 100vh; }
.left-banner { flex: 1; background: linear-gradient(135deg, #1d2b42 0%, #409EFF 100%); color: #fff; display: flex; flex-direction: column; justify-content: center; align-items: center; }
.right-form { width: 500px; display: flex; align-items: center; justify-content: center; background: #fff; }
</style>
