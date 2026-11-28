<template>
  <div class="login-container">
    <!-- 左侧 Banner -->
    <div class="left-banner">
      <div class="banner-mask"></div>
      <div class="banner-content">
        <h1>飞小怪Fly</h1>
        <p style="margin-top: 70px;">西红柿不去想橘子的事情🐱‍🏍</p>
      </div>
    </div>

    <!-- 右侧表单 -->
    <div class="right-form">
      <div class="form-box">
        <h2 style="text-align:center; transition: all 0.3s;">{{ isLogin ? '账号登录' : '账号注册' }}</h2>
        
        <el-form :model="form" style="margin-top: 30px;" @submit.prevent="submit">
          <el-form-item>
            <el-input 
              v-model="form.username" 
              placeholder="用户名" 
              size="large" 
              @keyup.enter="submit" 
            />
          </el-form-item>
          <el-form-item>
            <el-input 
              v-model="form.password" 
              type="password" 
              placeholder="密码" 
              show-password 
              size="large" 
              @keyup.enter="submit" 
            />
          </el-form-item>
          
          <!-- 炫酷的渐变登录按钮 -->
          <el-button 
            class="glow-btn"
            :loading="loading"
            size="large" 
            style="width:100%; margin-top: 10px; border: none;" 
            @click="submit"
          >
            {{ loading ? '处理中...' : (isLogin ? '登 录' : '注 册') }}
          </el-button>
        </el-form>
        
        <div class="toggle-text" @click="isLogin = !isLogin">
          {{ isLogin ? '没有账号？立即注册' : '已有账号？去登录' }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from "vue"
import { useRouter } from "vue-router"
import { ElMessage } from "element-plus"
import api from "../utils/api"

const router = useRouter()
const isLogin = ref(true)
const loading = ref(false)
const form = reactive({ username: "", password: "" })

async function submit() {
  if (!form.username || !form.password) return ElMessage.warning("请输入账号密码")
  if (loading.value) return 

  loading.value = true

  try {
    if (isLogin.value) {
      const res: any = await api.post("/auth/login", form)
      localStorage.setItem("token", res.data.token)
      
      ElMessage.success("登录成功")
      setTimeout(() => {
        if (res.data.role === "admin") router.push("/admin")
        else router.push("/h5/home")
      }, 500)
    } else {
      await api.post("/auth/register", form)
      ElMessage.success("注册成功，请登录")
      isLogin.value = true
      loading.value = false
    }
  } catch (error) {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  height: 100vh;
  overflow: hidden;
}

/* 左侧动效背景 */
.left-banner {
  flex: 1;
  background-image: url('https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=2072&auto=format&fit=crop');
  background-size: cover;
  background-position: center;
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
}

/* 遮罩层：为了让白色的文字在复杂的背景图上依然清晰可见 */
.banner-mask {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(29, 43, 66, 0.6); /* 深蓝色半透明遮罩 */
  z-index: 1;
}

/* 文字内容层 */
.banner-content {
  position: relative;
  z-index: 2;
  color: #fff;
  text-align: center;
  animation: slideUp 0.8s ease-out;
}

.banner-content h1 {
  font-size: 42px;
  letter-spacing: 2px;
  margin-bottom: 15px;
  text-shadow: 0 2px 10px rgba(0,0,0,0.3);
}

.banner-content p {
  font-size: 18px;
  opacity: 0.9;
  letter-spacing: 1px;
}

.right-form {
  width: 500px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  box-shadow: -10px 0 20px rgba(0,0,0,0.05);
  z-index: 10;
}

.form-box {
  width: 320px;
  animation: slideUp 0.5s ease-out;
}

@keyframes slideUp {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

.toggle-text {
  text-align: center;
  margin-top: 15px;
  color: #409EFF;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.3s;
}

.toggle-text:hover {
  color: #1d2b42;
  text-decoration: underline;
}

/* 炫酷流光按钮 */
.glow-btn {
  background: linear-gradient(90deg, #409EFF, #1d2b42, #409EFF);
  background-size: 200% auto;
  color: #fff;
  transition: all 0.3s;
  animation: shine 3s linear infinite;
}

@keyframes shine {
  to {
    background-position: 200% center;
  }
}

.glow-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 15px rgba(64, 158, 255, 0.4);
}

/* 适配移动端屏幕 */
@media (max-width: 768px) {
  .left-banner {
    display: none;
  }
  .right-form {
    width: 100%;
  }
}
</style>