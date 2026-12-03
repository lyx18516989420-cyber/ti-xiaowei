<template>
  <div ref="containerRef" class="escalator-3d-container"></div>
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
let hoveredKey = null

const emit = defineEmits(['component-click', 'component-hover'])

const STATUS_COLORS = {
  normal:       { color: 0x10B981, emissive: 0x064E3B },
  fault:        { color: 0xEF4444, emissive: 0x7F1D1D },
  maintenance:  { color: 0xF59E0B, emissive: 0x78350F },
  warning:      { color: 0xF97316, emissive: 0x7C2D12 },
  disabled:     { color: 0x94A3B8, emissive: 0x475569 }
}

function getComponentStatus(key) {
  const comp = props.components.find(c => c.key === key)
  return comp?.status || 'normal'
}

function getStatusColor(key) {
  const s = getComponentStatus(key)
  return STATUS_COLORS[s] || { color: 0x60A5FA, emissive: 0x1E3A5F }
}

function initScene() {
  const container = containerRef.value
  if (!container) return
  const width = container.clientWidth
  const height = container.clientHeight

  scene = new THREE.Scene()
  scene.background = new THREE.Color(0x0F172A)
  scene.fog = new THREE.Fog(0x0F172A, 20, 50)

  camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 100)
  camera.position.set(10, 8, 14)
  camera.lookAt(0, 2, 0)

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
  dirLight.position.set(10, 20, 10)
  dirLight.castShadow = true
  dirLight.shadow.mapSize.width = 2048
  dirLight.shadow.mapSize.height = 2048
  dirLight.shadow.camera.left = -15
  dirLight.shadow.camera.right = 15
  dirLight.shadow.camera.top = 15
  dirLight.shadow.camera.bottom = -5
  scene.add(dirLight)

  const pointLight = new THREE.PointLight(0x10B981, 0.4, 30)
  pointLight.position.set(-8, 10, 5)
  scene.add(pointLight)

  // 地面
  const gridHelper = new THREE.GridHelper(30, 30, 0x334155, 0x1E293B)
  gridHelper.position.y = -0.01
  scene.add(gridHelper)

  const floorGeo = new THREE.PlaneGeometry(30, 30)
  const floorMat = new THREE.MeshStandardMaterial({
    color: 0x1E293B, roughness: 0.8, metalness: 0.2,
    transparent: true, opacity: 0.6
  })
  const floor = new THREE.Mesh(floorGeo, floorMat)
  floor.rotation.x = -Math.PI / 2
  floor.receiveShadow = true
  scene.add(floor)

  buildEscalatorModel()
  setupInteraction()
  animate()
}

