<template>
  <div class="generic-table">
    <!-- 搜索区 (原有) -->
    <div class="search-bar">
      <div class="filter-group">
        <el-input v-model="query.keyword" placeholder="请输入名称" style="width: 240px; margin-right: 16px" clearable @keyup.enter="handleSearch">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button type="primary" @click="handleSearch">查询</el-button>
        <el-button @click="handleReset">重置</el-button>
      </div>
      <div>
        <el-button type="primary" @click="triggerFileUpload" style="margin-right: 20px;"> 导入 <el-icon class="el-icon--right"><Upload /></el-icon> </el-button>
        <!-- 隐藏的文件上传框 -->
        <input type="file" ref="fileInputRef" accept=".csv" style="display: none;" @change="handleFileUpload" />
        <el-button type="primary" @click="openDialog"> 新增 <el-icon class="el-icon--right"><CirclePlusFilled /></el-icon></el-button>
      </div>
    </div>

    <!-- 表格区 (原有) -->
    <div class="table-card">
      <el-table :data="pagedData" style="width: 100%" row-key="id" height="500px">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" :label="moduleKey === 'star' ? '名字' : '名称'" width="150" />
        
        <!-- 1. 明星专属的列  -->
        <el-table-column v-if="moduleKey === 'star'" label="头像" width="100">
          <template #default="{ row }">
            <el-image v-if="row.star_avatar" :src="row.star_avatar" :preview-src-list="row.star_images || []" :initial-index="row.star_avatar_index || 0" preview-teleported fit="cover" class="preview-img" style="border-radius: 50%; width: 40px; height: 40px;">
              <template #error><div class="image-slot" style="border-radius: 50%;"><el-icon><Picture /></el-icon></div></template>
            </el-image>
            <el-avatar v-else :size="40">{{ row.name.charAt(0) }}</el-avatar>
          </template>
        </el-table-column>      
        <el-table-column v-if="moduleKey === 'star'" prop="content" label="外文名" width="150" />    
        <el-table-column v-if="moduleKey === 'star'" label="作品">
          <template #default="{ row }">
            {{ row.star_works ? (row.star_works.length > 10 ? row.star_works.substring(0, 17) + '...' : row.star_works) : '暂无' }}
          </template>
        </el-table-column>

        <!-- 2. 图库专属的列 -->
        <el-table-column v-if="moduleKey === 'gallery'" label="图片预览">
          <template #default="{ row }">
            <div class="image-preview-list">
              <template v-if="row.content">
                <el-image v-for="(img, index) in parseImageUrls(row.content).slice(0, 9)" :key="index" :src="img" :preview-src-list="parseImageUrls(row.content)" :initial-index="index" preview-teleported fit="cover" class="preview-img" />
              </template>
              <span v-else style="color: #999;">暂无图片</span>
            </div>
          </template>
        </el-table-column>

        <!-- 3. 其他模块（不是明星、不是图库），只显示普通内容 -->
        <el-table-column v-if="!['star', 'gallery'].includes(moduleKey)" prop="content" label="内容" show-overflow-tooltip />

        <!-- 下面是公共列 -->
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === '开' ? 'success' : 'info'">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleView(row)">查看</el-button>
            <el-button link type="primary" @click="editRow(row)">编辑</el-button>
            <el-button link type="danger" @click="delRow(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <span style="color: #67c23a;">共 {{ total }} 条数据</span>
        <el-select v-model="pageSize" style="width: 100px; margin-right: 10px;" @change="currentPage = 1">
          <el-option label="10条/页" :value="10" />
          <el-option label="50条/页" :value="50" />
          <el-option label="100条/页" :value="100" />
        </el-select>
        <el-pagination layout="prev, pager, next, jumper" :total="total" :page-size="pageSize" v-model:current-page="currentPage" />
      </div>
    </div>

    <!-- 新增/编辑弹窗 (原有) -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑数据' : '新增数据'" width="700px">
      <el-form :model="form" label-width="90px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item :label="moduleKey === 'star' ? '明星名字' : '名称'">
              <el-input v-model="form.name" placeholder="请输入名称" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态">
              <el-switch v-model="form.status" active-value="开" inactive-value="关" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20" v-if="['video', 'gallery', 'star'].includes(moduleKey)">
          <el-col :span="12" v-if="moduleKey !== 'video'">
            <el-form-item label="关联影视">
              <el-select v-model="form.selectedVideos" multiple collapse-tags placeholder="请选择" style="width: 100%" @change="handleSelectChange('video')">
                <el-option v-for="opt in videoOptions" :key="opt.id" :label="opt.name" :value="opt.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12" v-if="moduleKey !== 'gallery'">
            <el-form-item label="关联图库">
              <el-select v-model="form.selectedGalleries" multiple collapse-tags placeholder="请选择" style="width: 100%" @change="handleSelectChange('gallery')">
                <el-option v-for="opt in galleryOptions" :key="opt.id" :label="opt.name" :value="opt.id" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12" v-if="moduleKey !== 'star'">
            <el-form-item label="关联明星">
              <el-select v-model="form.selectedStars" multiple collapse-tags placeholder="请选择" style="width: 100%" @change="handleSelectChange('star')">
                <el-option v-for="opt in starOptions" :key="opt.id" :label="opt.name" :value="opt.id" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item :label="getContentLabel()">
          <el-input v-model="form.content" type="textarea" :rows="4" :placeholder="getContentPlaceholder()" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="save">确定</el-button>
      </template>
    </el-dialog>

    <!-- 查看详情弹窗 (原有，非故事模块使用) -->
    <el-dialog v-model="viewVisible" title="查看详情" width="600px">
      <h3>{{ moduleKey === 'star' ? '明星名字' : '名称' }}：{{ viewData.name }}</h3>
      <p><strong>状态：</strong> {{ viewData.status }}</p>
      <p v-if="moduleKey === 'star'"><strong>外文名：</strong> {{ viewData.content }}</p>
      <div v-else-if="moduleKey === 'gallery'" style="margin-top: 10px;">
        <strong>图片预览：</strong>
        <div class="image-preview-list" style="margin-top: 10px;">
          <el-image v-for="(img, index) in parseImageUrls(viewData.content)" :key="index" :src="img" :preview-src-list="parseImageUrls(viewData.content)" :initial-index="index" fit="cover" class="preview-img large-img">
            <template #error><div class="image-slot"><el-icon><Picture /></el-icon></div></template>
          </el-image>
        </div>
      </div>
      <template v-else>
        <p><strong>内容：</strong> <span style="white-space: pre-wrap;">{{ viewData.content }}</span></p>
      </template>
      <div v-if="viewRelations.length > 0" style="margin-top: 20px; border-top: 1px dashed #eee; padding-top: 15px;">
        <div v-for="(group, index) in viewRelations" :key="index" style="margin-bottom: 10px;">
          <strong>{{ group.label }}：</strong>
          <el-button v-for="item in group.items" :key="item.id" type="primary" link style="margin-right: 10px;" @click="emit('navigate', group.module, item.id)">
            {{ item.name }}
          </el-button>
        </div>
      </div>
    </el-dialog>

    <!-- ================= 以下为故事模块专属弹窗 ================= -->
    
    <!-- 第一级：明细列表 -->
    <el-dialog v-model="learnDetailVisible" :title="`【${currentLearnName}】明细记录`" width="1200px">
      <div style="margin-bottom: 15px; text-align: right;">
        <el-button type="primary" @click="openLearnAdd">新增明细</el-button>
      </div>
      <el-table :data="learnDetailList" style="width: 100%" border>
        <el-table-column prop="title" label="标题" width="220" />
        <el-table-column prop="detail_date" label="详情日期" width="120" />
        <el-table-column prop="detail_content" label="详情内容" show-overflow-tooltip />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openReadView(row)">查看</el-button>
            <el-button link type="primary" @click="editLearnDetail(row)">编辑</el-button>
            <el-button link type="danger" @click="delLearnDetail(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 第二级：阅读预览 -->
    <el-dialog v-model="readViewVisible" :title="readViewTitle" width="600px" height = "500px">
      <div style="padding: 10px 20px;">
        <p style="text-align: center; color: #999; font-size: 13px; margin-bottom: 20px;">日期：{{ readViewDate }}</p>
        <div style="white-space: pre-wrap; line-height: 1.8; font-size: 15px; color: #333;">
          {{ readViewContent }}
        </div>
      </div>
    </el-dialog>

    <!-- 第三级：新增/编辑明细 -->
    <el-dialog v-model="learnFormVisible" :title="isEditLearnDetail ? '编辑明细' : '新增明细'" width="500px">
      <el-form :model="learnForm" label-width="80px">
        <el-form-item label="名称">
          <el-input v-model="learnForm.name" disabled />
        </el-form-item>
        <el-form-item label="标题">
          <el-input v-model="learnForm.title" placeholder="请输入标题" />
        </el-form-item>
        <el-form-item label="详情日期">
          <el-input v-model="learnForm.detail_date" />
        </el-form-item>
        <el-form-item label="详情内容">
          <el-input v-model="learnForm.detail_content" type="textarea" :rows="6" placeholder="请输入详细内容" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="learnFormVisible = false">取消</el-button>
        <el-button type="primary" @click="saveLearnDetail">确定</el-button>
      </template>
    </el-dialog>

        <!-- ================= 资料模块专属弹窗 ================= -->
    <el-dialog v-model="ziliaoHtmlVisible" :title="`【${ziliaoCurrentName}】HTML 文件列表`" width="800px">
      <el-table :data="ziliaoHtmlList" border>
        <el-table-column prop="name" label="文件名" />
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button link type="primary" @click="openLocalHtmlFile(row.path)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="ziliaoHtmlList.length === 0" description="该目录下没有 HTML 文件" />
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from "vue"
import { ElMessageBox } from "element-plus"
import { Picture } from "@element-plus/icons-vue"
import api from "../utils/api"

