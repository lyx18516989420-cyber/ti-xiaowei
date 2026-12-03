<template>
  <div class="qa-page">
    <div class="page-header">
      <div>
        <h1>检修建议复核</h1>
        <p>审核工人端生成的检修建议记录，对 LLM 输出进行标注、修正并回写知识库；如需补充生成可使用右侧生成面板</p>
      </div>
    </div>

    <div class="review-layout">
      <!-- 左侧主体：复核列表 -->
      <div class="review-main">
        <!-- 筛选 -->
        <el-card class="filter-card" shadow="never">
          <el-form :inline="true" :model="searchForm" class="filter-form">
            <el-form-item label="状态">
              <el-select v-model="searchForm.status" clearable placeholder="全部状态" style="width:130px">
                <el-option v-for="opt in statusOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
              </el-select>
            </el-form-item>
            <el-form-item label="标注">
              <el-select v-model="searchForm.is_correct" clearable placeholder="全部标注" style="width:130px">
                <el-option v-for="opt in annotationFilterOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
              </el-select>
            </el-form-item>
            <el-form-item label="关键词">
              <el-input v-model="searchForm.keyword" placeholder="故障描述/设备/建议内容" clearable style="width:240px" @keyup.enter="handleSearch" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleSearch">搜索</el-button>
              <el-button @click="handleReset">重置</el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 列表 -->
        <el-table :data="records" v-loading="loading" stripe border style="width:100%;margin-top:12px">
          <el-table-column prop="id" label="ID" width="70" />
          <el-table-column prop="username" label="来源用户" width="110">
            <template #default="{ row }">
              <div class="user-cell">
                <el-avatar :size="22" class="user-avatar">{{ (row.username || '?').charAt(0).toUpperCase() }}</el-avatar>
                <span>{{ row.username || '-' }}</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column prop="device_name" label="设备" width="130" show-overflow-tooltip>
            <template #default="{ row }">{{ row.device_name || '-' }}{{ row.device_model ? ` / ${row.device_model}` : '' }}</template>
          </el-table-column>
          <el-table-column prop="fault_description" label="故障描述" min-width="200" show-overflow-tooltip />
          <el-table-column prop="status" label="状态" width="90">
            <template #default="{ row }">
              <el-tag :type="statusMap[row.status]?.type || 'info'" size="small">
                {{ statusMap[row.status]?.label || row.status }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="标注" width="100">
            <template #default="{ row }">
              <el-tag v-if="row.is_correct" :type="annotationMap[row.is_correct]?.type || 'info'" size="small" effect="light">
                {{ annotationMap[row.is_correct]?.label || row.is_correct }}
              </el-tag>
              <el-tag v-else type="info" size="small" effect="plain">待复核</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="created_at" label="生成时间" width="160">
            <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="190" fixed="right">
            <template #default="{ row }">
              <el-button size="small" @click="openDetail(row)">详情</el-button>
              <el-button size="small" :type="getAnnotateBtnType(row)" @click="openAnnotateDialog(row)">
                {{ row.is_correct ? '修改标注' : '复核' }}
              </el-button>
            </template>
          </el-table-column>
        </el-table>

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

        <!-- 统计卡片 -->
        <div class="stats-row" v-if="statsLoaded">
          <div class="stat-item">
            <div class="stat-label">总记录</div>
            <div class="stat-value">{{ stats.total }}</div>
          </div>
          <div class="stat-item stat-pending">
            <div class="stat-label">待复核</div>
            <div class="stat-value">{{ stats.pending }}</div>
          </div>
          <div class="stat-item stat-correct">
            <div class="stat-label">正确</div>
            <div class="stat-value">{{ stats.correct }}</div>
          </div>
          <div class="stat-item stat-partial">
            <div class="stat-label">部分正确</div>
            <div class="stat-value">{{ stats.partial }}</div>
          </div>
          <div class="stat-item stat-incorrect">
            <div class="stat-label">不正确</div>
            <div class="stat-value">{{ stats.incorrect }}</div>
          </div>
          <div class="stat-item stat-kb">
            <div class="stat-label">已回写知识库</div>
            <div class="stat-value">{{ stats.savedToKb }}</div>
          </div>
        </div>
      </div>

      <!-- 右侧：补充生成面板（折叠式） -->
      <el-card class="generate-panel" shadow="never">
        <template #header>
          <div class="panel-header" @click="toggleGeneratePanel">
            <div class="card-title">
              <span>补充生成建议</span>
              <small>管理员补充生成检修建议</small>
            </div>
            <el-icon class="toggle-icon" :class="{ expanded: generatePanelOpen }"><ArrowDown /></el-icon>
          </div>
        </template>

        <el-collapse-transition>
          <div v-show="generatePanelOpen">
            <el-form :model="form" label-position="top" class="advice-form">
              <el-form-item label="设备名称">
                <el-input v-model.trim="form.device_name" clearable placeholder="例如曳引电梯" />
              </el-form-item>
              <el-form-item label="设备型号">
                <el-input v-model.trim="form.device_model" clearable placeholder="例如TX-1000" />
              </el-form-item>
              <el-form-item label="故障现象" required>
                <el-input
                  v-model.trim="form.fault_description"
                  type="textarea"
                  :rows="4"
                  maxlength="1000"
                  show-word-limit
                  placeholder="例如：电梯停在层站，不关门"
                />
              </el-form-item>
              <el-form-item label="检索片段数">
                <el-select v-model="form.top_k" placeholder="请选择" style="width:100%">
                  <el-option v-for="item in topKOptions" :key="item" :label="`${item} 个片段`" :value="item" />
                </el-select>
              </el-form-item>
            </el-form>

            <div class="example-section">
              <div class="section-label">快捷示例</div>
              <div class="example-list">
                <el-button
                  v-for="example in faultExamples"
                  :key="example"
                  round
                  size="small"
                  type="primary"
                  plain
                  @click="form.fault_description = example"
                >{{ example }}</el-button>
              </div>
            </div>

            <div class="action-row">
              <el-button type="primary" :loading="generating" @click="handleGenerate">生成建议</el-button>
              <el-button @click="handleClear">清空</el-button>
            </div>

            <div v-if="generating" class="loading-result">
              <el-icon class="is-loading"><Loading /></el-icon>
              <span>正在生成……</span>
            </div>
            <el-alert v-else-if="noContext" type="warning" :closable="false" show-icon class="gen-alert">{{ noContextMsg }}</el-alert>
            <div v-else-if="answer" class="gen-result">
              <div class="gen-result-header">
                <span class="gen-label">生成结果</span>
                <el-button type="primary" link size="small" @click="copyAnswer">复制</el-button>
              </div>
              <div class="advice-text gen-answer">{{ answer }}</div>
              <div v-if="references.length" class="gen-refs">
                <div class="gen-refs-label">参考来源 ({{ references.length }})</div>
                <div class="gen-refs-list">
                  <div v-for="(ref, idx) in references" :key="idx" class="gen-ref-item" @click="handleRefClick(ref)">
                    <span class="ref-name">{{ ref.source_file_name || '未知文件' }}</span>
                    <span class="ref-score">{{ formatScore(ref.score) }}</span>
                  </div>
                </div>
              </div>
              <div v-if="recordId" class="gen-record-id">记录ID：{{ recordId }}</div>
            </div>
          </div>
        </el-collapse-transition>
      </el-card>
    </div>

    <!-- chunk 原文弹窗 -->
    <el-dialog v-model="chunkDialogVisible" title="知识片段原文" width="640px">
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

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="检修建议记录详情" width="780px" :close-on-click-modal="false">
      <template v-if="detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="记录ID">{{ detail.id }}</el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="statusMap[detail.status]?.type || 'info'" size="small">
              {{ statusMap[detail.status]?.label || detail.status }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="来源用户">{{ detail.username }}</el-descriptions-item>
          <el-descriptions-item label="模型">{{ detail.llm_model || '-' }}</el-descriptions-item>
          <el-descriptions-item label="设备名称">{{ detail.device_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="设备型号">{{ detail.device_model || '-' }}</el-descriptions-item>
          <el-descriptions-item label="生成时间" :span="2">{{ formatTime(detail.created_at) }}</el-descriptions-item>
          <el-descriptions-item label="故障描述" :span="2">{{ detail.fault_description }}</el-descriptions-item>
          <el-descriptions-item label="错误信息" :span="2" v-if="detail.error_message">
            <span style="color:#f56c6c">{{ detail.error_message }}</span>
          </el-descriptions-item>
        </el-descriptions>

        <div v-if="detail.answer" style="margin-top:16px">
          <h4 style="margin:0 0 8px;font-size:14px;color:#303133">原始 AI 检修建议</h4>
          <div class="advice-text">{{ detail.answer }}</div>
        </div>

        <div v-if="detail.references_json && detail.references_json.length" style="margin-top:16px">
          <h4 style="margin:0 0 8px;font-size:14px;color:#303133">参考知识来源 ({{ detail.references_json.length }})</h4>
          <el-table :data="detail.references_json" size="small" border @row-click="handleRefClick" class="ref-table">
            <el-table-column prop="source_file_name" label="来源文件" min-width="180" show-overflow-tooltip />
            <el-table-column label="类型" width="100">
              <template #default="{ row }">{{ getDocumentTypeLabel(row.document_type) }}</template>
            </el-table-column>
            <el-table-column prop="chunk_index" label="块号" width="60" />
            <el-table-column label="相关度" width="80">
              <template #default="{ row }">{{ formatScore(row.score) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="80">
              <template #default><el-button size="small" link type="primary">查看原文</el-button></template>
            </el-table-column>
          </el-table>
        </div>

        <div v-if="detail.is_correct" style="margin-top:16px">
          <h4 style="margin:0 0 8px;font-size:14px;color:#303133">复核标注信息</h4>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="标注结果">
              <el-tag :type="annotationMap[detail.is_correct]?.type || 'info'" size="small">
                {{ annotationMap[detail.is_correct]?.label || detail.is_correct }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item v-if="detail.correction" label="修正内容">
              <div class="advice-text" style="max-height:200px">{{ detail.correction }}</div>
            </el-descriptions-item>
            <el-descriptions-item v-if="detail.correction_note" label="标注说明">{{ detail.correction_note }}</el-descriptions-item>
            <el-descriptions-item v-if="detail.corrected_at" label="标注时间">{{ formatTime(detail.corrected_at) }}</el-descriptions-item>
            <el-descriptions-item v-if="detail.saved_to_knowledge" label="已回写知识库">
              <el-tag type="success" size="small">修正内容已纳入知识库</el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </div>

        <div style="margin-top:16px;text-align:center">
          <el-button type="warning" @click="openAnnotateDialog(detail)">
            {{ detail.is_correct ? '修改标注' : '复核此建议' }}
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 标注与修正弹窗 -->
    <el-dialog
      v-model="annotateDialogVisible"
      title="检修建议复核 — 标注与修正"
      width="700px"
      append-to-body
      :close-on-click-modal="false"
    >
      <div v-if="annotateTarget" class="annotate-content">
        <div class="annotate-meta">
          <el-tag size="small" type="info">记录 #{{ annotateTarget.id }}</el-tag>
          <el-tag size="small" type="info">{{ annotateTarget.username || '未知用户' }}</el-tag>
          <el-tag size="small" type="info">{{ formatTime(annotateTarget.created_at) }}</el-tag>
        </div>
        <div class="annotate-section">
          <h4>原始 AI 建议</h4>
          <div class="advice-text" style="max-height:180px">{{ annotateTarget.answer || '(无建议内容)' }}</div>
        </div>
        <div class="annotate-section" v-if="annotateTarget.fault_description">
          <h4>故障描述</h4>
          <div class="fault-desc">{{ annotateTarget.fault_description }}</div>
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
              placeholder="对 AI 建议进行修正或补充。修正后的内容将替换原始建议展示给工人。"
            />
            <div style="margin-top:4px">
              <el-button size="small" link type="primary" @click="copyOriginalToCorrection">复制原始建议到修正框</el-button>
            </div>
          </el-form-item>
          <el-form-item label="标注说明">
            <el-input v-model="annotateForm.correction_note" type="textarea" :rows="2" placeholder="可选：说明标注理由或修正原因" />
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
        <el-button type="primary" :loading="annotateLoading" @click="submitAnnotation">提交复核</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { reactive, ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading, ArrowDown, View, WarningFilled, Tools, Document, InfoFilled } from '@element-plus/icons-vue'
import { generateRepairAdvice } from '@/api/qa'
import request from '@/api/request'

// ===== 复核统计 =====
const statsLoaded = ref(false)
const stats = reactive({ total: 0, pending: 0, correct: 0, partial: 0, incorrect: 0, savedToKb: 0 })

// ===== 补充生成面板（折叠） =====
const generatePanelOpen = ref(false)
function toggleGeneratePanel() {
  generatePanelOpen.value = !generatePanelOpen.value
}

const topKOptions = [3, 5, 8, 10]
const faultExamples = [
  '电梯停在层站，不关门',
  '扶梯运行时有异响',
  '控制柜显示E35故障码',
  '轿厢门反复开关，无法正常关闭'
]
const documentTypeOptions = [
  { label: '维保标准', value: 'maintenance_standard' },
  { label: '检修手册', value: 'repair_manual' },
  { label: '故障案例', value: 'fault_case' },
  { label: '点检模板', value: 'inspection_template' },
  { label: '维保记录模板', value: 'maintenance_record_template' }
]

const form = reactive({ device_name: '', device_model: '', fault_description: '', top_k: 5 })
const generating = ref(false)
const answer = ref('')
const references = ref([])
const recordId = ref(null)
const noContext = ref(false)
const noContextMsg = ref('')

async function handleGenerate() {
  if (!form.fault_description.trim()) {
    ElMessage.warning('请输入故障现象')
    return
  }
  generating.value = true
  answer.value = ''
  references.value = []
  recordId.value = null
  noContext.value = false
  try {
    const data = await generateRepairAdvice({
      device_name: form.device_name.trim() || undefined,
      device_model: form.device_model.trim() || undefined,
      fault_description: form.fault_description.trim(),
      top_k: form.top_k
    })
    answer.value = data?.answer || ''
    references.value = Array.isArray(data?.references) ? data.references : []
    recordId.value = data?.record_id || null
    if (!answer.value) {
      noContext.value = true
      noContextMsg.value = '知识库中暂无与该故障相关的资料，建议查阅设备厂家维修手册或联系技术支持。'
    } else {
      ElMessage.success('检修建议生成成功，已加入复核列表')
      await fetchRecords()
    }
  } catch {
    // request.js 已处理错误提示
  } finally {
    generating.value = false
  }
}

function handleClear() {
  form.device_name = ''
  form.device_model = ''
  form.fault_description = ''
  form.top_k = 5
  answer.value = ''
  references.value = []
  recordId.value = null
  noContext.value = false
}

async function copyAnswer() {
  if (!answer.value) return
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(answer.value)
    } else {
      const textarea = document.createElement('textarea')
      textarea.value = answer.value
      textarea.style.position = 'fixed'
      textarea.style.left = '-9999px'
      document.body.appendChild(textarea)
      textarea.select()
      document.execCommand('copy')
      document.body.removeChild(textarea)
    }
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败，请手动选择文本复制')
  }
}

// ===== chunk 原文弹窗 =====
const chunkDialogVisible = ref(false)
const chunkLoading = ref(false)
const chunkData = ref(null)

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

// ===== 复核列表 =====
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
const annotationFilterOptions = [
  { label: '待复核', value: 'pending' },
  { label: '正确', value: 'correct' },
  { label: '部分正确', value: 'partial' },
  { label: '不正确', value: 'incorrect' }
]

const records = ref([])
const loading = ref(false)
const pagination = reactive({ page: 1, pageSize: 10, total: 0 })
const searchForm = reactive({ keyword: '', status: '', is_correct: '' })

const detailVisible = ref(false)
const detail = ref(null)

function getAnnotateBtnType(row) {
  if (row.is_correct === 'correct') return 'success'
  if (row.is_correct === 'partial') return 'warning'
  if (row.is_correct === 'incorrect') return 'danger'
  return 'warning'
}

function formatTime(str) {
  if (!str) return '-'
  return new Date(str).toLocaleString('zh-CN')
}

function getDocumentTypeLabel(value) {
  return documentTypeOptions.find((item) => item.value === value)?.label || value || '-'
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
    let items = res?.items || []

    // 前端筛选标注状态（后端暂不支持该参数）
    if (searchForm.is_correct === 'pending') {
      items = items.filter((r) => !r.is_correct)
    } else if (searchForm.is_correct) {
      items = items.filter((r) => r.is_correct === searchForm.is_correct)
    }

    records.value = items
    pagination.total = searchForm.is_correct ? items.length : (res?.total || 0)
    updateStats(res)
  } catch (err) {
    ElMessage.error(err?.response?.data?.detail || '获取记录失败')
  } finally {
    loading.value = false
  }
}

function updateStats(res) {
  // 如果后端返回了统计信息则使用，否则基于当前页估算
  if (res?.stats) {
    Object.assign(stats, res.stats)
  } else {
    // 退化：基于总记录数和当前页估算（不精确但提供参考）
    stats.total = res?.total || 0
    const pageItems = res?.items || []
    stats.pending = pageItems.filter((r) => !r.is_correct).length
    stats.correct = pageItems.filter((r) => r.is_correct === 'correct').length
    stats.partial = pageItems.filter((r) => r.is_correct === 'partial').length
    stats.incorrect = pageItems.filter((r) => r.is_correct === 'incorrect').length
    stats.savedToKb = pageItems.filter((r) => r.saved_to_knowledge).length
  }
  statsLoaded.value = true
}

function handleSearch() {
  pagination.page = 1
  fetchRecords()
}

function handleReset() {
  searchForm.keyword = ''
  searchForm.status = ''
  searchForm.is_correct = ''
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

// ===== 标注与修正 =====
const annotateDialogVisible = ref(false)
const annotateTarget = ref(null)
const annotateLoading = ref(false)
const annotateForm = reactive({ is_correct: 'correct', correction: '', correction_note: '', save_to_knowledge: false })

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
    ElMessage.success(res?.message || '复核标注已提交')
    annotateDialogVisible.value = false
    await fetchRecords()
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
.qa-page { padding: 0; display: flex; flex-direction: column; gap: 18px; }

.page-header { margin-bottom: 4px; }
.page-header h1 { margin: 0; font-size: 1.25rem; color: #303133; }
.page-header p { margin: 4px 0 0; font-size: 13px; color: #909399; }

.review-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  gap: 18px;
  align-items: start;
}

.review-main { min-width: 0; }

.filter-card, .generate-panel {
  border: 1px solid rgba(30, 92, 180, 0.08);
  border-radius: 10px;
  box-shadow: 0 10px 30px rgba(16, 41, 84, 0.06);
}

.filter-card :deep(.el-card__body) { padding: 16px 20px 4px; }
.filter-form :deep(.el-form-item) { margin-bottom: 12px; }

.card-title { display: flex; flex-direction: column; gap: 4px; }
.card-title span { color: #17233d; font-size: 16px; font-weight: 700; }
.card-title small { color: #7a869a; font-size: 12px; }

.user-cell { display: flex; align-items: center; gap: 6px; }
.user-avatar { background: #409eff; color: #fff; font-size: 12px; font-weight: 600; }

.pagination-wrap { display: flex; justify-content: flex-end; margin-top: 12px; }

/* 统计卡片 */
.stats-row {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 12px;
  margin-top: 18px;
}
.stat-item {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 10px;
  padding: 14px 16px;
  text-align: center;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
.stat-label { font-size: 12px; color: #909399; margin-bottom: 6px; }
.stat-value { font-size: 22px; font-weight: 700; color: #303133; }
.stat-pending { border-top: 3px solid #909399; }
.stat-pending .stat-value { color: #909399; }
.stat-correct { border-top: 3px solid #67c23a; }
.stat-correct .stat-value { color: #67c23a; }
.stat-partial { border-top: 3px solid #e6a23c; }
.stat-partial .stat-value { color: #e6a23c; }
.stat-incorrect { border-top: 3px solid #f56c6c; }
.stat-incorrect .stat-value { color: #f56c6c; }
.stat-kb { border-top: 3px solid #409eff; }
.stat-kb .stat-value { color: #409eff; }

/* 右侧生成面板 */
.generate-panel { position: sticky; top: 12px; }
.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;
}
.toggle-icon { transition: transform 0.3s; color: #909399; }
.toggle-icon.expanded { transform: rotate(180deg); }

.advice-form :deep(.el-select) { width: 100%; }
.advice-form :deep(.el-textarea__inner) { line-height: 1.6; resize: vertical; }

.example-section { border-top: 1px solid #edf1f7; margin-top: 4px; padding-top: 14px; }
.section-label { color: #4d5f7a; font-size: 13px; font-weight: 700; margin-bottom: 10px; }
.example-list { display: flex; flex-wrap: wrap; gap: 8px; }
.example-list .el-button { margin-left: 0; white-space: normal; height: auto; min-height: 28px; line-height: 1.35; padding: 6px 12px; }

.action-row { display: flex; gap: 10px; margin-top: 16px; }

.loading-result { min-height: 120px; display: flex; align-items: center; justify-content: center; gap: 10px; color: #2f6fed; font-size: 14px; }

.gen-alert { margin-top: 12px; }

.gen-result { margin-top: 16px; }
.gen-result-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
.gen-label { font-size: 13px; font-weight: 700; color: #303133; }
.gen-answer { max-height: 200px; font-size: 13px; line-height: 1.7; }

.gen-refs { margin-top: 12px; }
.gen-refs-label { font-size: 12px; font-weight: 600; color: #606266; margin-bottom: 6px; }
.gen-refs-list { display: flex; flex-direction: column; gap: 4px; }
.gen-ref-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
  background: #f5f7fa;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;
}
.gen-ref-item:hover { background: #ecf5ff; }
.ref-name { font-size: 12px; color: #303133; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 220px; }
.ref-score { font-size: 12px; color: #909399; flex-shrink: 0; }

.gen-record-id { margin-top: 10px; font-size: 12px; color: #909399; text-align: right; }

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

.ref-table :deep(.el-table__row) { cursor: pointer; }

.annotate-meta { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }
.annotate-section h4 { margin: 0 0 8px; font-size: 14px; color: #303133; }
.annotate-section { margin-bottom: 16px; }
.fault-desc {
  background: #fdf6ec;
  border-radius: 6px;
  padding: 10px 12px;
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
}

@media (max-width: 1100px) {
  .review-layout { grid-template-columns: 1fr; }
  .generate-panel { position: static; }
  .stats-row { grid-template-columns: repeat(3, 1fr); }
}
</style>
