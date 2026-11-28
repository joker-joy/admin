<template>
  <div>
    <div class="table-card">
      <h2 style="color: aquamarine;">账号管理</h2>
      <br>
      <el-table :data="tableData" style="width: 100%" row-key="id">
        <!-- <el-table-column prop="id" label="ID" width="80" /> -->
        <el-table-column label="头像" width="100">
            <template #default="{ row }">
                <el-avatar :size="40" :src="row.avatar">
                {{ row.username.charAt(0).toUpperCase() }}
                </el-avatar>
            </template>
        </el-table-column>
        <el-table-column prop="username" label="账号" />
        <el-table-column label="权限 (角色)">
          <template #default="{ row }">
            <el-tag :type="row.role === 'admin' ? 'danger' : 'info'">
              {{ row.role === 'admin' ? '管理员 (Admin)' : '普通用户 (User)' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="后台权限开关" width="150">
          <template #default="{ row }">
                        <el-switch 
              :model-value="row.role === 'admin'"
              :disabled="row.username === 'admin'"
              active-text="开"
              inactive-text="关"
              @change="(val: any) => toggleRole(row, val as boolean)"
            />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button link type="primary" @click="editRow(row)">编辑</el-button>
            <el-button link type="danger" :disabled="row.username === 'admin'" @click="delRow(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 编辑弹窗（只能改头像，不能改账号） -->
    <el-dialog v-model="dialogVisible" title="编辑账号头像" width="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="账号"><el-input v-model="form.username" disabled /></el-form-item>
        <el-form-item label="头像地址">
          <el-input v-model="form.avatar" placeholder="输入图片URL" />
        </el-form-item>
        <el-form-item label="头像预览">
          <el-avatar :size="60" :src="form.avatar" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveAvatar">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue"
import api from "../utils/api"

const tableData = ref([])
const dialogVisible = ref(false)
const form = reactive({ id: 0, username: "", avatar: "" })

async function loadData() {
  const res: any = await api.get("/admin/users")
  tableData.value = res.data
}

// 切换角色 (开关)
async function toggleRole(row: any, isAdmin: boolean) {
  const newRole = isAdmin ? "admin" : "user"
  try {
    await api.put(`/admin/users/${row.id}`, { role: newRole })
    row.role = newRole
    alert(isAdmin ? "已提升为管理员，该账号可进后台" : "已降级为普通用户，只能访问H5")
  } catch (e) {
    loadData() // 失败则恢复原状
  }
}

// 编辑头像
function editRow(row: any) {
  Object.assign(form, row)
  dialogVisible.value = true
}

async function saveAvatar() {
  await api.put(`/admin/users/${form.id}`, { avatar: form.avatar })
  dialogVisible.value = false
  loadData()
  const currentUser = localStorage.getItem("username") // 需要登录时存过
  if (form.username === currentUser) {
    localStorage.setItem("avatar", form.avatar)
  }
  // 简单粗暴直接刷新页面，保证右上角和列表都是最新的
//   window.location.reload()
}

// 删除
async function delRow(id: number) {
  if (!confirm("确认删除该账号？")) return
  await api.delete(`/admin/users/${id}`)
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.table-card { padding: 20px; border-radius: 4px; }
</style>