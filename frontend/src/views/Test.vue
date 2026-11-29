<template>
  <div class="automation">
    <template v-if="subModule === 'test_list'">
      <AdminTable
        v-model:keyword="query.keyword"
        v-model:page-size="pageSize"
        v-model:current-page="currentPage"
        :data="pagedData"
        :total="filteredData.length"
        placeholder="搜索用例名称"
        row-key="case_id"
        table-height="500px"
        @enter="currentPage = 1"
      >
        <template #left-actions>
          <el-button type="primary" @click="refreshData">刷新</el-button>
          <el-button @click="query.keyword = ''">重置</el-button>
        </template>
        <template #actions>
          <el-button type="primary" @click="handleAdd">{{ addButtonText }}</el-button>
        </template>

        <el-table-column prop="case_name" label="用例名称"/>
        <el-table-column label="执行步骤">
          <template #default="{ row }">
            <span v-if="!row.steps || row.steps.length === 0" style="color: #999;">无步骤</span>
            <span v-else>
              <template v-for="(step, index) in row.steps" :key="index">
                <span>{{ step.action }}</span>
                <span v-if="['click', 'double_click'].includes(step.action) && step.post_wait">(等{{ step.post_wait }}s)</span>
                <span v-if="step.action === 'wait' && step.params?.sec">(等{{ step.params.sec }}s)</span>
                <span v-if="row.steps && index !== row.steps.length - 1"> - </span>
              </template>
            </span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openCaseDialog(row)">编辑</el-button>
            <el-button link type="success" @click="runCase(row.case_id)">运行</el-button>
            <el-button link type="danger" @click="delCase(row)">删除</el-button>
          </template>
        </el-table-column>
      </AdminTable>
    </template>

    <template v-else-if="subModule === 'test_type'">
      <div style="padding: 50px; display: flex; justify-content: center;">
        <el-empty description="用例区块功能开发中..." />
      </div>
    </template>

    <template v-else-if="subModule === 'test_material'">
      <div style="padding: 50px; display: flex; justify-content: center;">
        <el-empty description="用例生成功能开发中..." />
      </div>
    </template>

    <el-dialog v-model="caseDialogVisible" :title="isEditCase ? '编辑用例' : '新增用例'" width="880px">
      <el-form label-width="100px">
        <el-form-item label="用例名称">
          <el-input v-model="caseForm.case_name" placeholder="输入自动化用例名称"/>
        </el-form-item>
        <el-form-item label="执行步骤">
          <div style="border:1px solid #eee;padding:12px;border-radius:4px;">
            <div v-for="(step,idx) in caseForm.steps" :key="idx" style="border-bottom:1px dashed #ccc;padding:8px 0;">
              <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;">
                <span>动作：</span>
                <el-select v-model="step.action" size="small" style="width:140px">
                  <el-option label="单击 click" value="click"/>
                  <el-option label="双击 double_click" value="double_click"/>
                  <el-option label="滑动 swipe" value="swipe"/>
                  <el-option label="返回 back" value="back"/>
                  <el-option label="等待 wait" value="wait"/>
                  <el-option label="仅截图 snapshot" value="snapshot"/>
                </el-select>
                <template v-if="['click', 'double_click'].includes(step.action)">
                  <el-input v-model.number="step.params.x" size="small" placeholder="X" style="width:80px"/>
                  <el-input v-model.number="step.params.y" size="small" placeholder="Y" style="width:80px"/>
                  <span style="font-size: 12px; color: #666; margin-left: 5px;">后等待(秒):</span>
                  <el-input-number v-model.number="step.post_wait" :min="0" step="0.5" size="small" style="width:100px"/>
                </template>
                <template v-if="step.action === 'swipe'">
                  <el-input v-model.number="step.params.sx" size="small" placeholder="起点X" style="width:75px"/>
                  <el-input v-model.number="step.params.sy" size="small" placeholder="起点Y" style="width:75px"/>
                  <el-input v-model.number="step.params.ex" size="small" placeholder="终点X" style="width:75px"/>
                  <el-input v-model.number="step.params.ey" size="small" placeholder="终点Y" style="width:75px"/>
                  <el-input v-model.number="step.params.duration" size="small" placeholder="滑动ms" style="width:80px"/>
                </template>
                <template v-if="step.action === 'wait'">
                  <el-input v-model.number="step.params.sec" size="small" placeholder="等待秒数" style="width:90px"/>
                </template>
                <el-input v-if="step.action !== 'swipe'" v-model="step.label" size="small" placeholder="截图标签" style="width:160px"/>
                <el-button link type="danger" size="small" @click="caseForm.steps.splice(idx,1)">删除</el-button>
              </div>
            </div>
            <el-button size="small" type="primary" @click="addEmptyStep">+ 添加步骤</el-button>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="caseDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveCase">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, watch } from "vue"
