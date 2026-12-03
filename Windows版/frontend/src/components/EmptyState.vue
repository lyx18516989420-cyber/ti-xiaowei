<template>
  <div class="empty-state">
    <div class="empty-icon">
      <el-icon :size="48"><component :is="iconComponent" /></el-icon>
    </div>
    <div class="empty-title">{{ title }}</div>
    <div class="empty-desc">{{ description }}</div>
    <el-button v-if="actionText" :type="actionType" @click="$emit('action')">
      {{ actionText }}
    </el-button>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  title:       { type: String, default: '暂无数据' },
  description: { type: String, default: '' },
  icon:        { type: String, default: 'Document' },
  actionText:  { type: String, default: '' },
  actionType:  { type: String, default: 'primary' }
})

defineEmits(['action'])

const iconComponent = computed(() => props.icon)
</script>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 24px;
  min-height: 200px;
}

.empty-icon {
  color: var(--text-muted);
  margin-bottom: var(--gap-lg);
}

.empty-title {
  font-size: var(--font-lg);
  font-weight: var(--weight-semibold);
  color: var(--text-secondary);
  margin-bottom: var(--gap-sm);
}

.empty-desc {
  font-size: var(--font-sm);
  color: var(--text-muted);
  text-align: center;
  max-width: 360px;
}
</style>