const props = defineProps<{ moduleKey: string }>()
const emit = defineEmits(['navigate'])

// ==================== 1. 基础配置与数据变量 ====================
const ALLOWED_MODULES = ['learn', 'novel', 'video', 'gallery', 'star']

// 表格主数据与分页
const tableData = ref<any[]>([])
const query = reactive({ keyword: "", status: "" })
const pageSize = ref(10)
const currentPage = ref(1)
const total = computed(() => tableData.value.length)
const pagedData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return tableData.value.slice(start, start + pageSize.value)
})

// 关联选项数据（影视/明星/图库）
const videoOptions = ref<any[]>([])
const starOptions = ref<any[]>([])
const galleryOptions = ref<any[]>([])

// 表单数据（新增/编辑共用）
const dialogVisible = ref(false)
const isEdit = ref(false)
const form = reactive({ 
  id: 0, 
  name: "", 
  content: "", 
  status: "开", 
  selectedVideos: [] as number[], 
  selectedStars: [] as number[], 
  selectedGalleries: [] as number[], 
  _oldName: "" 
})

// 详情弹窗数据
const viewVisible = ref(false)
const viewData = reactive<any>({ name: "", content: "", status: "" })
const viewRelations = ref<any[]>([])

// ==================== 2. 计算属性与配置提取 ====================
// 是否显示关联选项（只有图库、明星、影视才显示）
const showRelations = computed(() => ['video', 'gallery', 'star'].includes(props.moduleKey))