import { ElMessage, ElMessageBox } from "element-plus"
import api from "../utils/api"
import AdminTable from "../components/common/AdminTable.vue"

const props = defineProps({
  subModule: { type: String, default: 'test_list' }
})

const query = reactive({ keyword: "" })
const pageSize = ref(10)
const currentPage = ref(1)

const caseList = ref<any[]>([])
const addButtonText = computed(() => "新增用例")

const caseDialogVisible = ref(false)
const isEditCase = ref(false)
const caseForm = reactive({
  case_id: 0,
  case_name: "",
  steps: [] as any[]
})

const filteredData = computed(() => {
  const kw = query.keyword.toLowerCase()
  return caseList.value.filter(item => item.case_name.toLowerCase().includes(kw))
})
const pagedData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return filteredData.value.slice(start, start + pageSize.value)
})

async function loadCaseList() {
  try {
    const res = await api.getTestCases()
    caseList.value = res.data || []
  } catch (e) {
    ElMessage.error("加载用例列表失败")
  }
}

function refreshData() { loadCaseList() }
function handleAdd() { openCaseDialog() }

function openCaseDialog(row?: any) {
  isEditCase.value = !!row
  caseForm.steps = []
  if (row) {
    caseForm.case_id = row.case_id
    caseForm.case_name = row.case_name
    caseForm.steps = JSON.parse(JSON.stringify(row.steps))
  } else {
    caseForm.case_id = 0
    caseForm.case_name = ""
  }
  caseDialogVisible.value = true
}

function addEmptyStep() {
  const caseName = caseForm.case_name.trim() || "未命名用例"
  const stepIndex = caseForm.steps.length + 1
  caseForm.steps.push({
    action: "click",
    params: {},
    post_wait: 1.0,
    label: `${caseName}_${stepIndex}`
  })
}

async function saveCase() {
  if (!caseForm.case_name) return ElMessage.warning("请填写用例名称")
  if (caseForm.steps.length === 0) return ElMessage.warning("至少添加一条步骤")
  const formattedSteps = JSON.parse(JSON.stringify(caseForm.steps))
  formattedSteps.forEach((step: any, index: number) => {
    if (step.action !== 'swipe') {
      if (!step.label || step.label.startsWith("未命名用例_") || /^.*_\d+$/.test(step.label)) {
        step.label = `${caseForm.case_name}_${index + 1}`
      }
    } else { step.label = "" }
    if (['click', 'double_click'].includes(step.action)) {
      step.post_wait = step.post_wait !== undefined && step.post_wait !== null ? step.post_wait : 1.0
    } else { step.post_wait = 0 }
    if (step.action === 'click' || step.action === 'double_click') {
      step.params = { x: Number(step.params.x) || 0, y: Number(step.params.y) || 0 }
    } else if (step.action === 'swipe') {
      step.params = { sx: Number(step.params.sx) || 0, sy: Number(step.params.sy) || 0, ex: Number(step.params.ex) || 0, ey: Number(step.params.ey) || 0, duration: Number(step.params.duration) || 500 }
    } else if (step.action === 'wait') {
      step.params = { sec: Number(step.params.sec) || 1 }
    } else { step.params = {} }
  })
  const payload = { case_id: caseForm.case_id, case_name: caseForm.case_name, steps: formattedSteps }
  try {
    if (isEditCase.value) await api.updateTestCase(caseForm.case_id, payload)
    else await api.addTestCase(payload)
    caseDialogVisible.value = false
    ElMessage.success("保存成功")
    loadCaseList()
  } catch (e) { ElMessage.error("保存失败") }
}

async function delCase(row: any) {
  await ElMessageBox.confirm("确定删除该用例？")
  await api.deleteTestCase(row.case_id)
  ElMessage.success("已删除")
  loadCaseList()
}

async function runCase(caseId: number) {
  await ElMessageBox.confirm("确定运行该用例？")
  await api.runTestCase(caseId)
  ElMessage.success("任务已提交运行")
}

watch(() => props.subModule, (newVal) => {
  if (newVal === 'test_list') loadCaseList()
})
onMounted(() => { loadCaseList() })
</script>