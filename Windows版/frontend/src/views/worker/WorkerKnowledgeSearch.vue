<template>
  <div class="page-container">
    <el-card>
      <template #header><span>检修知识库查询</span></template>

      <!-- 检索模式切换 -->
      <el-radio-group v-model="searchMode" style="margin-bottom:16px">
        <el-radio-button label="keyword">关键词检索</el-radio-button>
        <el-radio-button label="semantic">语义检索</el-radio-button>
      </el-radio-group>

      <el-input
        v-model="keyword"
        :placeholder="searchMode === 'semantic' ? '输入自然语言描述，语义匹配知识库...' : '输入关键词搜索知识库...'"
        @keyup.enter="search"
        style="margin-bottom:16px"
      >
        <template #append>
          <el-button @click="search" :icon="Search" :loading="loading">搜索</el-button>
        </template>
      </el-input>

      <!-- 语义检索模式提示 -->
      <el-alert
        v-if="searchMode === 'semantic' && semanticMode"
        :title="semanticMode === 'embedding' ? '当前使用 Embedding 向量语义检索' : '当前使用 TF-IDF 增强语义匹配（LLM API 未配置 Embedding）'"
        type="info" :closable="false" show-icon style="margin-bottom:16px"
      />

      <el-table :data="results" v-loading="loading" stripe>
        <el-table-column prop="source_file_name" label="来源文件" min-width="180" show-overflow-tooltip />
        <el-table-column label="文档类型" width="120">
          <template #default="{ row }">{{ docTypeLabel(row.document_type) }}</template>
        </el-table-column>
        <el-table-column prop="title" label="标题" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">{{ row.title || '-' }}</template>
        </el-table-column>
        <el-table-column prop="content" label="内容摘要" min-width="250" show-overflow-tooltip>
          <template #default="{ row }">{{ (row.content || '').slice(0, 100) }}...</template>
        </el-table-column>
        <el-table-column label="相关度" width="100">
          <template #default="{ row }">{{ row.score?.toFixed(2) || '-' }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button size="small" @click="showDetail(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && !results.length && searched" description="未找到匹配结果" />
    </el-card>

    <el-dialog v-model="detailVisible" :title="currentDoc?.title || currentDoc?.source_file_name || '详情'" width="700px">
      <el-descriptions :column="1" border v-if="currentDoc">
        <el-descriptions-item label="来源文件">{{ currentDoc.source_file_name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="文档类型">{{ docTypeLabel(currentDoc.document_type) }}</el-descriptions-item>
        <el-descriptions-item label="标题">{{ currentDoc.title || '-' }}</el-descriptions-item>
        <el-descriptions-item label="相关度">{{ currentDoc.score?.toFixed(4) || '-' }}</el-descriptions-item>
      </el-descriptions>
      <div style="margin-top:16px;white-space:pre-wrap;line-height:1.8">{{ currentDoc?.content || '暂无内容' }}</div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import request from '@/api/request'

const searchMode = ref('keyword')
const keyword = ref('')
const results = ref([])
const loading = ref(false)
const searched = ref(false)
const detailVisible = ref(false)
const currentDoc = ref(null)
const semanticMode = ref('')

const docTypeMap = {
  maintenance_standard: '维保标准',
  repair_manual: '检修手册',
  fault_case: '故障案例',
  inspection_template: '点检模板',
  maintenance_record_template: '维保记录模板'
}

function docTypeLabel(type) {
  return docTypeMap[type] || type || '-'
}

async function search() {
  if (!keyword.value.trim()) return
  loading.value = true
  searched.value = true
  semanticMode.value = ''
  try {
    const endpoint = searchMode.value === 'semantic' ? '/api/search/semantic' : '/api/search'
    const res = await request.post(endpoint, { query: keyword.value, top_k: 10 })
    results.value = res?.results || []
    if (searchMode.value === 'semantic' && res?.mode) {
      semanticMode.value = res.mode
    }
  } catch (err) {
    results.value = []
    ElMessage.error(err?.response?.data?.detail || '搜索失败，请重试')
  } finally { loading.value = false }
}

function showDetail(row) { currentDoc.value = row; detailVisible.value = true }
</script>

<style scoped>
.page-container { padding: 0; }
</style>
