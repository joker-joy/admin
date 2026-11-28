<template>
  <div class="automation">
    <!-- 画布（组装）除外，只有非组装状态才显示列表 -->
    <div v-if="subModule !== 'config_assemble'">
      
      <!-- 统一搜索栏 -->
      <div class="search-bar">
        <div class="filter-group">
          <el-input v-model="query.keyword" :placeholder="searchPlaceholder" style="width: 240px; margin-right: 16px" clearable @keyup.enter="currentPage = 1">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-button type="primary" @click="refreshData">刷新</el-button>
          <el-button @click="query.keyword = ''">重置</el-button>
        </div>
        <div>
          <el-button type="primary" @click="handleAdd">{{ addButtonText }}</el-button>
        </div>
      </div>

      <!-- 统一表格 -->
      <div class="table-card">
        <el-table :data="pagedData" style="width: 100%" row-key="page_key" height="500px">
          
          <!-- 1. H5 页面列表专属列 -->
          <template v-if="subModule === 'config_list'">
            <el-table-column prop="name" label="文件标识 / 路由 Key" />
            <el-table-column label="操作" width="280" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="previewFile(row.name)">预览 H5</el-button>
                <el-button link type="primary" @click="editAssembly(row.name)">编辑配置</el-button>
                <el-button link type="danger" @click="deleteFile(row.name)">删除</el-button>
              </template>
            </el-table-column>
          </template>

          <!-- 2. 类型管理专属列 -->
          <template v-else-if="subModule === 'config_type'">
            <el-table-column prop="title" label="类型名称" />
            <el-table-column prop="page_key" label="唯一标识" />
            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openTypeDialog(row)">编辑</el-button>
                <el-button link type="danger" @click="delType(row)">删除</el-button>
              </template>
            </el-table-column>
          </template>

          <!-- 3. 素材管理专属列 -->
          <template v-else-if="subModule === 'config_material'">
            <el-table-column prop="title" label="组件名称" width="200" />
            <el-table-column prop="config_json" label="JSON数据">
              <template #default="{ row }">
                <div style="max-width: 500px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                  {{ row.config_json }}
                </div>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openMaterialDialog(row)">编辑</el-button>
                <el-button link type="danger" @click="delMaterial(row)">删除</el-button>
              </template>
            </el-table-column>
          </template>

        </el-table>

        <!-- 统一分页 -->
        <div class="pagination">
          <span style="color: #67c23a;">共 {{ filteredData.length }} 条数据</span>
          <el-select v-model="pageSize" style="width: 100px; margin-right: 10px;" @change="currentPage = 1">
            <el-option label="10条/页" :value="10" />
            <el-option label="50条/页" :value="50" />
            <el-option label="100条/页" :value="100" />
          </el-select>
          <el-pagination layout="prev, pager, next, jumper" :total="filteredData.length" :page-size="pageSize" v-model:current-page="currentPage" />
        </div>
      </div>
    </div>

    <!-- ================= 画布视图（组装） ================= -->
    <div v-if="subModule === 'config_assemble'" class="card">
      <div style="display: flex; justify-content: space-between; gap: 40px; align-items: flex-start;">
        <!-- 左侧 -->
        <div style="width: 30%; padding: 16px; border-radius: 6px; border: 1px solid #ebeef5; min-height: 600px; overflow-y: auto;">
          <div v-for="group in groupedMaterials" :key="group.typeKey" style="margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; background: #fff; padding: 12px; border-radius: 6px; border: 1px solid #ebeef5;">
            <div style="font-weight: bold; color: #409eff;">{{ group.typeName }}</div>          
            <div>
              <el-select 
                v-if="!isTypeAdded(group.typeKey) || isUnlimitedType(group.typeKey)"
                v-model="selectedMaterialMap[group.typeKey]" 
                placeholder="下拉选择" 
                size="small" 
                style="width: 140px;"
                @change="handleQuickAdd(group.typeKey)"
              >
                <el-option v-for="m in group.items" :key="m.page_key" :label="m.title" :value="m.page_key" />
              </el-select>
              <div v-else style="font-size: 13px; color: #67c23a; display: flex; align-items: center; gap: 4px;">
                <el-icon><Check /></el-icon> 已添加
              </div>
            </div>
          </div>
          <el-empty v-if="groupedMaterials.length === 0" description="暂无组件素材" />
        </div>

        <!-- 右侧 -->
        <div class="preview-container" style="width: 30%; padding: 16px; border-radius: 6px; border: 1px solid #ebeef5; min-height: 600px;">
          <div v-if="canvasList.length === 0" style="text-align: center; color: #999; margin-top: 100px;">
            <p>H5页面</p>
            请从左侧下拉框选择组件
          </div>

          <div v-for="(item, index) in canvasList" :key="item.uid" style="background: #fff; border: 1px solid #ddd; border-radius: 4px; margin-bottom: 10px; padding: 12px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; border-bottom: 1px dashed #eee; padding-bottom: 8px;">
              <strong>{{ item.title }}</strong>
              <div>
                <el-button link type="primary" :disabled="index === 0" @click="moveUp(index)">上移</el-button>
                <el-button link type="primary" :disabled="index === canvasList.length - 1" @click="moveDown(index)">下移</el-button>
                <el-button link type="danger" @click="removeFromCanvas(index)">移除</el-button>
              </div>
            </div>
            
            <div style="padding: 10px; background: #f9f9f9; border: 1px dashed #ccc; border-radius: 4px; overflow: hidden;">
              <template v-for="(comp, cIndex) in renderPreview(item)" :key="cIndex">
                <component :is="formatComponentName(comp.component || comp.type)" v-bind="comp.props || {}">
                  <template v-if="comp.text && !comp.children" #default>{{ comp.text }}</template>
                  <template v-if="comp.children" #default>
                    <template v-for="(child, chIndex) in parseData(comp.children)" :key="chIndex">
                      <component :is="formatComponentName(child.component || child.type)" v-bind="child.props || {}">
                        {{ child.text }}
                      </component>
                    </template>
                  </template>
                </component>
              </template>
            </div>
          </div>

          <div style="margin-top: 20px; border-top: 1px solid #ddd; padding-top: 15px;" v-if="canvasList.length > 0">
            <el-input v-model="assemblePageKey" placeholder="输入页面唯一标识 (如 movie_page)" style="margin-bottom: 10px;" />
            <el-button type="primary" style="width: 100%;" @click="generateVueFile">生成并保存 Vue 文件</el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- ================= 弹窗区 ================= -->
    <el-dialog v-model="typeDialogVisible" :title="isEditType ? '编辑类型' : '新增类型'" width="400px">
      <el-form label-width="80px">
        <el-form-item label="类型名称"><el-input v-model="typeForm.title" placeholder="如：文本类" /></el-form-item>
        <el-form-item label="唯一标识"><el-input v-model="typeForm.page_key" :disabled="isEditType" placeholder="如：text_type" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="typeDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveType">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="materialDialogVisible" :title="isEditMaterial ? '编辑素材' : '新增素材'" width="600px">
      <el-form label-width="100px">
        <el-form-item label="组件名称"><el-input v-model="materialForm.title" /></el-form-item>
        <el-form-item label="所属类型">
          <el-select v-model="materialForm.typeKey" style="width: 100%" :disabled="isEditMaterial">
            <el-option v-for="t in typeList" :key="t.page_key" :label="t.title" :value="t.page_key" />
          </el-select>
        </el-form-item>
        <el-form-item label="JSON数据">
          <el-input v-model="materialForm.config_json" type="textarea" :rows="8" placeholder='例如：{"type": "van-button", "text": "按钮"}' />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="materialDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveMaterial">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from "vue"
