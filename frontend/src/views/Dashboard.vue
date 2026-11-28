<template>
  <div class="dashboard">
    <!-- 1. 搜索与操作区 (统一对齐) -->
    <div class="search-bar">
      <div class="filter-group">
        <el-input 
          v-model="query.keyword" 
          placeholder="请输入名称或代码" 
          style="width: 240px; margin-right: 16px" 
          clearable 
          @keyup.enter="handleSearch"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button type="primary" @click="handleSearch">查询</el-button>
        <el-button @click="handleReset">重置</el-button>
      </div>
      
      <div class="action-group">
        <el-button type="primary" @click="fetchData" :loading="fetching">
          获取数据
        </el-button>
        <div class="progress-box" v-if="fetching || showProgress">
          <span style="font-size: 12px; color: #666; margin-right: 8px;">获取进度</span>
          <el-progress :percentage="progress" :stroke-width="10" style="width: 150px;" />
        </div>
      </div>
    </div>

    <!-- 2. 主表格区 -->
    <div class="table-card">
      <el-table :data="pagedData" style="width: 100%" height="500px" row-key="id">
        <el-table-column prop="code" label="代码" width="80" />
        <el-table-column prop="name" label="股票名称" width="100" />
        <el-table-column prop="latest_price" label="最新价" width="80" />
        <el-table-column prop="change_pct" label="涨跌幅" width="80">
          <template #default="{ row }">
            <span :style="{ color: Number(row.change_pct) > 0 ? '#f56c6c' : '#67c23a' }">
              {{ row.change_pct }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="turnover" label="换手率" width="80" />
        <el-table-column prop="vol_ratio" label="量比" width="80" />
        <el-table-column prop="amplitude" label="振幅" width="80" />
        
        <el-table-column label="成交额" width="80">
          <template #default="{ row }">{{ formatNumber(row.amount) }}</template>
        </el-table-column>
        <el-table-column prop="pe" label="市盈率" width="80" />
        <el-table-column label="流通市值" width="100">
          <template #default="{ row }">{{ formatNumber(row.circ_mv) }}</template>
        </el-table-column>
        
        <el-table-column prop="change_60d" label="60天涨跌" width="100">
          <template #default="{ row }">
            <span :style="{ color: Number(row.change_60d) < 0 ? '#67c23a' : '#f56c6c' }">
              {{ row.change_60d }}%
            </span>
          </template>
        </el-table-column>
        
        <el-table-column prop="change_ytd" label="年初至今" width="100">
          <template #default="{ row }">
            <span :style="{ color: Number(row.change_ytd) < 0 ? '#67c23a' : '#f56c6c' }">
              {{ row.change_ytd }}%
            </span>
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openHistory(row.code)">查看历史</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 统一分页区 -->
      <div class="pagination">
        <span style="color: #67c23a;">共 {{ total }} 条数据</span>
        <el-select v-model="pageSize" style="width: 100px; margin-right: 10px;" @change="currentPage = 1">
          <el-option label="10条/页" :value="10" />
          <el-option label="50条/页" :value="50" />
          <el-option label="100条/页" :value="100" />
        </el-select>
        <el-pagination 
          layout="prev, pager, next, jumper" 
          :total="total" 
          :page-size="pageSize"
          v-model:current-page="currentPage"
        />
      </div>
    </div>

    <!-- 3. 历史数据弹窗 -->
    <el-dialog v-model="historyVisible" :title="`${currentStockName} (${currentStockCode}) - 历史数据`" width="90%">
      <el-table :data="historyData" height="500" style="width: 100%">
        <el-table-column prop="record_date" label="日期" width="100" fixed="left" />
        <el-table-column prop="latest_price" label="最新价" width="70" />
        <el-table-column prop="change_pct" label="涨跌幅" width="70" />
        <el-table-column prop="change_amt" label="涨跌额" width="70" />
        <el-table-column label="成交量" width="80">
          <template #default="{ row }">{{ formatNumber(row.volume) }}</template>
        </el-table-column>
        <el-table-column label="成交额" width="70">
          <template #default="{ row }">{{ formatNumber(row.amount) }}</template>
        </el-table-column>
        <el-table-column prop="amplitude" label="振幅" width="60" />
        <el-table-column prop="high" label="最高" width="60" />
        <el-table-column prop="low" label="最低" width="60" />
        <el-table-column prop="open" label="今开" width="60" />
        <el-table-column prop="prev_close" label="昨收" width="60" />
        <el-table-column prop="vol_ratio" label="量比" width="60" />
        <el-table-column prop="turnover" label="换手率" width="70" />
        <el-table-column prop="pe" label="市盈率" width="70" />
        <el-table-column prop="pb" label="市净率" width="70" />
        <el-table-column label="总市值" width="80">
          <template #default="{ row }">{{ formatNumber(row.total_mv) }}</template>
        </el-table-column>
        <el-table-column label="流通市值" width="80">
          <template #default="{ row }">{{ formatNumber(row.circ_mv) }}</template>
        </el-table-column>
        <el-table-column prop="change_60d" label="60日涨跌幅" width="100" />
        <el-table-column prop="change_ytd" label="年初至今涨跌幅" width="130" />
        
        <el-table-column label="操作" width="60" fixed="right">
          <template #default="{ row }">
            <el-button link type="danger" @click="deleteHistory(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from "vue"
import { ElMessageBox, ElMessage } from "element-plus"
import { Search } from "@element-plus/icons-vue"
import api from "../utils/api"

const query = reactive({ keyword: "" })
const tableData = ref<any[]>([])

// --- 分页变量 ---
const pageSize = ref(10)
const currentPage = ref(1)
const total = computed(() => tableData.value.length)
const pagedData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return tableData.value.slice(start, start + pageSize.value)
})