// 判断输入框的 Label
function getContentLabel() {
  const labels: Record<string, string> = {
    gallery: '图片链接',
    star: '外文名',
    video: '视频链接',
    novel: '文件夹路径',
    learn: '内容'
  }
  return labels[props.moduleKey] || '内容'
}

// 判断输入框的 Placeholder
function getContentPlaceholder() {
  const placeholders: Record<string, string> = {
    gallery: '请输入图片URL，多个请用英文逗号(,)隔开',
    star: '请输入外文名',
    video: '请输入视频链接',
    novel: '请输入大文件夹绝对路径，如 D:\\Fly\\html',
    learn: '请输入详细内容'
  }
  return placeholders[props.moduleKey] || '请输入详细内容'
}

function parseImageUrls(content: string) {
  if (!content) return []
  return content.replace(/[\r\n]+/g, ',').split(',').map(s => s.trim()).filter(Boolean)
}

// ==================== 3. 数据加载方法 ====================
async function loadData(onlyUpdate = false) {
  const res: any = await api.get(`/admin/data/${props.moduleKey}`, { params: query })
  let rawData = res.data || []
  if (props.moduleKey === 'learn') {
    const uniqueMap = new Map()
    rawData.forEach((item: any) => {
      if (!uniqueMap.has(item.name) || item.id > uniqueMap.get(item.name).id) {
        uniqueMap.set(item.name, item)
      }
    })
    rawData = Array.from(uniqueMap.values())
  }
  tableData.value = rawData
  // 核心修复：只有非仅更新模式（如切换菜单、点击搜索）才重置到第一页
  if (!onlyUpdate) {
    currentPage.value = 1
  }
}