import { ElMessage, ElMessageBox } from "element-plus"
import { Search, Check } from "@element-plus/icons-vue"
import api from "../utils/api"

const props = defineProps<{ subModule?: string }>()
const emit = defineEmits(['update:subModule'])

// 搜索与分页
const query = reactive({ keyword: "" })
const pageSize = ref(10)
const currentPage = ref(1)

// 全局配置数据
const allConfigs = ref<any[]>([])
const generatedFiles = ref<any[]>([])

const typeList = computed(() => allConfigs.value.filter(i => i.category === "TYPE"))
const materialList = computed(() => allConfigs.value.filter(i => i.category === "MATERIAL"))

// 动态文案
const searchPlaceholder = computed(() => {
  if (props.subModule === 'config_type') return '请输入类型名称'
  if (props.subModule === 'config_material') return '请输入组件名称'
  return '请输入页面标识'
})

const addButtonText = computed(() => {
  if (props.subModule === 'config_type') return '新增类型'
  if (props.subModule === 'config_material') return '新增素材'
  return '生成页面'
})

// ================= 统一数据源与分页 =================
const filteredData = computed(() => {
  const kw = query.keyword.toLowerCase()
  if (props.subModule === 'config_list') {
    return generatedFiles.value.filter(f => f.name.toLowerCase().includes(kw))
  }
  if (props.subModule === 'config_type') {
    return typeList.value.filter(t => t.title.toLowerCase().includes(kw) || t.page_key.toLowerCase().includes(kw))
  }
  if (props.subModule === 'config_material') {
    return materialList.value.filter(m => m.title.toLowerCase().includes(kw))
  }
  return []
})

const pagedData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredData.value.slice(start, start + pageSize.value)
})