function buildEscalatorModel() {
  componentMeshes = {}

  const ANGLE = -15 * Math.PI / 180  // 扶梯倾角约15度
  const LENGTH = 12
  const cosA = Math.cos(ANGLE)
  const sinA = Math.sin(ANGLE)

  // ── 桁架 ──
  const trussGroup = new THREE.Group()
  const trussMat = new THREE.MeshStandardMaterial({
    color: 0x475569, roughness: 0.4, metalness: 0.6
  })

  // 桁架主体框架
  const trussGeo = new THREE.BoxGeometry(LENGTH, 0.3, 2.5)
  const trussBottom = new THREE.Mesh(trussGeo, trussMat)
  trussBottom.position.set(0, 0.3, 0)
  trussBottom.rotation.z = ANGLE
  trussBottom.castShadow = true
  trussBottom.userData = { componentKey: 'truss', name: '桁架' }
  trussGroup.add(trussBottom)
  componentMeshes['truss'] = trussBottom

  // 桁架上方支撑结构
  const trussTopGeo = new THREE.BoxGeometry(LENGTH, 0.15, 2.2)
  const trussTop = new THREE.Mesh(trussTopGeo, trussMat)
  trussTop.position.set(0, 0.3 + sinA * 0 + 1.5, 0)
  trussTop.rotation.z = ANGLE
  trussTop.castShadow = true
  trussGroup.add(trussTop)

  // 桁架侧面框架杆
  const frameMat = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.5 })
  for (let i = -LENGTH / 2; i <= LENGTH / 2; i += 1.5) {
    const x = i
    const y1 = 0.3 + i * sinA
    const y2 = y1 + 1.5
    const barGeo = new THREE.BoxGeometry(0.08, 1.5, 0.08)
    for (const z of [-1.2, 1.2]) {
      const bar = new THREE.Mesh(barGeo, frameMat)
      bar.position.set(x, (y1 + y2) / 2, z)
      bar.castShadow = true
      trussGroup.add(bar)
    }
  }
  scene.add(trussGroup)

  // ── 梯级 ──
  const stepGroup = new THREE.Group()
  const stepMat = new THREE.MeshStandardMaterial({
    color: 0x3B82F6, roughness: 0.3, metalness: 0.4
  })
  const stepCount = 20
  const stepSpacing = LENGTH / stepCount
  for (let i = 0; i < stepCount; i++) {
    const t = i / stepCount
    const x = -LENGTH / 2 + i * stepSpacing
    const y = 0.7 + x * sinA
    const stepGeo = new THREE.BoxGeometry(0.8, 0.08, 2.0)
    const step = new THREE.Mesh(stepGeo, stepMat)
    step.position.set(x, y, 0)
    step.rotation.z = ANGLE
    step.castShadow = true
    step.receiveShadow = true
    step.userData = { componentKey: 'step', name: '梯级' }
    stepGroup.add(step)
  }
  scene.add(stepGroup)
  // 用第一个梯级作为高亮代理
  if (stepGroup.children.length > 0) {
    componentMeshes['step'] = stepGroup.children[0]
  }

  // ── 扶手带 ──
  const handrailGroup = new THREE.Group()
  const handrailMat = new THREE.MeshStandardMaterial({
    color: 0x1E293B, roughness: 0.6, metalness: 0.3
  })

  for (const side of [-1, 1]) {
    // 扶手带主体
    const hrGeo = new THREE.BoxGeometry(LENGTH, 0.1, 0.15)
    const hr = new THREE.Mesh(hrGeo, handrailMat)
    hr.position.set(0, 0.7 + 1.2 + sinA * 0, side * 1.3)
    hr.rotation.z = ANGLE
    hr.castShadow = true
    hr.userData = { componentKey: 'handrail', name: '扶手带' }
    handrailGroup.add(hr)

    // 扶手支架
    const supportMat = new THREE.MeshStandardMaterial({ color: 0x475569, roughness: 0.4 })
    for (let i = -LENGTH / 2 + 1; i < LENGTH / 2; i += 2) {
      const sGeo = new THREE.BoxGeometry(0.06, 1.2, 0.06)
      const support = new THREE.Mesh(sGeo, supportMat)
      const y = 0.7 + i * sinA
      support.position.set(i, y + 0.6, side * 1.3)
      support.castShadow = true
      handrailGroup.add(support)
    }
  }
  scene.add(handrailGroup)
  componentMeshes['handrail'] = handrailGroup.children[0]

  // ── 梳齿板 ──
  const combMat = new THREE.MeshStandardMaterial({
    color: 0xF59E0B, roughness: 0.3, metalness: 0.5
  })
  for (const end of [-1, 1]) {
    const x = end * LENGTH / 2
    const y = 0.7 + x * sinA
    const combGeo = new THREE.BoxGeometry(0.4, 0.06, 2.0)
    const comb = new THREE.Mesh(combGeo, combMat)
    comb.position.set(x + end * 0.25, y, 0)
    comb.castShadow = true
    comb.userData = { componentKey: 'comb_plate', name: '梳齿板' }
    scene.add(comb)
    if (end === -1) componentMeshes['comb_plate'] = comb
  }

  // ── 驱动链 ──
  const chainMat = new THREE.MeshStandardMaterial({
    color: 0x64748B, roughness: 0.5, metalness: 0.8
  })
  for (const side of [-0.9, 0.9]) {
    const chainGeo = new THREE.BoxGeometry(LENGTH - 1, 0.08, 0.08)
    const chain = new THREE.Mesh(chainGeo, chainMat)
    chain.position.set(0, 0.5, side)
    chain.rotation.z = ANGLE
    chain.castShadow = true
    chain.userData = { componentKey: 'drive_chain', name: '驱动链' }
    scene.add(chain)
    if (side < 0) componentMeshes['drive_chain'] = chain
  }

  // ── 主驱动（上端主机）──
  const driveGroup = new THREE.Group()
  const driveMat = new THREE.MeshStandardMaterial({
    color: 0x6366F1, roughness: 0.3, metalness: 0.8
  })
  const driveGeo = new THREE.CylinderGeometry(0.5, 0.5, 1.8, 24)
  const mainDrive = new THREE.Mesh(driveGeo, driveMat)
  mainDrive.rotation.x = Math.PI / 2
  const driveX = LENGTH / 2 - 0.5
  const driveY = 0.7 + driveX * sinA + 0.4
  mainDrive.position.set(driveX, driveY, 0)
  mainDrive.castShadow = true
  mainDrive.userData = { componentKey: 'main_drive', name: '主驱动' }
  driveGroup.add(mainDrive)
  componentMeshes['main_drive'] = mainDrive
  scene.add(driveGroup)

  // ── 控制柜 ──
  const cabMat = new THREE.MeshStandardMaterial({
    color: 0x334155, roughness: 0.3, metalness: 0.6
  })
  const cabGeo = new THREE.BoxGeometry(0.8, 1.5, 0.5)
  const cabinet = new THREE.Mesh(cabGeo, cabMat)
  cabinet.position.set(LENGTH / 2 + 0.5, 0.75, 1.8)
  cabinet.castShadow = true
  cabinet.userData = { componentKey: 'control_cabinet', name: '控制柜' }
  scene.add(cabinet)
  componentMeshes['control_cabinet'] = cabinet

  // 控制柜指示灯
  const ledMat = new THREE.MeshBasicMaterial({ color: 0x10B981 })
  for (let i = 0; i < 3; i++) {
    const ledGeo = new THREE.SphereGeometry(0.05, 8, 8)
    const led = new THREE.Mesh(ledGeo, ledMat)
    led.position.set(LENGTH / 2 + 0.5 - 0.15 + i * 0.15, 1.2, 2.06)
    scene.add(led)
  }

  // ── 制动器 ──
  const brakeMat = new THREE.MeshStandardMaterial({
    color: 0xEF4444, roughness: 0.3, metalness: 0.7
  })
  const brakeGeo = new THREE.BoxGeometry(0.4, 0.3, 0.6)
  const brake = new THREE.Mesh(brakeGeo, brakeMat)
  brake.position.set(driveX - 0.8, driveY + 0.5, 0)
  brake.castShadow = true
  brake.userData = { componentKey: 'brake', name: '制动器' }
  scene.add(brake)
  componentMeshes['brake'] = brake

  // ── 围裙板 ──
  const skirtMat = new THREE.MeshStandardMaterial({
    color: 0x475569, roughness: 0.4, metalness: 0.3,
    transparent: true, opacity: 0.6
  })
  for (const side of [-1, 1]) {
    const skirtGeo = new THREE.BoxGeometry(LENGTH - 1, 0.6, 0.05)
    const skirt = new THREE.Mesh(skirtGeo, skirtMat)
    const skirtY = 0.7 + sinA * 0
    skirt.position.set(0, skirtY, side * 1.0)
    skirt.rotation.z = ANGLE
    skirt.castShadow = true
    skirt.userData = { componentKey: 'skirt_guard', name: '围裙板' }
    scene.add(skirt)
    if (side < 0) componentMeshes['skirt_guard'] = skirt
  }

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