async function loadOptions() {
  if (['video', 'gallery', 'star'].includes(props.moduleKey)) {
    const resVideo: any = await api.get("/admin/data/video/options")
    videoOptions.value = resVideo.data
    const resStar: any = await api.get("/admin/data/star/options")
    starOptions.value = resStar.data
    const resGallery: any = await api.get("/admin/data/gallery/options")
    galleryOptions.value = resGallery.data
  }
}

// ==================== 4. 通用增删改查操作 ====================
function handleSearch() { loadData() }
function handleReset() { query.keyword = ""; query.status = ""; loadData() }

function openDialog() {
  isEdit.value = false
  Object.assign(form, { id: 0, name: "", content: "", status: "开", selectedVideos: [], selectedStars: [], selectedGalleries: [] })
  dialogVisible.value = true
}

function editRow(row: any) {
  isEdit.value = true
  const vIds = row.video_ids ? row.video_ids.split(',').filter(Boolean).map(Number) : []
  const sIds = row.star_ids ? row.star_ids.split(',').filter(Boolean).map(Number) : []
  const gIds = row.gallery_ids ? row.gallery_ids.split(',').filter(Boolean).map(Number) : []
  
  Object.assign(form, { 
    id: row.id, name: row.name, content: row.content, status: row.status,
    selectedVideos: vIds, selectedStars: sIds, selectedGalleries: gIds,
    _oldName: row.name
  })
  dialogVisible.value = true
}

async function save() {
  if (!form.name) return alert("请输入名称")
  
  // 如果是故事模块，并且是在编辑状态（联动更新名称）
  try {
    if (props.moduleKey === 'learn' && isEdit.value) {
      const allRes: any = await api.get(`/admin/data/learn`)
      const allData = allRes.data || []
      const currentItem = allData.find((item: any) => item.id === form.id)
      const oldName = currentItem ? currentItem.name : ""
      
      if (oldName && oldName !== form.name) {
        const oldNameItems = allData.filter((item: any) => item.name === oldName)
        for (const item of oldNameItems) {
          await api.put(`/admin/data/learn/${item.id}`, { ...item, name: form.name })
        }
      }
    }
  } catch (e) {
    console.error("批量更新名字失败", e)
  }

  const payload = { 
    name: form.name, 
    content: form.content, 
    status: form.status, 
    video_ids: form.selectedVideos.join(','), 
    star_ids: form.selectedStars.join(','), 
    gallery_ids: form.selectedGalleries.join(',') 
  }
  
  if (isEdit.value) {
    await api.put(`/admin/data/${props.moduleKey}/${form.id}`, payload)
  } else {
    const allRes: any = await api.get(`/admin/data/${props.moduleKey}`)
    const isDuplicate = allRes.data.some((item: any) => item.name === form.name)
    if (isDuplicate) return alert("该名称已存在，请勿重复添加！")
    await api.post(`/admin/data/${props.moduleKey}`, payload)
  }
  
  dialogVisible.value = false
  loadData(true)
}

async function delRow(id: number) {
  try {
    await ElMessageBox.confirm('此操作将永久删除该数据，是否继续？', '警告', { type: 'warning' })
    await api.delete(`/admin/data/${props.moduleKey}/${id}`)
    tableData.value = tableData.value.filter((item: any) => item.id !== id) 
    ElMessage.success("删除成功")
    loadData(true)
  } catch {}
}

function handleSelectChange(type: string) {
  if (type === 'video') form.selectedVideos = [...new Set(form.selectedVideos)]
  if (type === 'star') form.selectedStars = [...new Set(form.selectedStars)]
  if (type === 'gallery') form.selectedGalleries = [...new Set(form.selectedGalleries)]
}

