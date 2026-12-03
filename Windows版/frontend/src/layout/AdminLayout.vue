<template>
  <el-container class="admin-layout">
    <el-aside
      :width="sidebarExpanded ? '220px' : '60px'"
      class="layout-sidebar"
      :class="{ collapsed: !sidebarExpanded }"
      @mouseenter="sidebarExpanded = true"
      @mouseleave="sidebarExpanded = false"
    >
      <div class="brand" @click="$router.push('/admin/dashboard')">
        <div class="brand-mark">IM</div>
        <div class="brand-copy">
          <div class="brand-title">维保辅助系统</div>
          <div class="brand-subtitle">Maintenance AI · 管理端</div>
        </div>
      </div>

      <el-menu
        :default-active="route.path"
        router
        class="side-menu"
        background-color="transparent"
        text-color="rgba(226, 232, 240, 0.78)"
        active-text-color="#ffffff"
      >
        <el-menu-item v-for="item in menuItems" :key="item.path" :index="item.path">
          <el-icon>
            <component :is="item.icon" />
          </el-icon>
          <span class="menu-text">{{ item.title }}</span>
        </el-menu-item>
      </el-menu>

      <div class="sidebar-user">
        <div class="sidebar-user-details">
          <el-tag effect="light" size="small">管理员</el-tag>
          <span class="sidebar-user-name">{{ userName }}</span>
        </div>
        <el-button
          class="sidebar-logout"
          plain
          size="small"
          :circle="!sidebarExpanded"
          @click="handleLogout"
        >
          <el-icon class="sidebar-logout-icon">
            <component is="SwitchButton" />
          </el-icon>
          <span class="logout-text">退出登录</span>
        </el-button>
      </div>
    </el-aside>

    <el-container>
      <el-header class="layout-header">
        <div class="header-left">
          <span class="header-badge">管理员端</span>
          <span class="header-title">{{ currentPageTitle }}</span>
        </div>
      </el-header>

      <el-main class="layout-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed, ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const sidebarExpanded = ref(false)

// 标记管理员端变量角色
onMounted(() => {
  document.documentElement.setAttribute('data-role', 'admin')
})

const menuItems = [
  { path: '/admin/dashboard', title: '系统概览', icon: 'DataBoard' },
  { path: '/admin/users', title: '用户管理', icon: 'User' },
  { path: '/admin/roles', title: '角色与权限配置', icon: 'Lock' },
  { path: '/admin/devices', title: '设备管理', icon: 'Cpu' },
  { path: '/admin/knowledge', title: '检修知识库管理', icon: 'Collection' },
  { path: '/admin/cases', title: '故障案例审核入库', icon: 'Notebook' },
  { path: '/admin/knowledge-graph', title: '知识图谱可视化', icon: 'Share' },
  { path: '/admin/stats', title: '系统数据统计', icon: 'TrendCharts' },
  { path: '/admin/faults', title: '多模态故障检索', icon: 'Search' },
  { path: '/admin/qa-console', title: '检修建议复核', icon: 'ChatLineRound' },
  { path: '/admin/inspection-templates', title: '点检工单模板管理', icon: 'Checked' },
  { path: '/admin/all-inspections', title: '所有工单监控', icon: 'List' },
  { path: '/admin/maintenance-audit', title: '维保记录审核', icon: 'DocumentChecked' },
  { path: '/admin/audit-log', title: '操作日志审计', icon: 'Clock' },
  { path: '/admin/data-backup', title: '数据备份与恢复', icon: 'FolderOpened' }
]

const userName = computed(() => userStore.userInfo?.real_name || userStore.userInfo?.username || '管理员')
const currentPageTitle = computed(() => route.meta?.title || '')

function handleLogout() {
  userStore.logout()
  router.replace('/')
}
</script>

<style scoped>
.admin-layout {
  height: 100vh;
  background:
    radial-gradient(circle at 8% 8%, var(--bg-page-glow-1), transparent 30%),
    radial-gradient(circle at 92% 88%, var(--bg-page-glow-2), transparent 34%),
    var(--bg-page);
}

.admin-layout :deep(.el-container) {
  min-width: 0;
}

/* ── 侧边栏 ── */
.layout-sidebar {
  background: var(--sidebar-bg);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  overflow-y: auto;
  overflow-x: hidden;
  box-shadow: var(--sidebar-shadow);
  display: flex;
  flex-direction: column;
  transition: width var(--transition-sidebar);
}

/* ── 品牌 ── */
.brand {
  display: flex;
  align-items: center;
  gap: var(--gap-md);
  min-height: var(--brand-height);
  padding: 22px 18px;
  cursor: pointer;
  border-bottom: 1px solid var(--divider-sidebar);
  flex-shrink: 0;
  overflow: hidden;
}

.brand-mark {
  width: 38px;
  height: 38px;
  background: var(--brand-mark-bg);
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: var(--weight-bold);
  font-size: var(--font-sm);
  flex-shrink: 0;
  box-shadow: var(--brand-mark-shadow);
}

.brand-title {
  color: #F8FAFC;
  font-weight: var(--weight-extrabold);
  font-size: var(--font-xl);
  letter-spacing: 0.02em;
  white-space: nowrap;
}

.brand-subtitle {
  color: var(--text-sidebar-dim);
  font-size: var(--font-sm);
  margin-top: 3px;
  white-space: nowrap;
}

