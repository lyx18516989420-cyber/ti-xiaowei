<template>
  <el-card shadow="hover" class="stat-card" v-loading="loading">
    <div class="stat-content">
      <div v-if="icon" class="stat-icon" :class="tone">
        <el-icon :size="20"><component :is="icon" /></el-icon>
      </div>
      <div class="stat-body">
        <div class="stat-value">{{ value }}</div>
        <div class="stat-label">{{ label }}</div>
      </div>
    </div>
  </el-card>
</template>

<script setup>
defineProps({
  label: { type: String, required: true },
  value: { type: [String, Number], default: '--' },
  icon:  { type: [String, Object], default: null },
  tone:  { type: String, default: 'blue' },
  loading: { type: Boolean, default: false }
})
</script>

<style scoped>
.stat-card {
  border-radius: var(--card-radius);
  border: 1px solid var(--border-card);
  box-shadow: var(--card-shadow);
  transition: box-shadow var(--transition-fast), transform var(--transition-fast);
}

.stat-card:hover {
  box-shadow: var(--card-shadow-hover);
  transform: translateY(-2px);
}

.stat-content {
  display: flex;
  align-items: center;
  gap: var(--gap-lg);
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-md);
  display: grid;
  place-items: center;
  flex-shrink: 0;
}

.stat-icon.blue   { color: var(--primary);      background: var(--primary-soft); }
.stat-icon.red    { color: var(--danger);        background: var(--danger-light); }
.stat-icon.orange { color: var(--warning);       background: var(--warning-light); }
.stat-icon.green  { color: var(--success);       background: var(--success-light); }
.stat-icon.cyan   { color: #168aa5;              background: #e7f8fb; }
.stat-icon.purple { color: var(--info);           background: var(--info-light); }

.stat-body {
  flex: 1;
  min-width: 0;
}

.stat-value {
  font-size: var(--font-3xl);
  font-weight: var(--weight-extrabold);
  color: var(--text-primary);
  line-height: 1.2;
}

.stat-label {
  margin-top: var(--gap-xs);
  color: var(--text-secondary);
  font-size: var(--font-sm);
}
</style>