// ==================== 5. 统一查看入口与详情 ====================
function handleView(row: any) {
  if (props.moduleKey === 'novel') {
    openZiliaoDetail(row)
  } else if (props.moduleKey === 'learn') {
    openLearnDetail(row)
  } else {
    openView(row)
  }
}

async function openView(row: any) {
  Object.assign(viewData, row)
  viewRelations.value = []

  if (row.video_ids) {
    const ids = row.video_ids.split(',')
    const items = videoOptions.value.filter((d: any) => ids.includes(d.id.toString()))
    if (items.length > 0) viewRelations.value.push({ label: "关联影视", module: "video", items })
  }
  
  if (row.star_ids) {
    const ids = row.star_ids.split(',')
    const items = starOptions.value.filter((d: any) => ids.includes(d.id.toString()))
    if (items.length > 0) viewRelations.value.push({ label: "关联明星", module: "star", items })
  }
  
  if (row.gallery_ids) {
    const ids = row.gallery_ids.split(',')
    const items = galleryOptions.value.filter((d: any) => ids.includes(d.id.toString()))
    if (items.length > 0) viewRelations.value.push({ label: "关联图库", module: "gallery", items })
  }
  
  viewVisible.value = true
}

// ==================== 6. 故事 (Learn) 模块专属逻辑 ====================
const learnDetailVisible = ref(false)
const readViewVisible = ref(false)
const learnFormVisible = ref(false)
const currentLearnName = ref("")
const learnDetailList = ref<any[]>([])
const isEditLearnDetail = ref(false)
const readViewTitle = ref("")
const readViewDate = ref("")
const readViewContent = ref("")
const learnForm = reactive({ id: 0, name: "", title: "", detail_content: "", detail_date: "" })

const getToday = () => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

async function openLearnDetail(row: any) {
  currentLearnName.value = row.name
  const res: any = await api.get(`/admin/data/learn`)
  const allData = res.data || []
  learnDetailList.value = allData.filter((item: any) => item.name === row.name)
  learnDetailVisible.value = true
}

function openReadView(row: any) {
  readViewTitle.value = row.title
  readViewDate.value = row.detail_date || "未知日期"
  readViewContent.value = row.detail_content
  readViewVisible.value = true
}

function openLearnAdd() {
  isEditLearnDetail.value = false
  Object.assign(learnForm, { id: 0, name: currentLearnName.value, title: "", detail_content: "", detail_date: getToday() })
  learnFormVisible.value = true
}

function editLearnDetail(row: any) {
  isEditLearnDetail.value = true
  Object.assign(learnForm, row)
  learnFormVisible.value = true
}

async function saveLearnDetail() {
  if (!learnForm.title) return alert("请输入标题")
  const payload = {
    name: learnForm.name, title: learnForm.title, detail_content: learnForm.detail_content,
    detail_date: learnForm.detail_date, status: "开", content: ""
  }
  if (isEditLearnDetail.value) await api.put(`/admin/data/learn/${learnForm.id}`, payload)
  else await api.post(`/admin/data/learn`, payload)
  
  learnFormVisible.value = false
  const res: any = await api.get(`/admin/data/learn`)
  learnDetailList.value = res.data.filter((item: any) => item.name === currentLearnName.value)
  loadData()
}

async function delLearnDetail(id: number) {
  try {
    await ElMessageBox.confirm('确认删除这条明细吗？', '警告', { type: 'warning' })
    await api.delete(`/admin/data/learn/${id}`)
    const res: any = await api.get(`/admin/data/learn`)
    learnDetailList.value = res.data.filter((item: any) => item.name === currentLearnName.value)
    tableData.value = tableData.value.filter((item: any) => item.id !== id)
  } catch {}
}

// ==================== 7. 资料 (Novel) 模块专属逻辑 ====================
const ziliaoHtmlVisible = ref(false)
const ziliaoCurrentName = ref("")
const ziliaoCurrentPath = ref("")
const ziliaoHtmlList = ref<any[]>([])

