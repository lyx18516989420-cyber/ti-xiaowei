import { createRouter, createWebHistory } from 'vue-router'
import { getToken, getRole } from '@/utils/auth'

// ---- 入口（首屏必须，不懒加载） ----
import EntryPage from '@/views/entry/EntryPage.vue'

// ---- 布局（首屏必须，不懒加载） ----
import AdminLayout from '@/layout/AdminLayout.vue'
import WorkerLayout from '@/layout/WorkerLayout.vue'

// ---- 懒加载所有业务页面 ----
const AdminLogin          = () => import('@/views/admin/AdminLogin.vue')
const WorkerLogin         = () => import('@/views/worker/WorkerLogin.vue')
const Dashboard           = () => import('@/views/dashboard/Dashboard.vue')
const DeviceList          = () => import('@/views/devices/DeviceList.vue')
const DeviceForm          = () => import('@/views/devices/DeviceForm.vue')
const DeviceDetail3D      = () => import('@/views/devices/DeviceDetail3D.vue')
const KnowledgeList       = () => import('@/views/knowledge/KnowledgeList.vue')
const KnowledgeUpload     = () => import('@/views/knowledge/KnowledgeUpload.vue')
const KnowledgeDetail     = () => import('@/views/knowledge/KnowledgeDetail.vue')
const FaultReports        = () => import('@/views/faults/FaultReports.vue')
const QAConsole           = () => import('@/views/qa/QAConsole.vue')
const InspectionTemplateList   = () => import('@/views/inspections/InspectionTemplateList.vue')
const InspectionTemplateForm   = () => import('@/views/inspections/InspectionTemplateForm.vue')
const InspectionOrderList      = () => import('@/views/inspections/InspectionOrderList.vue')
const MaintenanceRecords      = () => import('@/views/maintenance/MaintenanceRecords.vue')
const MaintenanceAuditDetail  = () => import('@/views/maintenance/MaintenanceAuditDetail.vue')
const RepairCases             = () => import('@/views/cases/RepairCases.vue')
const UserManagement          = () => import('@/views/admin/UserManagement.vue')
const RoleConfig              = () => import('@/views/admin/RoleConfig.vue')
const KnowledgeGraph          = () => import('@/views/admin/KnowledgeGraph.vue')
const AuditLog                = () => import('@/views/admin/AuditLog.vue')
const DataBackup              = () => import('@/views/admin/DataBackup.vue')
const AdminStats              = () => import('@/views/admin/AdminStats.vue')

const WorkerDashboard        = () => import('@/views/worker/WorkerFlowDashboard.vue')
const WorkerProfile          = () => import('@/views/worker/WorkerProfile.vue')
const WorkerDeviceView       = () => import('@/views/worker/WorkerDeviceView.vue')
const WorkerKnowledgeSearch  = () => import('@/views/worker/WorkerKnowledgeSearch.vue')
const WorkerFaultReport      = () => import('@/views/worker/WorkerFaultReport.vue')
const WorkerInspection       = () => import('@/views/worker/WorkerInspection.vue')
const WorkerMaintenance      = () => import('@/views/worker/WorkerMaintenance.vue')
const WorkerCaseReport       = () => import('@/views/worker/WorkerCaseReport.vue')
const WorkerStats            = () => import('@/views/worker/WorkerStats.vue')
const WorkerKnowledgeGraph   = () => import('@/views/worker/WorkerKnowledgeGraph.vue')
const WorkerOffline          = () => import('@/views/worker/WorkerOffline.vue')
const WorkerMessages         = () => import('@/views/worker/WorkerMessages.vue')
const WorkerQuickPhrases     = () => import('@/views/worker/WorkerQuickPhrases.vue')

