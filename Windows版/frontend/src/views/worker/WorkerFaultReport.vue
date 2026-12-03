<template>
  <div class="page-container">
    <el-card>
      <template #header><span>多模态故障检索与智能检修建议</span></template>
      <el-tabs v-model="activeTab">
        <!-- 文字检索 -->
        <el-tab-pane label="文字检索" name="text">
          <div style="display:flex;gap:8px;margin-bottom:16px">
            <el-input v-model="textQuery" placeholder="描述故障现象..." style="flex:1" @keyup.enter="searchText" />
            <el-button type="primary" @click="searchText" :loading="loading">检索</el-button>
          </div>
        </el-tab-pane>

        <!-- 图片检索（跨模态匹配） -->
        <el-tab-pane label="图片检索" name="image">
          <div class="multimodal-form">
            <el-alert
              title="上传故障现场图片，系统将通过视觉模型分析图片内容，并结合文字描述进行跨模态知识检索，检索完成后可一键生成检修建议"
              type="info" :closable="false" show-icon style="margin-bottom:16px"
            />
            <div class="upload-area">
              <el-upload
                :auto-upload="false"
                :limit="1"
                accept=".jpg,.jpeg,.png,.webp"
                :on-change="handleImageChange"
                :on-remove="handleImageRemove"
                :file-list="imageFileList"
                list-type="picture-card"
                :before-upload="() => false"
              >
                <el-icon class="el-icon--camera"><Camera /></el-icon>
                <template #tip>
                  <div class="upload-tip">支持 JPG/PNG/WEBP，最多1张</div>
                </template>
              </el-upload>
            </div>
            <el-form label-width="80px" style="margin-top:16px">
              <el-form-item label="文字描述">
                <el-input
                  v-model="imageQuery"
                  type="textarea"
                  :rows="3"
                  placeholder="可选：补充故障现象文字描述，与图片识别结果组合检索"
                />
              </el-form-item>
              <el-form-item label="设备型号">
                <el-input v-model="deviceModel" placeholder="可选：输入设备型号，如OTIS-3200" style="max-width:300px" />
              </el-form-item>
              <el-form-item>
                <el-button
                  type="primary"
                  @click="searchByImage"
                  :loading="imageLoading"
                  :disabled="!selectedImage"
                >
                  跨模态检索
                </el-button>
              </el-form-item>
            </el-form>

            <!-- 视觉模型识别结果 -->
            <div v-if="visionResult" class="vision-result">
              <div class="vision-header">
                <el-icon><View /></el-icon>
                <span>视觉模型识别结果</span>
              </div>
              <div class="vision-text">{{ visionResult }}</div>
            </div>
          </div>
        </el-tab-pane>

        <!-- 语音输入 -->
        <el-tab-pane label="语音输入" name="voice">
          <el-alert title="语音输入功能开发中" type="info" :closable="false" show-icon />
        </el-tab-pane>
      </el-tabs>

      <!-- 检索结果 -->
      <el-table :data="results" v-loading="loading || imageLoading" stripe style="margin-top:16px">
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
            <el-button size="small" @click="showDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && !imageLoading && !results.length && searched" description="未找到匹配结果" :image-size="80" />

      <!-- 智能检修建议生成区 -->
      <div v-if="searched && results.length >= 0" class="advice-section">
        <el-divider content-position="left">
          <span class="divider-title">智能检修建议</span>
        </el-divider>

        <div class="advice-action-bar">
          <el-alert
            v-if="!adviceData"
            title="基于上方检索结果，调用大模型生成结构化检修建议（故障概述 / 可能原因 / 检修步骤 / 安全提示 / 参考来源）"
            type="info" :closable="false" show-icon
          />
          <el-button
            v-if="!adviceData"
            type="success"
            @click="generateAdvice"
            :loading="adviceLoading"
            :disabled="!canGenerateAdvice"
            :icon="MagicStick"
            size="large"
          >
            生成检修建议
          </el-button>
        </div>

        <!-- 检修建议卡片 -->
        <div v-if="adviceData" class="advice-card">
          <div class="advice-card-header">
            <el-icon><Document /></el-icon>
            <span class="advice-title">检修建议</span>
            <el-tag v-if="adviceData.status" :type="adviceStatusTag(adviceData.status)" size="small">
              {{ adviceStatusLabel(adviceData.status) }}
            </el-tag>
            <el-tag type="info" size="small">记录ID: {{ adviceData.record_id }}</el-tag>
          </div>
          <div class="advice-body">{{ adviceData.answer }}</div>

          <!-- 参考来源 -->
          <div v-if="adviceData.references && adviceData.references.length" class="advice-refs">
            <div class="refs-title">
              <el-icon><Link /></el-icon>
              <span>参考来源（{{ adviceData.references.length }}）</span>
            </div>
            <div class="refs-list">
              <div v-for="(ref, idx) in adviceData.references" :key="idx" class="ref-item">
                <span class="ref-index">{{ idx + 1 }}</span>
                <span class="ref-file">{{ ref.source_file_name || '-' }}</span>
                <el-tag size="small" type="info">{{ docTypeLabel(ref.document_type) }}</el-tag>
                <span class="ref-score">相关度 {{ ref.score?.toFixed(2) || '-' }}</span>
              </div>
            </div>
          </div>

          <div class="advice-actions">
            <el-button @click="regenerateAdvice" :loading="adviceLoading" :icon="Refresh">重新生成</el-button>
            <el-button @click="copyAdvice" :icon="CopyDocument">复制建议</el-button>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="检索详情" width="600px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="来源文件">{{ detailItem.source_file_name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="文档类型">{{ docTypeLabel(detailItem.document_type) }}</el-descriptions-item>
        <el-descriptions-item label="标题">{{ detailItem.title || '-' }}</el-descriptions-item>
        <el-descriptions-item label="相关度">{{ detailItem.score?.toFixed(2) || '-' }}</el-descriptions-item>
      </el-descriptions>
      <div style="margin-top:16px;white-space:pre-wrap;line-height:1.8">{{ detailItem.content || '暂无详细内容' }}</div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Camera, View, MagicStick, Document, Link, Refresh, CopyDocument } from '@element-plus/icons-vue'
