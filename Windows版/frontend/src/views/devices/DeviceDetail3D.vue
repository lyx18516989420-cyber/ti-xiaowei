<template>
  <div class="page device-detail-3d-page">
    <!-- 返回按钮 -->
    <div class="page-header">
      <div>
        <h1>设备三维可视化</h1>
        <p>{{ deviceData?.device_name || '设备详情' }} — 三维模型与部件状态</p>
      </div>
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>
        返回列表
      </el-button>
    </div>

    <div v-loading="loading" class="detail-content">
      <!-- 左侧：设备信息 + 部件列表 -->
      <div class="left-panel">
        <!-- 设备基本信息 -->
        <el-card shadow="never" class="info-card">
          <template #header>
            <div class="card-header">
              <span>设备信息</span>
              <el-tag :type="getStatusType(deviceData?.status)" effect="light" size="small">
                {{ getStatusLabel(deviceData?.status) }}
              </el-tag>
            </div>
          </template>
          <el-descriptions :column="2" border size="small">
            <el-descriptions-item label="设备编号">{{ deviceData?.device_code || '-' }}</el-descriptions-item>
            <el-descriptions-item label="设备名称">{{ deviceData?.device_name || '-' }}</el-descriptions-item>
            <el-descriptions-item label="设备类型">{{ getDeviceTypeLabel(deviceData?.device_type) }}</el-descriptions-item>
            <el-descriptions-item label="设备型号">{{ deviceData?.device_model || '-' }}</el-descriptions-item>
            <el-descriptions-item label="生产厂家">{{ deviceData?.manufacturer || '-' }}</el-descriptions-item>
            <el-descriptions-item label="安装位置">{{ deviceData?.installation_location || '-' }}</el-descriptions-item>
            <el-descriptions-item label="维保单位">{{ deviceData?.maintenance_company || '-' }}</el-descriptions-item>
            <el-descriptions-item label="负责人">{{ deviceData?.responsible_person || '-' }}</el-descriptions-item>
            <el-descriptions-item label="联系电话">{{ deviceData?.contact_phone || '-' }}</el-descriptions-item>
            <el-descriptions-item label="创建时间">{{ formatDate(deviceData?.created_at) }}</el-descriptions-item>
            <el-descriptions-item label="备注" :span="2">{{ deviceData?.remark || '-' }}</el-descriptions-item>
          </el-descriptions>
        </el-card>

        <!-- 部件状态列表 -->
        <el-card shadow="never" class="components-card">
          <template #header>
            <div class="card-header">
              <span>部件状态</span>
              <div class="status-legend">
                <span class="legend-item"><i class="dot dot-normal"></i>正常</span>
                <span class="legend-item"><i class="dot dot-fault"></i>故障</span>
                <span class="legend-item"><i class="dot dot-maintenance"></i>维保中</span>
                <span class="legend-item"><i class="dot dot-warning"></i>需关注</span>
                <span class="legend-item"><i class="dot dot-disabled"></i>停用</span>
              </div>
            </div>
          </template>
          <div class="components-list">
            <div
              v-for="comp in componentData"
              :key="comp.key"
              class="component-item"
              :class="{
                active: activeComponent === comp.key,
                [`status-${comp.status}`]: true
              }"
              @click="selectComponent(comp.key)"
              @mouseenter="activeComponent = comp.key"
              @mouseleave="activeComponent = null"
            >
              <div class="component-info">
                <div class="component-name">
                  <i class="status-dot" :class="`dot-${comp.status}`"></i>
                  {{ comp.name }}
                </div>
                <div class="component-desc">{{ comp.description }}</div>
                <div v-if="comp.faults?.length" class="component-faults">
                  <el-tag
                    v-for="f in comp.faults"
                    :key="f.report_no"
                    type="danger"
                    size="small"
                    effect="plain"
                  >
                    {{ f.fault_code || f.report_no }}
                  </el-tag>
                </div>
              </div>
              <div class="component-status-tag">
                <el-tag :type="getCompStatusType(comp.status)" effect="light" size="small">
                  {{ getCompStatusLabel(comp.status) }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 右侧：3D模型 -->
      <div class="right-panel">
        <el-card shadow="never" class="model-card">
          <template #header>
            <div class="card-header">
              <span>三维模型</span>
              <div class="model-controls">
                <el-tooltip content="鼠标拖拽旋转 / 滚轮缩放 / 点击部件查看详情" placement="left">
                  <el-button text size="small">
                    <el-icon><InfoFilled /></el-icon>
                    操作说明
                  </el-button>
                </el-tooltip>
              </div>
            </div>
          </template>
          <div class="model-wrapper">
            <!-- hover提示 -->
            <div v-if="hoverInfo" class="hover-tooltip">
              <span class="hover-name">{{ hoverInfo.name }}</span>
              <el-tag :type="getCompStatusType(hoverInfo.status)" size="small" effect="dark">
                {{ getCompStatusLabel(hoverInfo.status) }}
              </el-tag>
            </div>

            <!-- 3D容器 -->
            <ElevatorModel3D
              v-if="deviceData?.device_type && !isEscalatorType(deviceData.device_type)"
              :components="componentData"
              :device-status="deviceData?.status"
              @component-click="onComponentClick"
              @component-hover="onComponentHover"
            />
            <EscalatorModel3D
              v-else-if="deviceData?.device_type && isEscalatorType(deviceData.device_type)"
              :components="componentData"
              :device-status="deviceData?.status"
              @component-click="onComponentClick"
              @component-hover="onComponentHover"
            />
            <div v-else class="no-model">
              <el-empty description="暂无该设备类型的三维模型" />
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, InfoFilled } from '@element-plus/icons-vue'
import { getDeviceDetail, getDeviceComponents } from '../../api/devices'
import ElevatorModel3D from '@/components/ElevatorModel3D.vue'
import EscalatorModel3D from '@/components/EscalatorModel3D.vue'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const deviceData = ref(null)
const componentData = ref([])
const activeComponent = ref(null)
const hoverInfo = ref(null)

