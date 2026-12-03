<template>
  <div ref="containerRef" class="elevator-3d-container"></div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as THREE from 'three'

const props = defineProps({
  components: { type: Array, default: () => [] },
  deviceStatus: { type: String, default: 'normal' }
})

const containerRef = ref(null)
let scene, camera, renderer, animationId
let componentMeshes = {}
let raycaster, mouse
let highlightMesh = null
let hoveredKey = null

// 状态颜色映射
const STATUS_COLORS = {
  normal:       { color: 0x10B981, emissive: 0x064E3B },
  fault:        { color: 0xEF4444, emissive: 0x7F1D1D },
  maintenance:  { color: 0xF59E0B, emissive: 0x78350F },
  warning:      { color: 0xF97316, emissive: 0x7C2D12 },
  disabled:     { color: 0x94A3B8, emissive: 0x475569 }
}

const DEFAULT_COLOR = 0x60A5FA
const DEFAULT_EMISSIVE = 0x1E3A5F

function getComponentStatus(key) {
  const comp = props.components.find(c => c.key === key)
  return comp?.status || 'normal'
}

function getStatusColor(key) {
  const s = getComponentStatus(key)
  return STATUS_COLORS[s] || { color: DEFAULT_COLOR, emissive: DEFAULT_EMISSIVE }
}

function initScene() {
  const container = containerRef.value
  if (!container) return
  const width = container.clientWidth
  const height = container.clientHeight

  // 场景
  scene = new THREE.Scene()
  scene.background = new THREE.Color(0x0F172A)
  scene.fog = new THREE.Fog(0x0F172A, 15, 40)

  // 相机
  camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100)
  camera.position.set(8, 6, 12)
  camera.lookAt(0, 3, 0)

  // 渲染器
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
  renderer.setSize(width, height)
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap
  container.appendChild(renderer.domElement)

  // 灯光
  const ambientLight = new THREE.AmbientLight(0x6366F1, 0.4)
  scene.add(ambientLight)

  const dirLight = new THREE.DirectionalLight(0xffffff, 0.8)
  dirLight.position.set(10, 15, 8)
  dirLight.castShadow = true
  dirLight.shadow.mapSize.width = 2048
  dirLight.shadow.mapSize.height = 2048
  dirLight.shadow.camera.left = -10
  dirLight.shadow.camera.right = 10
  dirLight.shadow.camera.top = 15
  dirLight.shadow.camera.bottom = -5
  scene.add(dirLight)

  const pointLight = new THREE.PointLight(0x2563EB, 0.5, 30)
  pointLight.position.set(-5, 8, 5)
  scene.add(pointLight)

  // 地面网格
  const gridHelper = new THREE.GridHelper(20, 20, 0x334155, 0x1E293B)
  gridHelper.position.y = -0.01
  scene.add(gridHelper)

  // 地面平面
  const floorGeo = new THREE.PlaneGeometry(20, 20)
  const floorMat = new THREE.MeshStandardMaterial({
    color: 0x1E293B,
    roughness: 0.8,
    metalness: 0.2,
    transparent: true,
    opacity: 0.6
  })
  const floor = new THREE.Mesh(floorGeo, floorMat)
  floor.rotation.x = -Math.PI / 2
  floor.receiveShadow = true
  scene.add(floor)

  buildElevatorModel()
  setupRaycaster()
  animate()
}