async function openZiliaoDetail(row: any) {
  ziliaoCurrentName.value = row.name
  ziliaoCurrentPath.value = row.content
  if (!row.content) return alert("该数据未配置文件夹路径，请先编辑填写！")
  await loadZiliaoHtmlList(row.content, row.name)
}

async function loadZiliaoHtmlList(path: string, name: string) {
  ziliaoCurrentPath.value = path
  ziliaoCurrentName.value = name
  try {
    const res: any = await api.get("/admin/assemble/generated_list", {
      params: { path: path, ext: ".html" }
    })
    ziliaoHtmlList.value = res.data.map((fileName: string) => {
      const base = path.endsWith("\\") || path.endsWith("/") ? path : path + "\\"
      return { name: fileName, path: `${base}${fileName}.html` }
    })
    ziliaoHtmlVisible.value = true
  } catch (e) {
    alert("扫描目录失败，请检查后端接口或路径")
  }
}

function openLocalHtmlFile(filePath: string) {
  const url = `http://127.0.0.1:8000/api/admin/assemble/preview_html?path=${encodeURIComponent(filePath)}`
  window.open(url, '_blank')
}

// 引入 Element Plus 的消息提示
import { ElMessage } from "element-plus" 

// 文件上传相关
const fileInputRef = ref<HTMLInputElement | null>(null)

// 1. 触发文件选择
function triggerFileUpload() {
  fileInputRef.value?.click()
}

// 2. 极简版导入逻辑
async function handleFileUpload(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return

  const reader = new FileReader()
  reader.onload = async (e) => {
    const text = e.target?.result as string
    if (!text) return

    // 1. 简单粗暴地按行拆分
    const lines = text.replace(/^\uFEFF/, '').split(/\r?\n/).filter(l => l.trim() !== '')
    if (lines.length < 2) return ElMessage.error("文件格式不对")

    // 2. 提取表头，并去重（防止 CSV 里自己写重了）
    const rawNames = lines[0].split(',').map(n => n.trim())
    const names = [...new Set(rawNames)] 
    
    // 3. 核心：一列就是一条数据，直接组装要提交的数组
    const payloads = names.map((name, colIndex) => {
      const contents: string[] = []
      // 从第 2 行开始向下扫，收集属于这一列的 URL
      for (let i = 1; i < lines.length; i++) {
        const cell = lines[i].split(',')[colIndex]
        if (cell && cell.trim()) contents.push(cell.trim())
      }
      return {
        name,
        content: contents.join('\n'), // 多行拼成换行符
        status: "开",
        video_ids: "",
        star_ids: "",
        gallery_ids: ""
      }
    }).filter(item => item.content !== '') // 过滤掉没有内容的空列

    if (payloads.length === 0) return ElMessage.warning("没解析到有效数据")

    // 4. 一次性并发全部推给后端
    try {
      ElMessage.info(`正在导入 ${payloads.length} 条数据...`)
      await Promise.all(payloads.map(data => api.post(`/admin/data/${props.moduleKey}`, data)))
      ElMessage.success(`成功导入 ${payloads.length} 条数据`)
      loadData()
    } catch (err) {
      ElMessage.error("导入出错")
    } finally {
      target.value = ""
    }
  }
  reader.readAsText(file, 'UTF-8')
}


// ==================== 8. 生命周期与监听 ====================
watch(() => props.moduleKey, (newVal) => {
  if (ALLOWED_MODULES.includes(newVal)) {
    query.keyword = ""
    query.status = ""
    loadData()
    loadOptions()
  }
})

onMounted(() => {
  if (ALLOWED_MODULES.includes(props.moduleKey)) {
    loadData()
    loadOptions()
  }
})
</script>

<style scoped>
.search-bar { padding: 20px; border-radius: 4px; display: flex; justify-content: space-between; }
.filter-group { display: flex; }
.table-card { padding: 20px; }
.pagination { display: flex; justify-content: space-between; align-items: center; margin-top: 20px; }
.image-preview-list { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.preview-img { width: 40px; height: 40px; border-radius: 4px; cursor: pointer; flex-shrink: 0; }
.large-img { width: 80px; height: 80px; }
.image-slot { display: flex; justify-content: center; align-items: center; width: 100%; height: 100%; color: #fefeff; font-size: 16px; }
</style>