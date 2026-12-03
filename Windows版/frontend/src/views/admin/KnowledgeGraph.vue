<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>知识图谱可视化</span>
          <div class="header-actions">
            <el-button size="small" :loading="loading" @click="fetchData">刷新数据</el-button>
            <el-tag v-if="!loading" type="success">{{ nodes.length }} 节点 · {{ links.length }} 关系</el-tag>
          </div>
        </div>
      </template>

      <div ref="chartRef" style="width:100%;height:600px;"></div>

      <el-alert
        title="知识图谱基于知识库文件和故障案例自动构建。电梯与扶梯分别独立展示，拖拽节点可查看关系，滚轮缩放。"
        type="info"
        :closable="false"
        show-icon
        style="margin-top:16px;"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import request from '@/api/request'

const chartRef = ref(null)
const loading = ref(false)
const nodes = ref([])
const links = ref([])
let chart = null

// 类别定义（新增扶梯类别）
const categories = [
  { name: '设备', itemStyle: { color: '#409eff' } },
  { name: '知识文件', itemStyle: { color: '#67c23a' } },
  { name: '故障类型', itemStyle: { color: '#e6a23c' } },
  { name: '部件', itemStyle: { color: '#f56c6c' } },
  { name: '标准规范', itemStyle: { color: '#909399' } }
]

// 扶梯关键词 — 用于判断内容属于电梯还是扶梯
const ESCALATOR_KEYWORDS = ['扶梯', '自动扶梯', '梳齿板', '梯级', '扶手带', '驱动链', '主驱动链', '制动距离']

// 电梯部件关键词
const ELEVATOR_COMPONENTS = ['光幕', '门机', '导靴', '钢丝绳', '制动器', '变频器', '限速器', '缓冲器', '编码器', '传感器', '平层', '导轨']
// 扶梯部件关键词
const ESCALATOR_COMPONENTS = ['梳齿板', '梯级', '扶手带', '驱动链', '主驱动链', '制动距离', '闸瓦', '转向站', '桁架', '扶手带导轨']

const STANDARD_KEYWORDS = ['GB', 'TSG', 'EN', 'ISO', 'DB11']

// 判断文件名/设备名是否属于扶梯
function isEscalator(name) {
  if (!name) return false
  return ESCALATOR_KEYWORDS.some(kw => name.includes(kw))
}

function detectCategory(name) {
  for (const kw of STANDARD_KEYWORDS) if (name.includes(kw)) return 4
  const allComponents = [...ELEVATOR_COMPONENTS, ...ESCALATOR_COMPONENTS]
  for (const kw of allComponents) if (name.includes(kw)) return 3
  return 1 // 默认知识文件
}