function buildElevatorModel() {
  componentMeshes = {}

  // ── 井道结构（导轨框架）──
  const shaftGroup = new THREE.Group()
  shaftGroup.name = 'shaft'

  // 左右导轨
  const railMat = new THREE.MeshStandardMaterial({
    color: 0x475569, roughness: 0.4, metalness: 0.7
  })
  for (const x of [-2.2, 2.2]) {
    const railGeo = new THREE.BoxGeometry(0.12, 10, 0.12)
    const rail = new THREE.Mesh(railGeo, railMat)
    rail.position.set(x, 5, 0)
    rail.castShadow = true
    rail.userData = { componentKey: 'guide_rail', name: '导轨' }
    shaftGroup.add(rail)
    componentMeshes['guide_rail'] = rail
  }

  // 井道顶部横梁
  const beamGeo = new THREE.BoxGeometry(5, 0.2, 0.2)
  const beam = new THREE.Mesh(beamGeo, railMat)
  beam.position.set(0, 10, 0)
  beam.castShadow = true
  shaftGroup.add(beam)

  // 底部横梁
  const beam2 = new THREE.Mesh(beamGeo, railMat)
  beam2.position.set(0, 0, 0)
  beam2.castShadow = true
  shaftGroup.add(beam2)

  scene.add(shaftGroup)

  // ── 曳引机 ──
  const tractionGroup = new THREE.Group()
  const tractionMat = new THREE.MeshStandardMaterial({
    color: 0x6366F1, roughness: 0.3, metalness: 0.8
  })
  const tractionGeo = new THREE.CylinderGeometry(0.6, 0.6, 1.2, 24)
  const traction = new THREE.Mesh(tractionGeo, tractionMat)
  traction.rotation.z = Math.PI / 2
  traction.position.set(0, 10, 0.8)
  traction.castShadow = true
  traction.userData = { componentKey: 'traction_machine', name: '曳引机' }
  tractionGroup.add(traction)
  componentMeshes['traction_machine'] = traction

  // 曳引机支架
  const supportGeo = new THREE.BoxGeometry(0.2, 0.6, 0.8)
  const supportMat = new THREE.MeshStandardMaterial({ color: 0x475569, roughness: 0.5 })
  for (const x of [-0.5, 0.5]) {
    const support = new THREE.Mesh(supportGeo, supportMat)
    support.position.set(x, 10.3, 0.8)
    support.castShadow = true
    tractionGroup.add(support)
  }
  scene.add(tractionGroup)

  // ── 钢丝绳 ──
  const cableMat = new THREE.MeshStandardMaterial({
    color: 0x94A3B8, roughness: 0.6, metalness: 0.9
  })
  for (const x of [-1.5, -0.5, 0.5, 1.5]) {
    const cableGeo = new THREE.CylinderGeometry(0.03, 0.03, 7.5, 8)
    const cable = new THREE.Mesh(cableGeo, cableMat)
    cable.position.set(x, 6.25, 0.3)
    cable.castShadow = true
    cable.userData = { componentKey: 'cable', name: '钢丝绳' }
    scene.add(cable)
  }
  // 钢丝绳用一个代理mesh做高亮
  const cableProxyGeo = new THREE.BoxGeometry(3.2, 7.5, 0.1)
  const cableProxyMat = new THREE.MeshBasicMaterial({ visible: false })
  const cableProxy = new THREE.Mesh(cableProxyGeo, cableProxyMat)
  cableProxy.position.set(0, 6.25, 0.3)
  cableProxy.userData = { componentKey: 'cable', name: '钢丝绳' }
  scene.add(cableProxy)
  componentMeshes['cable'] = cableProxy

  // ── 轿厢 ──
  const carGroup = new THREE.Group()
  const carMat = new THREE.MeshStandardMaterial({
    color: 0x3B82F6, roughness: 0.3, metalness: 0.5,
    transparent: true, opacity: 0.85
  })
  const carGeo = new THREE.BoxGeometry(3, 2.5, 2.5)
  const car = new THREE.Mesh(carGeo, carMat)
  car.position.set(0, 3.5, 0)
  car.castShadow = true
  car.receiveShadow = true
  car.userData = { componentKey: 'car', name: '轿厢' }
  carGroup.add(car)
  componentMeshes['car'] = car

  // 轿厢框架边
  const frameMat = new THREE.MeshStandardMaterial({ color: 0x1E40AF, roughness: 0.4, metalness: 0.6 })
  const edges = [
    { pos: [1.5, 3.5, 1.25], size: [0.08, 2.5, 0.08] },
    { pos: [-1.5, 3.5, 1.25], size: [0.08, 2.5, 0.08] },
    { pos: [1.5, 3.5, -1.25], size: [0.08, 2.5, 0.08] },
    { pos: [-1.5, 3.5, -1.25], size: [0.08, 2.5, 0.08] },
  ]
  for (const e of edges) {
    const geo = new THREE.BoxGeometry(...e.size)
    const m = new THREE.Mesh(geo, frameMat)
    m.position.set(...e.pos)
    m.castShadow = true
    carGroup.add(m)
  }

  // 轿厢顶部装饰
  const carTopGeo = new THREE.BoxGeometry(3.2, 0.15, 2.7)
  const carTop = new THREE.Mesh(carTopGeo, frameMat)
  carTop.position.set(0, 4.83, 0)
  carTop.castShadow = true
  carGroup.add(carTop)
  scene.add(carGroup)

  // ── 门系统 ──
  const doorGroup = new THREE.Group()
  const doorMat = new THREE.MeshStandardMaterial({
    color: 0x60A5FA, roughness: 0.2, metalness: 0.7,
    transparent: true, opacity: 0.7
  })
  const doorLeftGeo = new THREE.BoxGeometry(1.4, 2.2, 0.08)
  const doorLeft = new THREE.Mesh(doorLeftGeo, doorMat)
  doorLeft.position.set(-0.75, 3.5, 1.3)
  doorLeft.castShadow = true
  doorLeft.userData = { componentKey: 'door', name: '门系统' }
  doorGroup.add(doorLeft)

  const doorRight = new THREE.Mesh(doorLeftGeo, doorMat)
  doorRight.position.set(0.75, 3.5, 1.3)
  doorRight.castShadow = true
  doorGroup.add(doorRight)

  // 门框
  const doorFrameMat = new THREE.MeshStandardMaterial({ color: 0x1E40AF, roughness: 0.3 })
  const frameTopGeo = new THREE.BoxGeometry(3, 0.15, 0.1)
  const frameTop = new THREE.Mesh(frameTopGeo, doorFrameMat)
  frameTop.position.set(0, 4.7, 1.3)
  frameTop.castShadow = true
  doorGroup.add(frameTop)
  scene.add(doorGroup)
  componentMeshes['door'] = doorLeft

  // ── 对重 ──
  const cwMat = new THREE.MeshStandardMaterial({
    color: 0x64748B, roughness: 0.5, metalness: 0.4
  })
  const cwGeo = new THREE.BoxGeometry(1.5, 2, 0.8)
  const counterweight = new THREE.Mesh(cwGeo, cwMat)
  counterweight.position.set(0, 7, -1.8)
  counterweight.castShadow = true
  counterweight.userData = { componentKey: 'counterweight', name: '对重' }
  scene.add(counterweight)
  componentMeshes['counterweight'] = counterweight

  // ── 控制柜 ──
  const cabinetGroup = new THREE.Group()
  const cabMat = new THREE.MeshStandardMaterial({
    color: 0x334155, roughness: 0.3, metalness: 0.6
  })
  const cabGeo = new THREE.BoxGeometry(1, 2, 0.6)
  const cabinet = new THREE.Mesh(cabGeo, cabMat)
  cabinet.position.set(3.5, 1, 0)
  cabinet.castShadow = true
  cabinet.userData = { componentKey: 'control_cabinet', name: '控制柜' }
  cabinetGroup.add(cabinet)

  // 控制柜面板指示灯
  const ledGeo = new THREE.SphereGeometry(0.06, 8, 8)
  const ledMat = new THREE.MeshBasicMaterial({ color: 0x10B981 })
  for (let i = 0; i < 3; i++) {
    const led = new THREE.Mesh(ledGeo, ledMat)
    led.position.set(3.5 - 0.25 + i * 0.25, 1.6, 0.31)
    cabinetGroup.add(led)
  }
  scene.add(cabinetGroup)
  componentMeshes['control_cabinet'] = cabinet

  // ── 限速器 ──
  const govMat = new THREE.MeshStandardMaterial({ color: 0xF59E0B, roughness: 0.3, metalness: 0.7 })
  const govGeo = new THREE.CylinderGeometry(0.25, 0.25, 0.15, 16)
  const governor = new THREE.Mesh(govGeo, govMat)
  governor.rotation.x = Math.PI / 2
  governor.position.set(-3, 9.5, 0.5)
  governor.castShadow = true
  governor.userData = { componentKey: 'speed_governor', name: '限速器' }
  scene.add(governor)
  componentMeshes['speed_governor'] = governor

  // ── 安全钳 ──
  const sgMat = new THREE.MeshStandardMaterial({ color: 0xEF4444, roughness: 0.4, metalness: 0.6 })
  for (const x of [-2.2, 2.2]) {
    const sgGeo = new THREE.BoxGeometry(0.3, 0.4, 0.3)
    const safetyGear = new THREE.Mesh(sgGeo, sgMat)
    safetyGear.position.set(x, 2.5, 0)
    safetyGear.castShadow = true
    safetyGear.userData = { componentKey: 'safety_gear', name: '安全钳' }
    scene.add(safetyGear)
  }
  componentMeshes['safety_gear'] = scene.children.find(c => c.userData?.componentKey === 'safety_gear')

  // ── 缓冲器 ──
  const bufMat = new THREE.MeshStandardMaterial({ color: 0x8B5CF6, roughness: 0.4, metalness: 0.5 })
  for (const x of [-1.5, 1.5]) {
    const bufGeo = new THREE.CylinderGeometry(0.2, 0.3, 0.8, 12)
    const buffer = new THREE.Mesh(bufGeo, bufMat)
    buffer.position.set(x, 0.4, 0)
    buffer.castShadow = true
    buffer.userData = { componentKey: 'buffer', name: '缓冲器' }
    scene.add(buffer)
  }
  componentMeshes['buffer'] = scene.children.find(c => c.userData?.componentKey === 'buffer')

  // 应用初始状态颜色
  applyStatusColors()
}