const deviceTypeOptions = [
  { label: '曳引电梯', value: 'traction_elevator' },
  { label: '液压电梯', value: 'hydraulic_elevator' },
  { label: '自动扶梯', value: 'escalator' },
  { label: '自动人行道', value: 'moving_walkway' }
]

const statusOptions = [
  { label: '正常', value: 'normal', type: 'success' },
  { label: '维保中', value: 'maintenance', type: 'primary' },
  { label: '故障', value: 'fault', type: 'danger' },
  { label: '停用', value: 'disabled', type: 'info' }
]

function isEscalatorType(type) {
  return type === 'escalator' || type === 'moving_walkway'
}

function getDeviceTypeLabel(value) {
  return deviceTypeOptions.find(item => item.value === value)?.label || value || '-'
}

function getStatusLabel(value) {
  return statusOptions.find(item => item.value === value)?.label || value || '-'
}

function getStatusType(value) {
  return statusOptions.find(item => item.value === value)?.type || 'info'
}

function getCompStatusType(value) {
  const map = {
    normal: 'success',
    fault: 'danger',
    maintenance: 'warning',
    warning: 'warning',
    disabled: 'info'
  }
  return map[value] || 'info'
}

function getCompStatusLabel(value) {
  const map = {
    normal: '正常',
    fault: '故障',
    maintenance: '维保中',
    warning: '需关注',
    disabled: '停用'
  }
  return map[value] || value
}

function formatDate(value) {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString()
}

function goBack() {
  router.push('/admin/devices')
}

function selectComponent(key) {
  activeComponent.value = key
}

function onComponentClick(key) {
  activeComponent.value = key
  const comp = componentData.value.find(c => c.key === key)
  if (comp) {
    ElMessage.info(`部件：${comp.name} — ${comp.description}`)
  }
}

function onComponentHover(info) {
  hoverInfo.value = info
}

async function loadData() {
  const deviceId = route.params.id
  if (!deviceId) return
  loading.value = true
  try {
    const [device, components] = await Promise.all([
      getDeviceDetail(deviceId),
      getDeviceComponents(deviceId)
    ])
    deviceData.value = device
    componentData.value = components?.components || []
  } catch (error) {
    ElMessage.error('加载设备数据失败')
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.device-detail-3d-page {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.detail-content {
  display: grid;
  grid-template-columns: 420px 1fr;
  gap: 18px;
  align-items: start;
}

.left-panel {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.info-card,
.components-card,
.model-card {
  border: 1px solid rgba(30, 92, 180, 0.08);
  border-radius: 10px;
  box-shadow: 0 10px 30px rgba(16, 41, 84, 0.06);
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 700;
}

/* 状态图例 */
.status-legend {
  display: flex;
  gap: 10px;
  font-size: 12px;
  font-weight: 400;
  color: var(--text-secondary);
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.dot-normal       { background: #10B981; }
.dot-fault        { background: #EF4444; }
.dot-maintenance  { background: #F59E0B; }
.dot-warning      { background: #F97316; }
.dot-disabled     { background: #94A3B8; }

/* 部件列表 */
.components-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 480px;
  overflow-y: auto;
}

.component-item {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid transparent;
  cursor: pointer;
  transition: all 0.2s ease;
}

.component-item:hover {
  background: rgba(37, 99, 235, 0.04);
  border-color: rgba(37, 99, 235, 0.12);
}

.component-item.active {
  background: rgba(37, 99, 235, 0.08);
  border-color: rgba(37, 99, 235, 0.2);
}

.component-item.status-fault {
  border-left: 3px solid #EF4444;
}

.component-item.status-maintenance {
  border-left: 3px solid #F59E0B;
}

.component-item.status-warning {
  border-left: 3px solid #F97316;
}

.component-item.status-normal {
  border-left: 3px solid transparent;
}

.component-info {
  flex: 1;
  min-width: 0;
}

.component-name {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary);
}

.status-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.component-desc {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-secondary);
}

.component-faults {
  margin-top: 6px;
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.component-status-tag {
  flex-shrink: 0;
  margin-left: 8px;
}

/* 3D模型区域 */
.model-wrapper {
  position: relative;
  width: 100%;
  height: 600px;
  border-radius: 10px;
  overflow: hidden;
  background: #0F172A;
}

.hover-tooltip {
  position: absolute;
  top: 16px;
  left: 16px;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 8px;
  background: rgba(15, 23, 42, 0.85);
  backdrop-filter: blur(8px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: #F8FAFC;
  font-size: 13px;
  pointer-events: none;
}

.hover-name {
  font-weight: 600;
}

.no-model {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}

/* 响应式 */
@media (max-width: 1200px) {
  .detail-content {
    grid-template-columns: 1fr;
  }
  .model-wrapper {
    height: 500px;
  }
}
</style>