async function fetchData() {
  loading.value = true
  try {
    const [filesRes, faultsRes] = await Promise.all([
      request.get('/api/knowledge/files'),
      request.get('/api/faults')
    ])

    const files = (filesRes?.items || filesRes || [])
    const faults = (faultsRes?.items || faultsRes || [])

    const nodeMap = new Map()
    const edgeSet = new Set()
    const graphNodes = []
    const graphLinks = []

    function addNode(id, name, category, size) {
      if (!nodeMap.has(id)) {
        nodeMap.set(id, true)
        graphNodes.push({ id, name, symbolSize: size || 30, category })
      }
    }

    function addLink(source, target) {
      const key = source + '::' + target
      if (!edgeSet.has(key)) {
        edgeSet.add(key)
        graphLinks.push({ source, target })
      }
    }

    // 两个独立根节点
    addNode('elevator_root', '智能电梯系统', 0, 55)
    addNode('escalator_root', '自动扶梯系统', 0, 55)

    // ---- 电梯子系统 ----
    const elevatorSubsystems = ['门系统', '曳引机', '控制系统', '安全回路', '轿厢', '导轨系统']
    for (const sub of elevatorSubsystems) {
      addNode('sub_' + sub, sub, 1, 32)
      addLink('elevator_root', 'sub_' + sub)
    }

    // ---- 扶梯子系统 ----
    const escalatorSubsystems = ['梯级系统', '扶手带系统', '驱动链系统', '梳齿板系统', '制动系统', '桁架结构']
    for (const sub of escalatorSubsystems) {
      addNode('esub_' + sub, sub, 1, 32)
      addLink('escalator_root', 'esub_' + sub)
    }

    // ---- 知识文件节点 ----
    for (const f of files) {
      const fname = f.original_filename || f.filename || '未知文件'
      const cat = detectCategory(fname)
      addNode('file_' + f.id, fname, cat, cat === 4 ? 35 : 28)
      if (isEscalator(fname)) {
        addLink('escalator_root', 'file_' + f.id)
      } else {
        addLink('elevator_root', 'file_' + f.id)
      }
    }

    // ---- 故障报告节点 ----
    for (const fault of faults) {
      const fname = fault.device_name || fault.title || '未知故障'
      const faultLabel = (fault.fault_code ? fault.fault_code + ' ' : '') + fname
      addNode('fault_' + fault.id, faultLabel, 2, 28)

      const devIsEscalator = isEscalator(fname)

      if (devIsEscalator) {
        addLink('escalator_root', 'fault_' + fault.id)
      } else {
        addLink('elevator_root', 'fault_' + fault.id)
      }

      // 设备节点
      if (fault.device_name) {
        const devNodeId = 'dev_' + fault.device_name
        addNode(devNodeId, fault.device_name, 0, 35)
        addLink('fault_' + fault.id, devNodeId)
      }

      // 部件关联 — 根据电梯/扶梯使用不同部件词表
      const desc = fault.description || fault.fault_description || ''
      const componentList = devIsEscalator ? ESCALATOR_COMPONENTS : ELEVATOR_COMPONENTS
      for (const kw of componentList) {
        if (desc.includes(kw) || fname.includes(kw)) {
          const compId = (devIsEscalator ? 'ecomp_' : 'comp_') + kw
          addNode(compId, kw, 3, 24)
          addLink('fault_' + fault.id, compId)
          // 部件也连接到对应子系统
          const rootId = devIsEscalator ? 'escalator_root' : 'elevator_root'
          addLink(rootId, compId)
        }
      }
    }

    nodes.value = graphNodes
    links.value = graphLinks

    renderChart()
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '获取数据失败')
  } finally {
    loading.value = false
  }
}

function renderChart() {
  if (!chart) return
  chart.setOption({
    title: { text: '电梯与扶梯维保知识图谱', left: 'center', top: 8, textStyle: { fontSize: 16 } },
    tooltip: {
      formatter: (params) => {
        if (params.dataType === 'node') return params.name
        return `${params.data.source} → ${params.data.target}`
      }
    },
    legend: { data: categories.map(c => c.name), bottom: 10 },
    series: [{
      type: 'graph',
      layout: 'force',
      roam: true,
      draggable: true,
      categories,
      nodes: nodes.value,
      links: links.value,
      force: { repulsion: 400, edgeLength: [80, 220], gravity: 0.06 },
      label: { show: true, fontSize: 11, color: '#303133' },
      lineStyle: { color: '#c0c4cc', curveness: 0.25, width: 1 },
      emphasis: {
        focus: 'adjacency',
        lineStyle: { width: 2.5 }
      }
    }]
  })
}

onMounted(async () => {
  const echarts = (await import('echarts')).default || (await import('echarts'))
  chart = echarts.init(chartRef.value)
  window.addEventListener('resize', () => chart?.resize())
  await fetchData()
})

onBeforeUnmount(() => { chart?.dispose(); chart = null })
</script>

<style scoped>
.page-container { padding: 0; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.header-actions { display: flex; align-items: center; gap: 12px; }
</style>