function applyStatusColors() {
  for (const [key, mesh] of Object.entries(componentMeshes)) {
    if (!mesh) continue
    const { color, emissive } = getStatusColor(key)
    if (mesh.material) {
      mesh.material.color.setHex(color)
      if (mesh.material.emissive) {
        mesh.material.emissive.setHex(emissive)
        mesh.material.emissiveIntensity = 0.3
      }
    }
  }
}

function setupRaycaster() {
  raycaster = new THREE.Raycaster()
  mouse = new THREE.Vector2()

  const canvas = renderer.domElement

  // 鼠标拖拽旋转
  let isDragging = false
  let prevX = 0, prevY = 0
  let rotY = 0.3, rotX = 0.2
  let cameraDistance = 15
  let targetRotY = rotY, targetRotX = rotX

  canvas.addEventListener('mousedown', (e) => {
    isDragging = true
    prevX = e.clientX
    prevY = e.clientY
  })

  window.addEventListener('mouseup', () => { isDragging = false })

  canvas.addEventListener('mousemove', (e) => {
    const rect = canvas.getBoundingClientRect()
    mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1
    mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1

    if (isDragging) {
      const dx = e.clientX - prevX
      const dy = e.clientY - prevY
      targetRotY += dx * 0.01
      targetRotX += dy * 0.01
      targetRotX = Math.max(-0.8, Math.min(1.0, targetRotX))
      prevX = e.clientX
      prevY = e.clientY
    }
  })

  // 滚轮缩放
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault()
    cameraDistance += e.deltaY * 0.01
    cameraDistance = Math.max(6, Math.min(30, cameraDistance))
  }, { passive: false })

  // 存储用于animate
  camera.userData = { rotY, rotX, targetRotY, targetRotX, cameraDistance, isDragging }

  // 点击部件
  canvas.addEventListener('click', (e) => {
    if (isDragging) return
    const rect = canvas.getBoundingClientRect()
    mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1
    mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1
    raycaster.setFromCamera(mouse, camera)
    const meshes = Object.values(componentMeshes).filter(m => m)
    const intersects = raycaster.intersectObjects(meshes, false)
    if (intersects.length > 0) {
      const key = intersects[0].object.userData.componentKey
      if (key) {
        emit('component-click', key)
      }
    }
  })

  // hover
  canvas.addEventListener('mousemove', (e) => {
    if (isDragging) return
    const rect = canvas.getBoundingClientRect()
    mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1
    mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1
    raycaster.setFromCamera(mouse, camera)
    const meshes = Object.values(componentMeshes).filter(m => m)
    const intersects = raycaster.intersectObjects(meshes, false)
    if (intersects.length > 0) {
      const key = intersects[0].object.userData.componentKey
      if (key !== hoveredKey) {
        hoveredKey = key
        const comp = props.components.find(c => c.key === key)
        emit('component-hover', { key, name: comp?.name || key, status: comp?.status || 'normal' })
        canvas.style.cursor = 'pointer'
      }
    } else {
      if (hoveredKey) {
        hoveredKey = null
        emit('component-hover', null)
      }
      canvas.style.cursor = isDragging ? 'grabbing' : 'grab'
    }
  })
}