.brand-copy {
  opacity: 1;
  transform: translateX(0);
  transition: opacity var(--transition-base), transform var(--transition-slow), width var(--transition-slow);
}

/* ── 菜单 ── */
.side-menu {
  border-right: none;
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  min-height: 0;
  padding: 14px 10px;
  background: transparent !important;
}

.side-menu :deep(.el-menu-item) {
  height: var(--menu-item-height);
  margin: var(--gap-xs) 0;
  border-radius: var(--radius-lg);
  padding: 0 16px !important;
  color: var(--text-sidebar);
  font-size: var(--font-base);
  font-weight: var(--weight-medium);
  letter-spacing: 0;
  flex-shrink: 0;
  overflow: hidden;
  transition: padding var(--transition-slow), background var(--transition-fast), box-shadow var(--transition-fast);
}

.side-menu :deep(.el-menu-item .el-icon) {
  width: 20px;
  margin-right: 10px;
  font-size: 16px;
  flex-shrink: 0;
  transition: margin var(--transition-slow);
}

.menu-text {
  white-space: nowrap;
  opacity: 1;
  transform: translateX(0);
  transition: opacity var(--transition-base), transform var(--transition-slow), width var(--transition-slow);
}

/* ── 折叠态 ── */
.layout-sidebar.collapsed .brand {
  gap: 0;
  justify-content: center;
  padding-left: 0;
  padding-right: 0;
}

.layout-sidebar.collapsed .brand-copy {
  opacity: 0;
  width: 0;
  transform: translateX(-8px);
  pointer-events: none;
}

.layout-sidebar.collapsed .side-menu {
  padding-left: 8px;
  padding-right: 8px;
  align-items: center;
}

.layout-sidebar.collapsed .side-menu :deep(.el-menu-item) {
  width: 40px;
  min-width: 40px;
  height: 40px;
  margin: 4px auto;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 !important;
  line-height: 40px;
}

.layout-sidebar.collapsed .side-menu :deep(.el-menu-item .el-icon) {
  width: 20px;
  height: 20px;
  margin: 0 !important;
  display: flex;
  align-items: center;
  justify-content: center;
}

.layout-sidebar.collapsed .menu-text {
  display: none;
  opacity: 0;
  width: 0;
  transform: translateX(-8px);
  pointer-events: none;
}

/* ── 菜单交互 ── */
.side-menu :deep(.el-menu-item:hover) {
  background: var(--bg-hover) !important;
  color: #FFFFFF !important;
}

.side-menu :deep(.el-menu-item.is-active) {
  background: var(--sidebar-active) !important;
  color: #FFFFFF !important;
  box-shadow: 0 10px 22px rgba(37, 99, 235, 0.18);
}

/* ── 侧边栏底部用户区 ── */
.sidebar-user {
  margin-top: auto;
  padding: 14px 12px 16px;
  border-top: 1px solid var(--divider-sidebar);
  display: flex;
  flex-direction: column;
  gap: var(--gap-md);
  overflow: hidden;
  flex-shrink: 0;
}

.sidebar-user-details {
  display: flex;
  align-items: center;
  gap: var(--gap-sm);
  min-width: 0;
  opacity: 1;
  transform: translateX(0);
  transition: opacity var(--transition-base), transform var(--transition-slow), height var(--transition-slow);
}

.sidebar-user-name {
  min-width: 0;
  color: var(--text-sidebar-bright);
  font-size: var(--font-sm);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-logout {
  width: 100%;
  justify-content: center;
  border-color: var(--logout-border);
  background: var(--logout-bg);
  color: var(--logout-color);
}

.sidebar-logout-icon {
  margin-right: 6px;
}

.layout-sidebar.collapsed .sidebar-user {
  align-items: center;
  padding: 12px 0 14px;
}

.layout-sidebar.collapsed .sidebar-user-details {
  height: 0;
  opacity: 0;
  transform: translateX(-8px);
  pointer-events: none;
}

.layout-sidebar.collapsed .sidebar-logout {
  width: 40px;
  height: 40px;
  padding: 0;
}

.layout-sidebar.collapsed .sidebar-logout-icon {
  margin-right: 0;
}

.layout-sidebar.collapsed .logout-text {
  display: none;
}

/* ── 头部 ── */
.layout-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--header-bg);
  backdrop-filter: blur(var(--header-blur));
  -webkit-backdrop-filter: blur(var(--header-blur));
  border-bottom: 1px solid var(--border-light);
  padding: 0 26px;
  height: var(--header-height);
}

.header-left {
  display: flex;
  align-items: center;
  gap: var(--gap-md);
}

.header-badge {
  background: var(--badge-gradient);
  color: #fff;
  padding: 4px 11px;
  border-radius: var(--radius-full);
  font-size: var(--font-sm);
}

.header-title {
  color: var(--text-primary);
  font-size: var(--font-md);
  font-weight: var(--weight-semibold);
}

/* ── 主体内容区 ── */
.layout-main {
  background:
    radial-gradient(circle at 100% 0%, var(--bg-page-glow-1), transparent 28%),
    radial-gradient(circle at 0% 100%, var(--bg-page-glow-2), transparent 30%),
    var(--bg-page);
  min-height: calc(100vh - var(--header-height));
  padding: var(--gap-xl);
  overflow-y: auto;
  overflow-x: hidden;
  box-sizing: border-box;
}
</style>