// 素材分组
const groupedMaterials = computed(() => {
  const groups: Record<string, any> = {}
  typeList.value.forEach(t => {
    groups[t.page_key] = { typeKey: t.page_key, typeName: t.title, items: [] }
  })
  materialList.value.forEach(m => {
    const typeKey = m.page_key.split('_')[0]
    if (groups[typeKey]) groups[typeKey].items.push(m)
  })
  return Object.values(groups).filter(g => g.items.length > 0)
})

// ================= 核心操作 =================
async function loadAllData() {
  try {
    const res: any = await api.get("/admin/configs")
    allConfigs.value = res.data || allConfigs.value
  } catch (e) {}
}

async function loadGeneratedFiles() {
  try {
    const res: any = await api.get("/admin/assemble/generated_list", { 
      params: { 
        path: "D:\\Fly\\python\\flask\\new_confi\\frontend\\src\\components",
        ext: ".vue" 
      } 
    })
    generatedFiles.value = res.data.map((name: string) => ({ name }))
  } catch (e) {
    ElMessage.error("获取列表失败")
  }
}

function refreshData() {
  if (props.subModule === 'config_list') loadGeneratedFiles()
  else loadAllData()
}

// 统一新增点击
function handleAdd() {
  if (props.subModule === 'config_type') openTypeDialog()
  else if (props.subModule === 'config_material') openMaterialDialog()
}

// --- 类型相关 ---
const typeDialogVisible = ref(false)
const isEditType = ref(false)
const typeForm = ref({ title: "", page_key: "" })

function openTypeDialog(item?: any) {
  isEditType.value = !!item
  typeForm.value = item ? { title: item.title, page_key: item.page_key } : { title: "", page_key: "" }
  typeDialogVisible.value = true
}

async function saveType() {
  if (!typeForm.value.title || !typeForm.value.page_key) return ElMessage.warning("请填写完整")
  const payload = { title: typeForm.value.title, page_key: typeForm.value.page_key, category: "TYPE", status: "已启用", config_json: "{}" }
  if (isEditType.value) await api.put(`/admin/configs/${payload.page_key}`, payload)
  else await api.post("/admin/configs", payload)
  typeDialogVisible.value = false
  loadAllData()
}

async function delType(item: any) {
  await ElMessageBox.confirm("删除类型会连带影响素材，确定吗？")
  await api.delete(`/admin/configs/${item.page_key}`)
  loadAllData()
}

// --- 素材相关 ---
const materialDialogVisible = ref(false)
const isEditMaterial = ref(false)
const materialForm = ref({ title: "", typeKey: "", config_json: "", oldPageKey: "" })

function openMaterialDialog(item?: any) {
  isEditMaterial.value = !!item
  if (item) {
    materialForm.value = { title: item.title, typeKey: item.page_key.split('_')[0], config_json: item.config_json, oldPageKey: item.page_key }
  } else {
    materialForm.value = { title: "", typeKey: "", config_json: "{\n  \"type\": \"van-cell\"\n}", oldPageKey: "" }
  }
  materialDialogVisible.value = true
}

async function saveMaterial() {
  if (!materialForm.value.title || !materialForm.value.typeKey) return ElMessage.warning("请填写完整")
  const uniqueKey = isEditMaterial.value ? materialForm.value.oldPageKey : materialForm.value.typeKey + "_" + Date.now()
  const payload = { title: materialForm.value.title, page_key: uniqueKey, category: "MATERIAL", status: "已启用", config_json: materialForm.value.config_json }
  
  if (isEditMaterial.value) await api.put(`/admin/configs/${uniqueKey}`, payload)
  else await api.post("/admin/configs", payload)
  
  materialDialogVisible.value = false
  loadAllData()
}

async function delMaterial(item: any) {
  await ElMessageBox.confirm("确定删除该素材吗？")
  await api.delete(`/admin/configs/${item.page_key}`)
  loadAllData()
}

// --- 页面文件相关 ---
function previewFile(fileName: string) {
  window.open(`/component-preview/${fileName}`, '_blank')
}

async function deleteFile(fileName: string) {
  try {
    await ElMessageBox.confirm(`确定删除文件 ${fileName}.vue 吗？`, "警告", { type: "warning" })
    const res: any = await api.delete(`/admin/assemble/delete_file/${fileName}`)
    ElMessage.success(res.msg)
    loadGeneratedFiles()
  } catch (e) {}
}

// ================= 画布与生成 =================
const canvasList = ref<any[]>([])
const assemblePageKey = ref("")
let uidCounter = 0
const selectedMaterialMap = reactive<Record<string, string>>({})

function isUnlimitedType(typeKey: string) {
  return ['nav_bar', 'daohang', 'nav'].includes(typeKey)
}

