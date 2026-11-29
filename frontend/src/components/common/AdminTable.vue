<template>
  <div class="admin-table-wrap">
    <div v-if="showSearch" class="search-bar">
      <div class="filter-group">
        <el-input
          v-model="innerKeyword"
          :placeholder="placeholder"
          style="width: 240px; margin-right: 16px"
          clearable
          @keyup.enter="emit('enter')"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <slot name="left-actions" />
      </div>
      <div class="action-group">
        <slot name="actions" />
      </div>
    </div>

    <div class="table-card">
      <slot name="header" />
      <el-table
        :data="data"
        style="width: 100%"
        :height="tableHeight || undefined"
        :row-key="rowKey"
        v-loading="loading"
      >
        <slot />
      </el-table>

      <div v-if="showPagination" class="pagination">
        <span style="color: #67c23a;">共 {{ total }} 条数据</span>
        <el-select v-model="innerPageSize" style="width: 100px; margin-right: 10px;" @change="handlePageSizeChange">
          <el-option label="10条/页" :value="10" />
          <el-option label="50条/页" :value="50" />
          <el-option label="100条/页" :value="100" />
        </el-select>
        <el-pagination
          layout="prev, pager, next, jumper"
          :total="total"
          :page-size="innerPageSize"
          v-model:current-page="innerCurrentPage"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue"
import { Search } from "@element-plus/icons-vue"

const props = withDefaults(defineProps<{
  data: any[]
  total: number
  keyword?: string
  pageSize?: number
  currentPage?: number
  placeholder?: string
  loading?: boolean
  tableHeight?: string
  rowKey?: string
  showSearch?: boolean
  showPagination?: boolean
}>(), {
  keyword: "",
  pageSize: 10,
  currentPage: 1,
  placeholder: "请输入名称",
  loading: false,
  tableHeight: "",
  rowKey: "",
  showSearch: true,
  showPagination: true,
})

const emit = defineEmits<{
  (e: "enter"): void
  (e: "update:keyword", v: string): void
  (e: "update:pageSize", v: number): void
  (e: "update:currentPage", v: number): void
}>()

const innerKeyword = computed({ get: () => props.keyword ?? "", set: (v) => emit("update:keyword", v) })
const innerPageSize = computed({ get: () => props.pageSize ?? 10, set: (v) => emit("update:pageSize", v) })
const innerCurrentPage = computed({ get: () => props.currentPage ?? 1, set: (v) => emit("update:currentPage", v) })

function handlePageSizeChange() { innerCurrentPage.value = 1 }
</script>

<style scoped>
.search-bar { padding: 20px; border-radius: 4px; display: flex; justify-content: space-between; align-items: center; }
.filter-group { display: flex; }
.action-group { display: flex; align-items: center; gap: 16px; }
.table-card { padding: 20px; border-radius: 4px; }
.pagination { display: flex; justify-content: space-between; align-items: center; margin-top: 20px; }
</style>