const routes = [
  {
    path: '/',
    name: 'Entry',
    component: EntryPage,
    meta: { public: true }
  },

  // ---- 管理员端 ----
  {
    path: '/admin/login',
    name: 'AdminLogin',
    component: AdminLogin,
    meta: { public: true, role: 'admin' }
  },
  {
    path: '/admin',
    component: AdminLayout,
    meta: { requiresAuth: true, role: 'admin' },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', name: 'AdminDashboard', component: Dashboard, meta: { title: '系统概览' } },
      { path: 'users', name: 'UserManagement', component: UserManagement, meta: { title: '用户管理' } },
      { path: 'roles', name: 'RoleConfig', component: RoleConfig, meta: { title: '角色与权限配置' } },
      { path: 'devices', name: 'AdminDevices', component: DeviceList, meta: { title: '设备管理' } },
      { path: 'devices/add', name: 'DeviceAdd', component: DeviceForm, meta: { title: '添加设备' } },
      { path: 'devices/:id/edit', name: 'DeviceEdit', component: DeviceForm, meta: { title: '编辑设备' } },
      { path: 'devices/:id/3d', name: 'DeviceDetail3D', component: DeviceDetail3D, meta: { title: '设备三维可视化' } },
      { path: 'knowledge', name: 'AdminKnowledge', component: KnowledgeList, meta: { title: '检修知识库管理' } },
      { path: 'knowledge/add', name: 'KnowledgeAdd', component: KnowledgeUpload, meta: { title: '上传知识文件' } },
      { path: 'knowledge/:id/edit', name: 'KnowledgeEdit', component: KnowledgeDetail, meta: { title: '知识文件详情' } },
      { path: 'cases', name: 'AdminCases', component: RepairCases, meta: { title: '故障案例审核入库' } },
      { path: 'knowledge-graph', name: 'KnowledgeGraph', component: KnowledgeGraph, meta: { title: '知识图谱可视化' } },
      { path: 'stats', name: 'AdminStats', component: AdminStats, meta: { title: '系统数据统计' } },
      { path: 'faults', name: 'AdminFaults', component: FaultReports, meta: { title: '多模态故障检索' } },
      { path: 'qa-console', name: 'QAConsole', component: QAConsole, meta: { title: '检修建议复核' } },
      { path: 'inspection-templates', name: 'InspectionTemplates', component: InspectionTemplateList, meta: { title: '点检工单模板管理' } },
      { path: 'inspection-templates/add', name: 'InspectionTemplateAdd', component: InspectionTemplateForm, meta: { title: '创建点检模板' } },
      { path: 'inspection-templates/edit/:id', name: 'InspectionTemplateEdit', component: InspectionTemplateForm, meta: { title: '编辑点检模板' } },
      { path: 'all-inspections', name: 'AllInspections', component: InspectionOrderList, meta: { title: '所有工单监控' } },
      { path: 'maintenance-audit', name: 'MaintenanceAudit', component: MaintenanceRecords, meta: { title: '维保记录审核' } },
      { path: 'maintenance-audit/:id', name: 'MaintenanceAuditDetail', component: MaintenanceAuditDetail, meta: { title: '审核详情' } },
      { path: 'audit-log', name: 'AuditLog', component: AuditLog, meta: { title: '操作日志审计' } },
      { path: 'data-backup', name: 'DataBackup', component: DataBackup, meta: { title: '数据备份与恢复' } }
    ]
  },

  // ---- 维修工人端 ----
  {
    path: '/worker/login',
    name: 'WorkerLogin',
    component: WorkerLogin,
    meta: { public: true, role: 'worker' }
  },
  {
    path: '/worker',
    component: WorkerLayout,
    meta: { requiresAuth: true, role: 'worker' },
    children: [
      { path: '', redirect: '/worker/dashboard' },
      { path: 'dashboard', name: 'WorkerDashboard', component: WorkerDashboard, meta: { title: '工作台' } },
      { path: 'profile', name: 'WorkerProfile', component: WorkerProfile, meta: { title: '个人信息维护' } },
      { path: 'devices', name: 'WorkerDevices', component: WorkerDeviceView, meta: { title: '设备信息查看' } },
      { path: 'knowledge', name: 'WorkerKnowledge', component: WorkerKnowledgeSearch, meta: { title: '知识库查询' } },
      { path: 'faults', name: 'WorkerFaults', component: WorkerFaultReport, meta: { title: '多模态故障检索' } },
      { path: 'inspections', name: 'WorkerInspections', component: WorkerInspection, meta: { title: '点检工单执行' } },
      { path: 'maintenance', name: 'WorkerMaintenance', component: WorkerMaintenance, meta: { title: '维保记录与报告' } },
      { path: 'case-report', name: 'WorkerCaseReport', component: WorkerCaseReport, meta: { title: '故障案例上报' } },
      { path: 'stats', name: 'WorkerStats', component: WorkerStats, meta: { title: '个人工作统计' } },
      { path: 'knowledge-graph', name: 'WorkerKnowledgeGraph', component: WorkerKnowledgeGraph, meta: { title: '知识图谱查询' } },
      { path: 'offline', name: 'WorkerOffline', component: WorkerOffline, meta: { title: '离线工单缓存' } },
      { path: 'messages', name: 'WorkerMessages', component: WorkerMessages, meta: { title: '工单消息提醒' } },
      { path: 'quick-phrases', name: 'WorkerQuickPhrases', component: WorkerQuickPhrases, meta: { title: '快捷短语' } }
    ]
  },

  // 404
  {
    path: '/:pathMatch(.*)*',
    redirect: '/'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// ---- 全局路由守卫 ----
router.beforeEach((to, from, next) => {
  const token = getToken()
  const role = getRole()

  // 公开页面直接放行
  if (to.meta.public) {
    // 已登录用户访问登录页 → 重定向到对应首页
    if (token && (to.path === '/admin/login' || to.path === '/worker/login')) {
      if (role === 'admin') return next('/admin/dashboard')
      if (role === 'worker') return next('/worker/dashboard')
    }
    return next()
  }

  // 需要认证但未登录
  if (!token) {
    if (to.path.startsWith('/admin')) return next('/admin/login')
    if (to.path.startsWith('/worker')) return next('/worker/login')
    return next('/')
  }

  // 角色不匹配
  const routeRole = to.meta.role
  if (routeRole && role !== routeRole) {
    localStorage.removeItem('token')
    localStorage.removeItem('role')
    if (routeRole === 'admin') return next('/admin/login')
    if (routeRole === 'worker') return next('/worker/login')
    return next('/')
  }

  next()
})

export default router
