<template>
  <div class="automation">
    <!-- ================= 左栏：Python 任务 ================= -->
    <div class="card left-panel">
      <div class="panel-header">
        <div class="panel-title"><el-icon><FolderOpened /></el-icon> Python 任务</div>
        
        <!-- 靠右对齐的控制区 -->
        <div class="global-controls">
          <el-input v-model="globalArgs" placeholder="请输入类型如：yingshi" size="small" style="width: 160px;" clearable />
          <el-button type="danger" size="small" plain @click="stopAllPython">强制停止</el-button>
          <el-button type="primary" size="small" @click="openPyAdd">+ 新增</el-button>
        </div>
      </div>

      <!-- 分组小标题 + 纯按钮平铺 -->
      <div v-for="(group, index) in scriptGroups" :key="index" class="group-section">
        <div class="group-title">{{ group.title }}</div>
        <div class="btn-container">
          <el-button v-for="task in group.tasks" :key="task.key":type="task.btnType" plain @click="runScript(task)":loading="runningKey === task.key">
            {{ task.name }}
          </el-button>
        </div>
      </div>
    </div>

    <!-- ================= 右栏：命令任务 ================= -->
    <div class="card right-panel">
      <div class="panel-header">
        <div class="panel-title"><el-icon><Monitor /></el-icon> 命令任务</div>
        <el-button type="primary" size="small" @click="openCmdAdd">+ 新增</el-button>
      </div>

      <div class="cmd-list">
        <div v-for="task in cmdTasks" :key="task.id" class="cmd-item">
          <div class="cmd-item-header">
             <span class="cmd-item-name">{{ task.name }}</span>
          </div>

          <!-- 按钮与参数横向并排 -->
          <div class="cmd-action-row">
            <el-button type="primary" plain @click="runCmd(task)" :loading="runningCmdId === task.id">运行</el-button>
            <div v-if="getTaskVars(task.command).length" class="task-vars">
              <div v-for="(v, idx) in getTaskVars(task.command)" :key="idx" class="var-item">
                <el-input v-model="task.varValues[v.key]" :placeholder="'输入' + v.label" size="small" style="width: 120px" />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 弹窗部分保持不变 -->
    <el-dialog v-model="pyDialog" title="新增 Python 任务" width="400px">
      <el-form label-width="70px">
        <el-form-item label="名称"><el-input v-model="pyForm.name" placeholder="显示名称" /></el-form-item>
        <el-form-item label="路径"><el-input v-model="pyForm.path" placeholder="D:\...\xxx.py" /></el-form-item>
        <el-form-item label="分组">
          <el-select v-model="pyForm.group" filterable allow-create default-first-option placeholder="选择或输入新分组" style="width: 100%">
            <el-option v-for="g in scriptGroups" :key="g.title" :label="g.title" :value="g.title" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pyDialog = false">取消</el-button>
        <el-button type="primary" @click="savePyAdd">确认</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="cmdDialog" title="新增命令任务" width="480px">
      <el-form label-width="80px">
        <el-form-item label="名称"><el-input v-model="cmdForm.name" placeholder="如: m3u8下载" /></el-form-item>
        <el-form-item label="目录"><el-input v-model="cmdForm.work_dir" placeholder="运行目录" /></el-form-item>
        <el-form-item label="指令">
          <el-input v-model="cmdForm.command" type="textarea" :rows="2" placeholder='如：N_m3u8DL-RE "{{}}" --thread-count 16 --{{}}.mp4' />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="cmdDialog = false">取消</el-button>
        <el-button type="primary" @click="saveCmdAdd">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue"
import { ElMessage } from "element-plus"
import { FolderOpened, Monitor } from "@element-plus/icons-vue"
import api from "../utils/api"

const runningKey = ref("")
const runningCmdId = ref("")
const globalArgs = ref("")

const scriptGroups = ref([
  { 
    title: "system (系统环境)", 
    tasks: [{ key: "edge_port", name: "启动调试浏览器", path: "D:\\Fly\\python\\robotization\\edge_port.py", btnType: "primary" }] 
  },
  { 
    title: "wechat (腾讯)", 
    tasks: [{ key: "wechat", name: "微信视频号", path: "D:\\Fly\\python\\robotization\\wechat\\wechat.py", btnType: "success" }] 
  },
  { 
    title: "touTiao (头条自动化)", 
    tasks: [
      { key: "image", name: "批量生成封面", path: "D:\\Fly\\python\\robotization\\toutiao\\image.py", btnType: "success" },
      { key: "news", name: "自动化上传头条", path: "D:\\Fly\\python\\robotization\\toutiao\\news.py", btnType: "warning" },
      { key: "delete", name: "自动化删除头条", path: "D:\\Fly\\python\\robotization\\toutiao\\delete.py", btnType: "warning" }
    ]
  },
  { 
    title: "stock (股票)", 
    tasks: [{ key: "gupiao", name: "股票数据", path: "D:\\Fly\\python\\robotization\\stock\\gupiao.py", btnType: "success" }] 
  }
])

const pyDialog = ref(false)
const pyForm = ref({ name: "", path: "", group: "" })

function openPyAdd() {
  pyForm.value = { name: "", path: "", group: "" }
  pyDialog.value = true
}