import request from '@/api/request'

const activeTab = ref('text')
const textQuery = ref('')
const results = ref([])
const loading = ref(false)
const searched = ref(false)
const detailVisible = ref(false)
const detailItem = ref({})

// 图片检索相关
const imageQuery = ref('')
const deviceModel = ref('')
const selectedImage = ref(null)
const imageFileList = ref([])
const imageLoading = ref(false)
const visionResult = ref('')

// 检修建议相关
const adviceData = ref(null)
const adviceLoading = ref(false)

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

const adviceStatusMap = {
  success: { label: '生成成功', type: 'success' },
  no_context: { label: '无知识库匹配', type: 'warning' },
  failed: { label: '生成失败', type: 'danger' },
}
function adviceStatusLabel(s) { return adviceStatusMap[s]?.label || s || '-' }
function adviceStatusTag(s) { return adviceStatusMap[s]?.type || 'info' }

// 是否可生成检修建议
const canGenerateAdvice = computed(() => {
  // 文字检索模式：需要 textQuery 非空
  if (activeTab.value === 'text') return !!textQuery.value.trim()
  // 图片检索模式：需要 imageQuery 或 selectedImage
  if (activeTab.value === 'image') return !!selectedImage.value || !!imageQuery.value.trim()
  return false
})

// 文字检索
async function searchText() {
  if (!textQuery.value.trim()) return
  loading.value = true
  searched.value = true
  visionResult.value = ''
  adviceData.value = null
  try {
    const res = await request.post('/api/search', { query: textQuery.value, top_k: 10 })
    results.value = res?.results || res || []
  } catch {
    results.value = []
  } finally { loading.value = false }
}

// 图片检索 - 跨模态
function handleImageChange(uploadFile) {
  const file = uploadFile.raw || uploadFile
  if (!file) return
  selectedImage.value = file
  imageFileList.value = [{ name: file.name, url: URL.createObjectURL(file) }]
}

function handleImageRemove() {
  selectedImage.value = null
  imageFileList.value = []
  visionResult.value = ''
}

