<template>
  <div class="qa-history-page">
    <div class="page-header">
      <div>
        <h1>检修建议历史记录</h1>
        <p>查看所有智能检修建议的生成记录、状态和参考来源</p>
      </div>
    </div>

    <!-- 筛选栏 -->
    <el-card class="search-card" shadow="never">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" clearable placeholder="全部状态" style="width:140px">
            <el-option v-for="opt in statusOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="searchForm.keyword" placeholder="故障描述/设备名称/建议内容" clearable style="width:260px" @keyup.enter="handleSearch" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">搜索</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 列表 -->
    <el-table :data="records" v-loading="loading" stripe border style="width:100%;margin-top:16px">
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="username" label="用户" width="100" />
      <el-table-column prop="device_name" label="设备名称" width="140" show-overflow-tooltip>
        <template #default="{ row }">{{ row.device_name || '-' }}</template>
      </el-table-column>
      <el-table-column prop="fault_description" label="故障描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusMap[row.status]?.type || 'info'" size="small">
            {{ statusMap[row.status]?.label || row.status }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="标注" width="90">
        <template #default="{ row }">
          <el-tag
            v-if="row.is_correct"
            :type="annotationMap[row.is_correct]?.type || 'info'"
            size="small"
          >
            {{ annotationMap[row.is_correct]?.label || row.is_correct }}
          </el-tag>
          <span v-else style="color:#c0c4cc;font-size:12px">未标注</span>
        </template>
      </el-table-column>
      <el-table-column prop="llm_model" label="模型" width="130" show-overflow-tooltip>
        <template #default="{ row }">{{ row.llm_model || '-' }}</template>
      </el-table-column>
      <el-table-column prop="created_at" label="生成时间" width="170">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="openDetail(row)">详情</el-button>
          <el-button
            size="small"
            :type="row.is_correct ? 'success' : 'warning'"
            @click="openAnnotateDialog(row)"
          >
            {{ row.is_correct ? '已标注' : '标注' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="pagination.page"
        v-model:page-size="pagination.pageSize"
        :total="pagination.total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        @size-change="fetchRecords"
        @current-change="fetchRecords"
      />
    </div>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="建议记录详情" width="750px" :close-on-click-modal="false">
      <template v-if="detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="记录ID">{{ detail.id }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="statusMap[detail.status]?.type || 'info'" size="small">
              {{ statusMap[detail.status]?.label || detail.status }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="用户">{{ detail.username }}</el-descriptions-item>
          <el-descriptions-item label="模型">{{ detail.llm_model || '-' }}</el-descriptions-item>
          <el-descriptions-item label="设备名称">{{ detail.device_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="设备型号">{{ detail.device_model || '-' }}</el-descriptions-item>
          <el-descriptions-item label="生成时间" :span="2">{{ formatTime(detail.created_at) }}</el-descriptions-item>
          <el-descriptions-item label="故障描述" :span="2">{{ detail.fault_description }}</el-descriptions-item>
          <el-descriptions-item label="错误信息" :span="2" v-if="detail.error_message">
            <span style="color:#f56c6c">{{ detail.error_message }}</span>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 建议内容 -->
        <div v-if="detail.answer" style="margin-top:16px">
          <h4 style="margin:0 0 8px;font-size:14px;color:#303133">检修建议</h4>
          <div class="advice-text">{{ detail.answer }}</div>
        </div>

        <!-- 参考来源 -->
        <div v-if="detail.references_json && detail.references_json.length" style="margin-top:16px">
          <h4 style="margin:0 0 8px;font-size:14px;color:#303133">参考知识来源 ({{ detail.references_json.length }})</h4>
          <el-table :data="detail.references_json" size="small" border @row-click="handleRefClick" class="ref-table">
            <el-table-column prop="source_file_name" label="来源文件" min-width="180" show-overflow-tooltip />
            <el-table-column label="类型" width="100">
              <template #default="{ row }">{{ getDocTypeLabel(row.document_type) }}</template>
            </el-table-column>
            <el-table-column prop="chunk_index" label="块号" width="60" />
            <el-table-column label="相关度" width="80">
              <template #default="{ row }">{{ formatScore(row.score) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="80">
              <template #default>
                <el-button size="small" link type="primary">查看原文</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- 标注信息 -->
        <div v-if="detail.is_correct" style="margin-top:16px">
          <h4 style="margin:0 0 8px;font-size:14px;color:#303133">标注信息</h4>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="标注结果">
              <el-tag :type="annotationMap[detail.is_correct]?.type || 'info'" size="small">
                {{ annotationMap[detail.is_correct]?.label || detail.is_correct }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item v-if="detail.correction" label="修正内容">
              <div class="advice-text" style="max-height:200px">{{ detail.correction }}</div>
            </el-descriptions-item>
            <el-descriptions-item v-if="detail.correction_note" label="标注说明">
              {{ detail.correction_note }}
            </el-descriptions-item>
            <el-descriptions-item v-if="detail.corrected_at" label="标注时间">
              {{ formatTime(detail.corrected_at) }}
            </el-descriptions-item>
            <el-descriptions-item v-if="detail.saved_to_knowledge" label="已回写知识库">
              <el-tag type="success" size="small">修正内容已纳入知识库</el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </div>

        <!-- 标注按钮 -->
        <div style="margin-top:16px;text-align:center">
          <el-button type="warning" @click="openAnnotateDialog(detail)">
            {{ detail.is_correct ? '修改标注' : '标注此建议' }}
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- chunk 原文弹窗 -->
    <el-dialog v-model="chunkDialogVisible" title="知识片段原文" width="640px" append-to-body>
      <div v-if="chunkLoading" class="loading-result">
        <el-icon class="is-loading"><Loading /></el-icon>
        <span>加载中……</span>
      </div>
      <template v-else-if="chunkData">
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="来源文件">{{ chunkData.source_file_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="标题">{{ chunkData.title || '-' }}</el-descriptions-item>
          <el-descriptions-item label="文本块序号">{{ chunkData.chunk_index ?? '-' }}</el-descriptions-item>
        </el-descriptions>
        <div class="chunk-content">{{ chunkData.content }}</div>
      </template>
    </el-dialog>

    <!-- 标注与修正弹窗 -->
    <el-dialog
      v-model="annotateDialogVisible"
      title="LLM 输出标注与修正"
      width="680px"
      append-to-body
      :close-on-click-modal="false"
    >
      <div v-if="annotateTarget" class="annotate-content">
        <!-- 原始建议 -->
        <div class="annotate-section">
          <h4>原始 AI 建议</h4>
          <div class="advice-text" style="max-height:180px">{{ annotateTarget.answer || '(无建议内容)' }}</div>
        </div>

        <el-form label-width="100px" style="margin-top:16px">
          <el-form-item label="标注结果">
            <el-radio-group v-model="annotateForm.is_correct">
              <el-radio label="correct">正确</el-radio>
              <el-radio label="partial">部分正确</el-radio>
              <el-radio label="incorrect">不正确</el-radio>
            </el-radio-group>
          </el-form-item>

          <el-form-item label="修正内容">
            <el-input
              v-model="annotateForm.correction"
              type="textarea"
              :rows="6"
              placeholder="对 AI 建议进行修正或补充，可基于原始建议编辑修改。修正后的内容将替换原始建议展示。"
            />
            <div style="margin-top:4px">
              <el-button size="small" link type="primary" @click="copyOriginalToCorrection">
                复制原始建议到修正框
              </el-button>
            </div>
          </el-form-item>

          <el-form-item label="标注说明">
            <el-input
              v-model="annotateForm.correction_note"
              type="textarea"
              :rows="2"
              placeholder="可选：说明标注理由或修正原因"
            />
          </el-form-item>

          <el-form-item label="回写知识库">
            <el-switch v-model="annotateForm.save_to_knowledge" />
            <span style="margin-left:8px;font-size:12px;color:#909399">
              开启后，修正内容将作为新的知识片段纳入知识库，供后续检索使用
            </span>
          </el-form-item>
        </el-form>
      </div>
      <template #footer>
        <el-button @click="annotateDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="annotateLoading" @click="submitAnnotation">
          提交标注
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import request from '@/api/request'

const statusOptions = [
  { label: '成功', value: 'success' },
  { label: '无匹配', value: 'no_context' },
  { label: '失败', value: 'failed' }
]

const statusMap = {
  success: { label: '成功', type: 'success' },
  no_context: { label: '无匹配', type: 'warning' },
  failed: { label: '失败', type: 'danger' }
}

const annotationMap = {
  correct: { label: '正确', type: 'success' },
  partial: { label: '部分正确', type: 'warning' },
  incorrect: { label: '不正确', type: 'danger' }
}

const docTypeMap = {
  maintenance_standard: '维保标准',
  repair_manual: '检修手册',
  fault_case: '故障案例',
  inspection_template: '点检模板',
  maintenance_record_template: '维保记录模板'
}

const records = ref([])
const loading = ref(false)
const pagination = reactive({ page: 1, pageSize: 10, total: 0 })
const searchForm = reactive({ keyword: '', status: '' })

const detailVisible = ref(false)
const detail = ref(null)

const chunkDialogVisible = ref(false)
const chunkLoading = ref(false)
const chunkData = ref(null)

function formatTime(str) {
  if (!str) return '-'
  return new Date(str).toLocaleString('zh-CN')
}

function getDocTypeLabel(value) {
  return docTypeMap[value] || value || '-'
}

function formatScore(value) {
  const score = Number(value)
  return Number.isFinite(score) ? score.toFixed(2) : '-'
}

async function fetchRecords() {
  loading.value = true
  try {
    const params = { page: pagination.page, page_size: pagination.pageSize }
    if (searchForm.keyword) params.keyword = searchForm.keyword
    if (searchForm.status) params.status = searchForm.status
    const res = await request.get('/api/qa/records', { params })
    records.value = res?.items || []
    pagination.total = res?.total || 0
  } catch (err) {
    ElMessage.error(err?.response?.data?.detail || '获取记录失败')
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  pagination.page = 1
  fetchRecords()
}

function handleReset() {
  searchForm.keyword = ''
  searchForm.status = ''
  pagination.page = 1
  fetchRecords()
}

async function openDetail(row) {
  try {
    const res = await request.get(`/api/qa/records/${row.id}`)
    detail.value = res || row
    detailVisible.value = true
  } catch {
    ElMessage.error('获取详情失败')
  }
}

async function handleRefClick(row) {
  if (!row.chunk_id) return
  chunkDialogVisible.value = true
  chunkLoading.value = true
  chunkData.value = null
  try {
    const res = await request.get(`/api/knowledge/chunks/${row.chunk_id}`)
    chunkData.value = res || null
  } catch {
    ElMessage.error('获取原文失败')
    chunkDialogVisible.value = false
  } finally {
    chunkLoading.value = false
  }
}

// ---- 标注与修正 ----
const annotateDialogVisible = ref(false)
const annotateTarget = ref(null)
const annotateLoading = ref(false)
const annotateForm = reactive({
  is_correct: 'correct',
  correction: '',
  correction_note: '',
  save_to_knowledge: false
})

function openAnnotateDialog(row) {
  annotateTarget.value = row
  annotateForm.is_correct = row.is_correct || 'correct'
  annotateForm.correction = row.correction || ''
  annotateForm.correction_note = row.correction_note || ''
  annotateForm.save_to_knowledge = false
  annotateDialogVisible.value = true
}

function copyOriginalToCorrection() {
  if (annotateTarget.value?.answer) {
    annotateForm.correction = annotateTarget.value.answer
  }
}

async function submitAnnotation() {
  if (!annotateTarget.value) return
  if (!annotateForm.is_correct) {
    ElMessage.warning('请选择标注结果')
    return
  }
  annotateLoading.value = true
  try {
    const res = await request.put(`/api/qa/records/${annotateTarget.value.id}/annotate`, {
      is_correct: annotateForm.is_correct,
      correction: annotateForm.correction,
      correction_note: annotateForm.correction_note,
      save_to_knowledge: annotateForm.save_to_knowledge
    })
    ElMessage.success(res?.message || '标注成功')
    annotateDialogVisible.value = false
    // 刷新列表
    await fetchRecords()
    // 更新详情弹窗（如果打开的是同一条记录）
    if (detail.value && detail.value.id === annotateTarget.value.id) {
      detail.value = { ...detail.value, ...res }
    }
  } catch (err) {
    ElMessage.error(err?.response?.data?.detail || '标注失败')
  } finally {
    annotateLoading.value = false
  }
}

onMounted(fetchRecords)
</script>

<style scoped>
.qa-history-page { padding: 0; }

.page-header { margin-bottom: 16px; }
.page-header h1 { margin: 0; font-size: 1.25rem; color: #303133; }
.page-header p { margin: 4px 0 0; font-size: 13px; color: #909399; }

.search-card { border-radius: 10px; }
.search-card :deep(.el-card__body) { padding: 16px 20px 4px; }

.pagination-wrap { display: flex; justify-content: flex-end; margin-top: 16px; }

.advice-text {
  background: #f5f7fa;
  border-radius: 8px;
  padding: 16px;
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.8;
  font-size: 14px;
  color: #303133;
  max-height: 400px;
  overflow-y: auto;
}

.ref-table :deep(.el-table__row) { cursor: pointer; }

.loading-result { display: flex; align-items: center; justify-content: center; gap: 10px; padding: 40px 0; color: #2f6fed; font-size: 15px; }

.chunk-content {
  margin-top: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  padding: 16px;
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.8;
  font-size: 14px;
  color: #303133;
  max-height: 400px;
  overflow-y: auto;
}

.annotate-content {
  padding: 0;
}

.annotate-section h4 {
  margin: 0 0 8px;
  font-size: 14px;
  color: #303133;
}
</style>
