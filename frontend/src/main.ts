
import { createApp } from "vue"
import { createPinia } from "pinia"
import ElementPlus from "element-plus"
import "element-plus/dist/index.css"
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from "./App.vue"
import router from "./router"
import "./style.css"

// 👇 全量引入 Vant
import Vant from "vant"
import "vant/lib/index.css"

const app = createApp(App)

for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.use(createPinia())
   .use(router)
   .use(ElementPlus)
   .use(Vant) // 全量注册 Vant，所有的 van-xxx 都能直接用
   .mount("#app")