const emit = defineEmits(['component-click', 'component-hover'])

function animate() {
  animationId = requestAnimationFrame(animate)

  // 平滑相机旋转
  if (camera.userData) {
    camera.userData.rotY += (camera.userData.targetRotY - camera.userData.rotY) * 0.08
    camera.userData.rotX += (camera.userData.targetRotX - camera.userData.rotX) * 0.08
    const r = camera.userData.cameraDistance
    const ay = camera.userData.rotY
    const ax = camera.userData.rotX
    camera.position.x = r * Math.cos(ax) * Math.sin(ay)
    camera.position.y = r * Math.sin(ax) + 3
    camera.position.z = r * Math.cos(ax) * Math.cos(ay)
    camera.lookAt(0, 4, 0)
  }

  // 轿厢轻微浮动效果
  if (componentMeshes['car']) {
    const t = Date.now() * 0.001
    componentMeshes['car'].position.y = 3.5 + Math.sin(t * 0.5) * 0.05
  }

  renderer.render(scene, camera)
}

function onResize() {
  const container = containerRef.value
  if (!container || !renderer) return
  const width = container.clientWidth
  const height = container.clientHeight
  camera.aspect = width / height
  camera.updateProjectionMatrix()
  renderer.setSize(width, height)
}

watch(() => props.components, () => {
  applyStatusColors()
}, { deep: true })

onMounted(() => {
  initScene()
  window.addEventListener('resize', onResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', onResize)
  if (animationId) cancelAnimationFrame(animationId)
  if (renderer) {
    renderer.dispose()
    if (renderer.domElement && renderer.domElement.parentNode) {
      renderer.domElement.parentNode.removeChild(renderer.domElement)
    }
  }
  scene = null
  camera = null
  renderer = null
})
</script>

<style scoped>
.elevator-3d-container {
  width: 100%;
  height: 100%;
  min-height: 500px;
  border-radius: 12px;
  overflow: hidden;
  cursor: grab;
}
</style>