function setupInteraction() {
  raycaster = new THREE.Raycaster()
  mouse = new THREE.Vector2()

  const canvas = renderer.domElement
  let isDragging = false
  let prevX = 0, prevY = 0
  let cameraDistance = 18
  let rotY = 0.3, rotX = 0.25
  let targetRotY = rotY, targetRotX = rotX

  canvas.addEventListener('mousedown', (e) => {
    isDragging = true
    prevX = e.clientX
    prevY = e.clientY
    canvas.style.cursor = 'grabbing'
  })

  window.addEventListener('mouseup', () => {
    isDragging = false
    canvas.style.cursor = 'grab'
  })

  canvas.addEventListener('mousemove', (e) => {
    if (isDragging) {
      const dx = e.clientX - prevX
      const dy = e.clientY - prevY
      targetRotY += dx * 0.01
      targetRotX += dy * 0.01
      targetRotX = Math.max(-0.5, Math.min(1.0, targetRotX))
      prevX = e.clientX
      prevY = e.clientY
    }
  })

  canvas.addEventListener('wheel', (e) => {
    e.preventDefault()
    cameraDistance += e.deltaY * 0.015
    cameraDistance = Math.max(8, Math.min(35, cameraDistance))
  }, { passive: false })

  camera.userData = { rotY, rotX, targetRotY, targetRotX, cameraDistance }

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
      if (key) emit('component-click', key)
    }
  })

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
      canvas.style.cursor = 'grab'
    }
  })
}

function animate() {
  animationId = requestAnimationFrame(animate)

  if (camera.userData) {
    camera.userData.rotY += (camera.userData.targetRotY - camera.userData.rotY) * 0.08
    camera.userData.rotX += (camera.userData.targetRotX - camera.userData.rotX) * 0.08
    const r = camera.userData.cameraDistance
    const ay = camera.userData.rotY
    const ax = camera.userData.rotX
    camera.position.x = r * Math.cos(ax) * Math.sin(ay)
    camera.position.y = r * Math.sin(ax) + 2
    camera.position.z = r * Math.cos(ax) * Math.cos(ay)
    camera.lookAt(0, 2, 0)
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
.escalator-3d-container {
  width: 100%;
  height: 100%;
  min-height: 500px;
  border-radius: 12px;
  overflow: hidden;
  cursor: grab;
}
</style>
