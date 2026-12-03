<template>
  <div class="page repair-advice-page">
    <div class="page-header">
      <div>
        <h1>智能检修建议</h1>
        <p>输入设备信息与故障现象，系统将基于知识库检索结果生成标准化检修辅助建议。</p>
      </div>
    </div>

    <div class="advice-layout">
      <el-card class="input-card" shadow="never">
        <template #header>
          <div class="card-title">
            <span>故障输入</span>
            <small>RAG 检修建议生成</small>
          </div>
        </template>

        <el-form :model="form" label-position="top" class="advice-form">
          <el-form-item label="设备名称">
            <el-input
              v-model.trim="form.device_name"
              clearable
              placeholder="请输入设备名称，例如曳引电梯"
            />
          </el-form-item>
          <el-form-item label="设备型号">
            <el-input
              v-model.trim="form.device_model"
              clearable
              placeholder="请输入设备型号，例如TX-1000"
            />
          </el-form-item>
          <el-form-item label="故障现象" required>
            <el-input
              v-model.trim="form.fault_description"
              type="textarea"
              :rows="6"
              maxlength="1000"
              show-word-limit
              placeholder="请输入故障现象，例如：电梯停在层站，不关门"
            />
          </el-form-item>
          <el-form-item label="检索知识片段数量">
            <el-select v-model="form.top_k" placeholder="请选择">
              <el-option
                v-for="item in topKOptions"
                :key="item"
                :label="`${item} 个片段`"
                :value="item"
              />
            </el-select>
          </el-form-item>
        </el-form>

        <div class="example-section">
          <div class="section-label">快捷故障示例</div>
          <div class="example-list">
            <el-button
              v-for="example in faultExamples"
              :key="example"
              round
              size="small"
              type="primary"
              plain
              @click="useExample(example)"
            >
              {{ example }}
            </el-button>
          </div>
        </div>

        <div class="action-row">
          <el-button type="primary" :loading="generating" @click="handleGenerate">
            生成检修建议
          </el-button>
          <el-button @click="handleClear">清空</el-button>
        </div>
      </el-card>

      <div class="result-column">
        <el-card class="result-card" shadow="never">
          <template #header>
            <div class="result-header">
              <div class="card-title">
                <span>检修建议</span>
                <small v-if="recordId">生成记录ID：{{ recordId }}</small>
              </div>
              <el-button
                type="primary"
                plain
                size="small"
                :disabled="!answer"
                @click="copyAnswer"
              >
                复制
              </el-button>
            </div>
          </template>

          <div v-if="generating" class="loading-result">
            <el-icon class="is-loading"><Loading /></el-icon>
            <span>正在生成检修建议，请稍候……</span>
          </div>
          <el-empty v-else-if="!answer && !noContext" description="输入故障现象后，可在此查看生成的检修建议" />
          
          <!-- 无匹配提示 -->
          <el-alert v-else-if="noContext" type="warning" :closable="false" show-icon>
            {{ noContextMsg }}
          </el-alert>

          <!-- 结构化展示 -->
          <div v-else-if="answer" class="advice-sections">
            <div v-for="(section, idx) in parsedSections" :key="idx" class="advice-section" :style="{ borderLeftColor: section.color }">
              <div class="section-header">
                <el-icon :color="section.color"><component :is="section.icon" /></el-icon>
                <span class="section-title" :style="{ color: section.color }">{{ section.title }}</span>
              </div>
              <div class="section-body">{{ section.content }}</div>
            </div>
          </div>
        </el-card>

        <el-card class="reference-card" shadow="never">
          <template #header>
            <div class="card-title">
              <span>参考知识来源</span>
              <small>{{ references.length }} 条参考片段 · 点击行查看原文</small>
            </div>
          </template>

          <el-empty v-if="references.length === 0" description="暂无参考来源" />
          <el-table v-else :data="references" border stripe row-key="chunk_id" class="ref-table" @row-click="handleRefClick">
            <el-table-column prop="source_file_name" label="来源文件" min-width="180" show-overflow-tooltip />
            <el-table-column label="文档类型" min-width="130">
              <template #default="{ row }">
                {{ getDocumentTypeLabel(row.document_type) }}
              </template>
            </el-table-column>
            <el-table-column prop="chunk_index" label="文本块" width="90" />
            <el-table-column label="相关度" width="100">
              <template #default="{ row }">
                {{ formatScore(row.score) }}
              </template>
            </el-table-column>
            <el-table-column label="操作" width="90">
              <template #default>
                <el-button size="small" link type="primary">查看原文</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </div>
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
  </div>
</template>

<script setup>
import { reactive, ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading, View, WarningFilled, Tools, Document, InfoFilled } from '@element-plus/icons-vue'
import { generateRepairAdvice } from '@/api/qa'
import request from '@/api/request'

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

const form = reactive({
  device_name: '',
  device_model: '',
  fault_description: '',
  top_k: 5
})