function savePyAdd() {
  const f = pyForm.value
  if (!f.name || !f.path || !f.group) return ElMessage.warning("请填完所有字段")
  let g = scriptGroups.value.find(x => x.title === f.group)
  if (!g) {
    g = { title: f.group, tasks: [] }
    scriptGroups.value.push(g)
  }
  g.tasks.push({ key: "py_" + Date.now(), name: f.name, path: f.path, btnType: "primary" })
  pyDialog.value = false
  ElMessage.success("已新增")
}

async function runScript(task: any) {
  runningKey.value = task.key
  try {
    const res: any = await api.post("/admin/automation/run", { script_path: task.path, args: globalArgs.value })
    ElMessage.success(res.msg)
  } catch { ElMessage.error("启动失败") } 
  finally { runningKey.value = "" }
}

async function stopAllPython() {
  const allTasks: any[] = []
  scriptGroups.value.forEach(g => g.tasks.forEach(t => allTasks.push(t)))
  for (const task of allTasks) {
    try { await api.post("/admin/automation/stop", { script_path: task.path }) } catch (e) {}
  }
  ElMessage.success("已尝试停止全部 Python 任务")
}

// ================= 右侧数据 =================
const cmdTasks = ref<any[]>([
  {
    id: "cmd_1",
    name: "m3u8下载",
    work_dir: "C:\\Users\\chameleon\\AppData\\Local\\Microsoft\\WinGet\\Packages\\nilaoda.N_m3u8DL-RE_Microsoft.Winget.Source_8wekyb3d8bbwe",
    command: 'N_m3u8DL-RE.exe {{链接}} --thread-count 16 --save-dir "D:/Fly" --save-name {{名称}}.mp4',
    varValues: {}
  }
])

const cmdDialog = ref(false)
const cmdForm = ref({ name: "", work_dir: "", command: "" })

function openCmdAdd() {
  cmdForm.value = { name: "", work_dir: "", command: "" }
  cmdDialog.value = true
}

function saveCmdAdd() {
  const f = cmdForm.value
  if (!f.name || !f.work_dir || !f.command) return ElMessage.warning("请填完所有字段")
  cmdTasks.value.push({ id: "cmd_" + Date.now(), ...f, varValues: {} })
  cmdDialog.value = false
  ElMessage.success("已新增")
}

function getTaskVars(command: string) {
  const vars: { key: string; label: string }[] = []
  let emptyCount = 0
  const matches = command.match(/\{\{(.*?)\}\}/g) || []
  matches.forEach((m: string) => {
    const inner = m.replace(/[{}]/g, "").trim()
    if (inner) {
      vars.push({ key: inner, label: inner })
    } else {
      emptyCount++
      vars.push({ key: `__empty_${emptyCount}`, label: `变量${emptyCount}` })
    }
  })
  return vars
}

async function runCmd(task: any) {
  let command = task.command
  let emptyIndex = 0
  const missing: string[] = []
  
  command = command.replace(/\{\{(.*?)\}\}/g, (match: string, inner: string) => {
    inner = inner.trim()
    let val = ""
    if (inner) {
      val = (task.varValues[inner] || "").trim()
      if (!val) missing.push(inner)
    } else {
      emptyIndex++
      val = (task.varValues[`__empty_${emptyIndex}`] || "").trim()
      if (!val) missing.push(`变量${emptyIndex}`)
    }
    return val
  })

  if (missing.length > 0) return ElMessage.warning("请填写: " + missing.join(", "))

  runningCmdId.value = task.id
  try {
    const res: any = await api.post("/admin/automation/run", {
      work_dir: task.work_dir,
      command: command,
      task_id: task.id
    })
    ElMessage.success(res.msg)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || "启动失败")
  } finally { runningCmdId.value = "" }
}
</script>

<style scoped>
/* 6:4 布局 */
.automation { display: flex; gap: 16px; align-items: flex-start; }
.card { padding: 20px; border-radius: 6px; background: rgba(255,255,255,0.04); min-height: 550px; box-sizing: border-box; }
.left-panel { flex: 6; }
.right-panel { flex: 4; }

/* 顶部标题栏（去掉底部多余的线） */
.panel-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
.panel-title { font-size: 16px; font-weight: bold; color: #fff; display: flex; align-items: center; gap: 8px; }

/* 左侧靠右的控件区 */
.global-controls { display: flex; align-items: center; gap: 8px; }

/* 左侧分组样式（去掉所有虚线框，只留清爽的标题） */
.group-section { margin-bottom: 20px; }
.group-title { font-size: 14px; color: #9cf; font-weight: bold; margin-bottom: 12px; }
.btn-container { display: flex; flex-wrap: wrap; gap: 10px; }

/* 右侧 */
.cmd-list { display: flex; flex-direction: column; gap: 12px; }
.cmd-item { display: flex; flex-direction: column; gap: 10px; padding: 12px; border-radius: 6px; background: rgba(0,0,0,0.1); }
.cmd-item-name { font-weight: bold; color: #9cf; font-size: 14px; }

/* 按钮与参数并排 */
.cmd-action-row { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
.task-vars { display: flex; flex-wrap: wrap; gap: 8px; }
.var-item { display: flex; align-items: center; }
</style>