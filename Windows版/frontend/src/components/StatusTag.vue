<template>
  <el-tag :type="typeMap[status]" :effect="effect" :size="size">
    {{ textMap[status] || status }}
  </el-tag>
</template>

<script setup>
defineProps({
  status: { type: String, required: true },
  effect: { type: String, default: 'light' },
  size:   { type: String, default: 'default' }
})

const typeMap = {
  pending:   'warning',
  parsing:   'info',
  parsed:    'success',
  done:      'success',
  approved:  'success',
  rejected:  'danger',
  error:     'danger',
  completed: 'success',
  in_progress: 'primary',
  assigned:  'warning',
  overdue:   'danger',
  cancelled: 'info',
  normal:    'success',
  fault:     'danger',
  maintenance: 'warning'
}

const textMap = {
  pending:     '等待处理',
  parsing:     '解析中',
  parsed:      '已解析',
  done:        '已完成',
  approved:    '已通过',
  rejected:    '已驳回',
  error:       '异常',
  completed:   '已完成',
  in_progress: '进行中',
  assigned:    '已分配',
  overdue:     '已逾期',
  cancelled:   '已取消',
  normal:      '正常',
  fault:       '故障',
  maintenance: '维保中'
}
</script>