const generating = ref(false)
const answer = ref('')
const references = ref([])
const recordId = ref(null)
const noContext = ref(false)
const noContextMsg = ref('')

// chunk 弹窗
const chunkDialogVisible = ref(false)
const chunkLoading = ref(false)
const chunkData = ref(null)

function getDocumentTypeLabel(value) {
  return documentTypeOptions.find((item) => item.value === value)?.label || value || '-'
}

function formatScore(value) {
  const score = Number(value)
  return Number.isFinite(score) ? score.toFixed(2) : '-'
}

function useExample(example) {
  form.fault_description = example
}

// 节标题配置
const sectionConfig = [
  { title: '故障概述', keywords: ['故障概述', '概述'], icon: 'InfoFilled', color: '#409eff' },
  { title: '可能原因', keywords: ['可能原因', '原因分析', '原因'], icon: 'WarningFilled', color: '#e6a23c' },
  { title: '检修步骤', keywords: ['检修步骤', '维修步骤', '处理步骤', '步骤'], icon: 'Tools', color: '#67c23a' },
  { title: '安全提示', keywords: ['安全提示', '安全注意', '安全'], icon: 'View', color: '#f56c6c' },
  { title: '参考来源', keywords: ['参考来源', '参考'], icon: 'Document', color: '#909399' }
]

const parsedSections = computed(() => {
  if (!answer.value) return []
  const text = answer.value
  const lines = text.split('\n')
  let currentSection = null
  let currentLines = []
  const sections = []

  for (const line of lines) {
    const trimmed = line.trim()
    if (!trimmed) continue

    let matched = false
    for (const cfg of sectionConfig) {
      for (const kw of cfg.keywords) {
        if (trimmed.includes(kw) && (trimmed.length <= kw.length + 10 || /^\d+\.?\s*/.test(trimmed))) {
          if (currentSection) {
            sections.push({ ...currentSection, content: currentLines.join('\n').trim() })
          }
          currentSection = { title: cfg.title, icon: cfg.icon, color: cfg.color }
          currentLines = []
          matched = true
          break
        }
      }
      if (matched) break
    }
    if (!matched) {
      currentLines.push(line)
    }
  }
  if (currentSection) {
    sections.push({ ...currentSection, content: currentLines.join('\n').trim() })
  }

  if (sections.length === 0 && text) {
    sections.push({ title: '检修建议', icon: 'Document', color: '#409eff', content: text })
  }

  return sections
})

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
      device_name: form.device_name.trim(),
      device_model: form.device_model.trim(),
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
      ElMessage.success('检修建议生成成功')
    }
  } catch {
    // request.js already displays backend messages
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
      textarea.setAttribute('readonly', '')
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
</script>

<style scoped>
.repair-advice-page {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.advice-layout {
  display: grid;
  grid-template-columns: minmax(320px, 35%) minmax(0, 65%);
  gap: 18px;
  align-items: start;
}

.input-card,
.result-card,
.reference-card {
  border: 1px solid rgba(30, 92, 180, 0.08);
  border-radius: 10px;
  box-shadow: 0 10px 30px rgba(16, 41, 84, 0.06);
}

.card-title {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.card-title span {
  color: #17233d;
  font-size: 16px;
  font-weight: 700;
}

.card-title small {
  color: #7a869a;
  font-size: 12px;
}

.advice-form :deep(.el-select) {
  width: 100%;
}

.advice-form :deep(.el-textarea__inner) {
  line-height: 1.6;
  resize: vertical;
}

.example-section {
  border-top: 1px solid #edf1f7;
  margin-top: 4px;
  padding-top: 16px;
}

.section-label {
  color: #4d5f7a;
  font-size: 13px;
  font-weight: 700;
  margin-bottom: 10px;
}

.example-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.example-list .el-button {
  margin-left: 0;
  white-space: normal;
  height: auto;
  min-height: 28px;
  line-height: 1.35;
  padding: 6px 12px;
}

.action-row {
  display: flex;
  gap: 10px;
  margin-top: 20px;
}

.result-column {
  display: flex;
  flex-direction: column;
  gap: 18px;
  min-width: 0;
}

.result-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.result-card :deep(.el-card__body) {
  min-height: 360px;
}

.loading-result {
  min-height: 320px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: #2f6fed;
  font-size: 15px;
}

/* 结构化建议展示 */
.advice-sections {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.advice-section {
  background: #f5f7fa;
  border-radius: 8px;
  padding: 14px 16px;
  border-left: 3px solid #dcdfe6;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
}

.section-title {
  font-size: 14px;
  font-weight: 700;
}

.section-body {
  color: #303133;
  font-size: 14px;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
}

.ref-table :deep(.el-table__row) {
  cursor: pointer;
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

@media (max-width: 1180px) {
  .advice-layout {
    grid-template-columns: 1fr;
  }

  .result-card :deep(.el-card__body) {
    min-height: 260px;
  }
}

@media (max-width: 760px) {
  .action-row,
  .result-header {
    align-items: stretch;
    flex-direction: column;
  }
}
</style>