function isTypeAdded(typeKey: string) {
  return canvasList.value.some(item => item.page_key && item.page_key.startsWith(typeKey + "_"))
}

function handleQuickAdd(typeKey: string) {
  const materialKey = selectedMaterialMap[typeKey]
  if (!materialKey) return

  if (!isUnlimitedType(typeKey) && isTypeAdded(typeKey)) {
    ElMessage.warning("该类型已存在，目前每种类型只能添加一个组件！")
    selectedMaterialMap[typeKey] = ""
    return
  }

  const material = materialList.value.find(m => m.page_key === materialKey)
  if (material) {
    canvasList.value.push({ ...material, uid: Date.now() + (uidCounter++) })
    selectedMaterialMap[typeKey] = "" 
  }
}

function removeFromCanvas(index: number) { canvasList.value.splice(index, 1) }
function moveUp(index: number) { if (index > 0) { const temp = canvasList.value[index]; canvasList.value[index] = canvasList.value[index - 1]; canvasList.value[index - 1] = temp; } }
function moveDown(index: number) { if (index < canvasList.value.length - 1) { const temp = canvasList.value[index]; canvasList.value[index] = canvasList.value[index + 1]; canvasList.value[index + 1] = temp; } }

function formatComponentName(name: string) {
  if (!name) return ""
  if (name.startsWith("van-")) return name
  const kebab = name.replace(/([a-z])([A-Z])/g, '$1-$2').toLowerCase()
  return `van-${kebab}`
}

function parseData(data: any[]): any[] {
  if (!Array.isArray(data)) return []
  let result: any[] = []
  data.forEach((comp: any) => {
    if (comp.loop && comp.loop.enable) {
      const count = comp.loop.count || 1
      for (let i = 0; i < count; i++) {
        const copy = JSON.parse(JSON.stringify(comp))
        if (!copy.props) copy.props = {}
        if (copy.loop.key) copy.props[copy.loop.key] = i + 1
        result.push(copy)
      }
    } else { result.push(comp) }
  })
  return result
}

function renderPreview(item: any) {
  try {
    let parsed = JSON.parse(item.config_json)
    return Array.isArray(parsed) ? parsed : [parsed]
  } catch (e) { return [] }
}

async function generateVueFile() {
  if (canvasList.value.length === 0) return ElMessage.warning("画布为空")
  if (!assemblePageKey.value) return ElMessage.warning("请输入页面唯一标识")

  try {
    const finalArray = canvasList.value.map(m => typeof m.config_json === 'string' ? JSON.parse(m.config_json) : m.config_json).flat()
    const finalJsonStr = JSON.stringify(finalArray, null, 2)
    
    const res: any = await api.post("/admin/assemble/generate_vue", {
      page_key: assemblePageKey.value,
      json_data: finalJsonStr
    })
    
    ElMessage.success(res.msg)
    canvasList.value = []
    assemblePageKey.value = ""
  } catch (e) {
    ElMessage.error("生成失败，请检查后端日志")
  }
}

async function editAssembly(fileName: string) {
  try {
    const res: any = await api.get(`/admin/assemble/get_detail/${fileName}`)
    const jsonData = JSON.parse(res.data.config_json)
    
    // 先切过去（这会触发 watch 把旧数据清空）
    emit('update:subModule', 'config_assemble')
    
    // 等 watch 执行完，再把数据塞进画布
    setTimeout(() => {
      canvasList.value = jsonData.map((item: any, index: number) => ({
        ...item, uid: Date.now() + index, title: item.component || item.type || '组件',
        config_json: JSON.stringify(item), page_key: ""
      }))
      assemblePageKey.value = fileName
      ElMessage.success("数据已加载到画布，请调整后保存！")
    }, 50)
  } catch (e) {
    ElMessage.error("加载数据失败")
  }
}

// 监听切换

watch(() => props.subModule, (newVal) => {
  query.keyword = ""
  currentPage.value = 1
  
  if (newVal === 'config_list') {
    loadGeneratedFiles()
  } else if (['config_type', 'config_material', 'config_assemble'].includes(newVal!)) {
    loadAllData()
  }

  // 👇 核心修复：如果是点击左侧菜单进来的“页面配置”，强制清空画布
  if (newVal === 'config_assemble') {
    canvasList.value = []
    assemblePageKey.value = ""
  }
}, { immediate: true })
</script>

<style scoped>
/* 完全对齐上一个页面的样式 */
.search-bar { padding: 20px; border-radius: 4px; display: flex; justify-content: space-between;  }
.filter-group { display: flex; }
.table-card { padding: 20px; border-radius: 4px;  }
.pagination { display: flex; justify-content: space-between; align-items: center; margin-top: 20px; }
.preview-container :deep(.van-tabbar) { position: relative !important; width: 100% !important; }
</style>