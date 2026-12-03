<template>
  <div class="page-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>知识图谱辅助查询</span>
          <el-button type="primary" size="small" @click="fetchData" :loading="loading">刷新图谱</el-button>
        </div>
      </template>
      <div ref="chartRef" style="width:100%;height:600px"></div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import request from '@/api/request'

const chartRef = ref(null)
let chart = null
const loading = ref(false)

// 扶梯关键词
const ESCALATOR_KEYWORDS = ['扶梯', '自动扶梯', '梳齿板', '梯级', '扶手带', '驱动链', '制动距离']

function isEscalator(name) {
  if (!name) return false
  return ESCALATOR_KEYWORDS.some(kw => name.includes(kw))
}

function buildGraph(files, faults) {
  const nodes = []
  const links = []
  const idMap = {}

  function addNode(id, name, category, symbolSize) {
    if (idMap[id]) return
    idMap[id] = true
    nodes.push({ id, name, category, symbolSize: symbolSize || 30 })
  }

  function addLink(source, target) {
    links.push({ source, target })
  }

  // 两个根节点
  addNode('elevator_root', '电梯知识库', 3, 40)
  addNode('escalator_root', '扶梯知识库', 4, 40)

  // 知识文件节点
  ;(files || []).forEach(f => {
    const fname = f.original_filename || f.filename || f.title || `文件#${f.id}`
    const cat = { pdf: 0, doc: 0, docx: 0, txt: 1, md: 1 }[f.file_type] ?? 2
    addNode(`file_${f.id}`, fname, cat, 20 + Math.min((f.chunk_count || 1) * 5, 30))

    if (isEscalator(fname)) {
      addLink('escalator_root', `file_${f.id}`)
    } else {
      addLink('elevator_root', `file_${f.id}`)
    }

    // 文档类型节点也分电梯/扶梯
    if (f.document_type) {
      const isEsc = isEscalator(fname)
      const doctypeId = (isEsc ? 'edoctype_' : 'doctype_') + f.document_type
      const doctypeLabel = isEsc ? '扶梯' + f.document_type : f.document_type
      addNode(doctypeId, doctypeLabel, 5, 22)
      addLink(`file_${f.id}`, doctypeId)
    }
  })

  // 故障案例节点
  ;(faults || []).forEach(f => {
    const fname = f.title || f.device_name || `案例#${f.id}`
    const cat = { pending: 6, approved: 7, rejected: 8 }[f.status] ?? 6
    addNode(`fault_${f.id}`, fname, cat, 22)

    const devIsEscalator = isEscalator(fname) || isEscalator(f.device_name)

    if (devIsEscalator) {
      addLink('escalator_root', `fault_${f.id}`)
    } else {
      addLink('elevator_root', `fault_${f.id}`)
    }

    if (f.device_name) {
      const devId = (devIsEscalator ? 'edev_' : 'dev_') + f.device_name
      addNode(devId, f.device_name, devIsEscalator ? 4 : 3, 28)
      addLink(`fault_${f.id}`, devId)
    }
  })

  return { nodes, links }
}

async function initEcharts() {
  const mod = await import('echarts')
  return mod
}

async function renderGraph(data) {
  if (!chartRef.value) return
  if (!chart) {
    const echarts = await initEcharts()
    chart = echarts.init(chartRef.value)
  }

  const categories = [
    { name: 'PDF/DOC', itemStyle: { color: '#e74c3c' } },
    { name: 'TXT/MD', itemStyle: { color: '#3498db' } },
    { name: '其他文件', itemStyle: { color: '#95a5a6' } },
    { name: '电梯', itemStyle: { color: '#409eff' } },
    { name: '扶梯', itemStyle: { color: '#e6a23c' } },
    { name: '文档类型', itemStyle: { color: '#2ecc71' } },
    { name: '待审核', itemStyle: { color: '#e67e22' } },
    { name: '已通过', itemStyle: { color: '#27ae60' } },
    { name: '已驳回', itemStyle: { color: '#c0392b' } }
  ]

  chart.setOption({
    tooltip: {
      formatter: p => {
        if (p.dataType === 'node') return `${p.name}<br/>类型: ${categories[p.data.category]?.name || ''}`
        return `${p.data.source} → ${p.data.target}`
      }
    },
    legend: [{ data: categories.map(c => c.name), bottom: 0 }],
    series: [{
      type: 'graph', layout: 'force', roam: true, draggable: true,
      categories, data: data.nodes, links: data.links,
      force: { repulsion: 300, edgeLength: [80, 200] },
      label: { show: true, fontSize: 11, formatter: p => p.name.length > 12 ? p.name.slice(0, 11) + '\u2026' : p.name },
      lineStyle: { opacity: 0.3, curveness: 0.1 }
    }]
  })
}

async function fetchData() {
  loading.value = true
  try {
    const [filesRes, faultsRes] = await Promise.all([
      request.get('/api/knowledge/files'),
      request.get('/api/faults')
    ])
    const files = (filesRes?.items || filesRes?.data?.items || filesRes || [])
    const faults = (faultsRes?.items || faultsRes?.data?.items || faultsRes || [])
    const graph = buildGraph(files, faults)
    await renderGraph(graph)
  } catch (err) {
    ElMessage.error(err?.response?.data?.message || '获取知识图谱数据失败')
  } finally { loading.value = false }
}

onMounted(fetchData)

onBeforeUnmount(() => { chart?.dispose() })
</script>

<style scoped>
.page-container { padding: 0; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
</style>
