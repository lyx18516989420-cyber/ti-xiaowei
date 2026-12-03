<template>
  <div class="page-skeleton">
    <div class="skeleton-header">
      <div class="skeleton-line w40"></div>
      <div class="skeleton-line w20"></div>
    </div>
    <div class="skeleton-grid">
      <div v-for="i in count" :key="i" class="skeleton-card">
        <div class="skeleton-line w60 h32"></div>
        <div class="skeleton-line w30"></div>
      </div>
    </div>
  </div>
</template>

<script setup>
defineProps({
  count: { type: Number, default: 4 }
})
</script>

<style scoped>
.page-skeleton {
  padding: var(--gap-xl) 0;
}

.skeleton-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: var(--gap-xl);
}

.skeleton-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: var(--gap-lg);
}

.skeleton-card {
  border-radius: var(--card-radius);
  padding: var(--gap-xl);
  background: var(--bg-card);
  border: 1px solid var(--border-card);
}

.skeleton-line {
  height: 16px;
  border-radius: var(--radius-sm);
  background: linear-gradient(90deg, var(--border-card) 25%, #f0f3f8 50%, var(--border-card) 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s ease-in-out infinite;
  margin-bottom: var(--gap-md);
}

.skeleton-line.h32 { height: 32px; }
.skeleton-line.w20 { width: 20%; }
.skeleton-line.w30 { width: 30%; }
.skeleton-line.w40 { width: 40%; }
.skeleton-line.w60 { width: 60%; }

@keyframes shimmer {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}
</style>