// --- 进度条变量 ---
const fetching = ref(false)
const showProgress = ref(false)
const progress = ref(0)

// --- 历史记录变量 ---
const historyVisible = ref(false)
const historyData = ref<any[]>([])
const currentStockCode = ref("")
const currentStockName = ref("")

// 数字格式化函数

function formatNumber(val: any) {
  if (val === null || val === undefined || val === '') return '--'
  
  // 👇 核心修复：如果是带中文单位的字符串，直接原样返回，不用再算
  if (typeof val === 'string' && (val.includes('亿') || val.includes('万'))) {
    return val
  }

  const num = Number(val)
  if (isNaN(num) || num === 0) return '0'
  
  if (num >= 100000000) {
    return (num / 100000000).toFixed(2) + ' 亿'
  } else if (num >= 10000) {
    return (num / 10000).toFixed(2) + ' 万'
  }
  return Number(num.toFixed(2)).toString()
}

async function loadData() {
  const res: any = await api.get("/admin/dashboard/stocks", { params: query })
  tableData.value = res.data
  currentPage.value = 1
}

function handleSearch() {
  loadData()
}

function handleReset() {
  query.keyword = ""
  loadData()
}

// 抓取数据
async function fetchData() {
  if (fetching.value) return
  fetching.value = true
  showProgress.value = true
  progress.value = 0
  
  const timer = setInterval(() => {
    if (progress.value < 95) progress.value += 1
  }, 1000)

  try {
    const res: any = await api.post("/admin/dashboard/fetch-stocks", null, { timeout: 0 })
    clearInterval(timer)
    progress.value = 100
    
    setTimeout(() => {
      showProgress.value = false
      fetching.value = false
      ElMessage.success(res.msg)
      loadData()
    }, 800)
  } catch (e: any) {
    clearInterval(timer)
    showProgress.value = false
    fetching.value = false
    const msg = e.response?.data?.detail || "获取失败，请检查网络或稍后再试"
    ElMessage.error({ message: msg, duration: 5000, showClose: true })
  }
}

async function openHistory(code: string) {
  currentStockCode.value = code
  const stock = tableData.value.find(s => s.code === code)
  currentStockName.value = stock ? stock.name : ""
  
  const res: any = await api.get(`/admin/dashboard/stocks/${code}/history`)
  historyData.value = res.data
  historyVisible.value = true
}

async function deleteHistory(id: number) {
  try {
    await ElMessageBox.confirm('确认删除这条历史数据吗？', '警告', { type: 'warning' })
    await api.delete(`/admin/dashboard/stocks/${id}`)
    ElMessage.success("删除成功")
    
    const res: any = await api.get(`/admin/dashboard/stocks/${currentStockCode.value}/history`)
    if (res.data.length === 0) {
      historyVisible.value = false
    } else {
      historyData.value = res.data
    }
    loadData() 
  } catch {}
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.search-bar {  padding: 20px; border-radius: 4px; display: flex; justify-content: space-between; align-items: center; }
.filter-group { display: flex; }
.action-group { display: flex; align-items: center; gap: 16px; }
.progress-box { display: flex; align-items: center; }
.table-card { padding: 20px; border-radius: 4px; }
.pagination { display: flex; justify-content: space-between; align-items: center; margin-top: 20px;}
</style>