async function searchByImage() {
  if (!selectedImage.value) {
    ElMessage.warning('请先上传一张图片')
    return
  }
  imageLoading.value = true
  searched.value = true
  visionResult.value = ''
  adviceData.value = null

  const formData = new FormData()
  formData.append('image', selectedImage.value)
  if (imageQuery.value.trim()) {
    formData.append('text', imageQuery.value.trim())
  }
  if (deviceModel.value.trim()) {
    formData.append('device_model', deviceModel.value.trim())
  }
  formData.append('top_k', '10')

  try {
    const res = await request.post('/api/search/multimodal', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    results.value = res?.results || []
    visionResult.value = res?.vision_result || ''
    if (results.value.length > 0) {
      ElMessage.success(`检索到 ${results.value.length} 条结果`)
    } else {
      ElMessage.info('未检索到匹配的知识库内容')
    }
  } catch (err) {
    ElMessage.error(err?.response?.data?.detail || '跨模态检索失败')
    results.value = []
  } finally {
    imageLoading.value = false
  }
}

// 生成检修建议 - 根据当前检索模式调用对应 API
async function generateAdvice() {
  if (!canGenerateAdvice.value) {
    ElMessage.warning('请先完成检索')
    return
  }
  adviceLoading.value = true
  try {
    if (activeTab.value === 'text') {
      // 纯文本路径
      const res = await request.post('/api/qa/repair-advice', {
        fault_description: textQuery.value.trim(),
        device_model: deviceModel.value.trim() || null,
        top_k: 5,
      })
      adviceData.value = res
      ElMessage.success('检修建议已生成')
    } else {
      // 多模态路径：图片 + 文本
      const formData = new FormData()
      formData.append('text', imageQuery.value.trim() || textQuery.value.trim())
      if (deviceModel.value.trim()) {
        formData.append('device_model', deviceModel.value.trim())
      }
      if (selectedImage.value) {
        formData.append('image', selectedImage.value)
      }
      formData.append('top_k', '5')
      const res = await request.post('/api/qa/repair-advice/multimodal', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      adviceData.value = res
      // 若后端返回了视觉识别结果，同步展示
      if (res?.vision_result && !visionResult.value) {
        visionResult.value = res.vision_result
      }
      ElMessage.success('检修建议已生成')
    }
  } catch (err) {
    ElMessage.error(err?.response?.data?.detail || '检修建议生成失败')
  } finally {
    adviceLoading.value = false
  }
}

function regenerateAdvice() {
  adviceData.value = null
  generateAdvice()
}

async function copyAdvice() {
  if (!adviceData.value?.answer) return
  try {
    await navigator.clipboard.writeText(adviceData.value.answer)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.warning('复制失败，请手动选择文本复制')
  }
}

function showDetail(row) {
  detailItem.value = row
  detailVisible.value = true
}
</script>

<style scoped>
.page-container { padding: 0; }

.multimodal-form { padding: 8px 0; }

.upload-area {
  display: flex;
  justify-content: center;
  padding: 12px 0;
}

.upload-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.el-icon--camera {
  font-size: 28px;
  color: #909399;
}

.vision-result {
  margin-top: 16px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: #f5f7fa;
  padding: 14px;
}

.vision-header {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  font-size: 14px;
  color: #409eff;
  margin-bottom: 8px;
}

.vision-text {
  white-space: pre-wrap;
  line-height: 1.8;
  font-size: 13px;
  color: #606266;
}

/* 检修建议区 */
.advice-section {
  margin-top: 24px;
}

.divider-title {
  font-weight: 600;
  color: #303133;
  font-size: 15px;
}

.advice-action-bar {
  display: flex;
  align-items: center;
  gap: 16px;
  margin: 16px 0;
}

.advice-card {
  border: 1px solid #d9ecd6;
  border-left: 4px solid #67c23a;
  border-radius: 8px;
  background: #f0f9eb;
  padding: 20px;
}

.advice-card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 14px;
}

.advice-title {
  font-weight: 600;
  font-size: 16px;
  color: #303133;
  flex: 1;
}

.advice-body {
  white-space: pre-wrap;
  line-height: 1.9;
  font-size: 14px;
  color: #303133;
  background: #fff;
  border-radius: 6px;
  padding: 16px;
  border: 1px solid #e4e7ed;
}

.advice-refs {
  margin-top: 14px;
  background: #fff;
  border-radius: 6px;
  padding: 12px 16px;
  border: 1px solid #e4e7ed;
}

.refs-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  font-size: 13px;
  color: #606266;
  margin-bottom: 8px;
}

.refs-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.ref-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #606266;
}

.ref-index {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #67c23a;
  color: #fff;
  font-size: 11px;
  font-weight: 600;
}

.ref-file {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ref-score {
  color: #909399;
  font-size: 12px;
}

.advice-actions {
  margin-top: 14px;
  display: flex;
  gap: 8px;
}
</style>
