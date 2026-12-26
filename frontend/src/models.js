import * as T from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'

const pi = Math.PI
const ink = '#22232a',
  rubber = '#111218',
  chrome = '#b3b6bf',
  ivory = '#fff8e9'
const paints = ['#839db2', '#dbb899', '#848895', '#c6bddd', '#9cb6a5', '#f2ebe4', '#41485c', '#eb754e']
const colors = {
  'QuietSpace Max': '#e1dbcc',
  'Nova X1 Pro': '#c5b29b',
  'TimeTrack S5': '#ee6334',
  'Tempo Wave': '#5488a6',
  'Vector Flux': '#ccc2e8',
  'BassFlow 700': '#2a2d35',
}

export function studio(canvas) {
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true })
  const room = new RoomEnvironment()
  const pmrem = new T.PMREMGenerator(renderer)
  const env = pmrem.fromScene(room, 0.035)
  pmrem.dispose()
  room.dispose()
  const scene = new T.Scene()
  scene.environment = env.texture
  scene.environmentIntensity = 0.82
  const camera = new T.OrthographicCamera(-2, 2, 2, -2, 0.01, 60)
  camera.position.z = 10
  for (const [x, y, z, intensity, color] of [
    [-4, 6, 4, 2, '#fff9f3'],
    [4, 2, -3, 3, '#fff8ef'],
    [2, -3, 1, 0.38, '#fddfce'],
  ]) {
    const light = new T.DirectionalLight(color, intensity)
    light.position.set(x, y, z)
    scene.add(light)
  }
  let model
  function clear() {
    if (!model) return
    scene.remove(model)
    const resources = new Set()
    model.traverse((obj) => {
      if (!obj.isMesh) return
      resources.add(obj.geometry)
      resources.add(obj.material)
      if (obj.material.map) resources.add(obj.material.map)
    })
    resources.forEach((res) => res.dispose())
  }
  return {
    set(product) {
      clear()
      model = makeModel(product)
      scene.add(model)
    },
    resize(w, h) {
      renderer.setSize(w, h, false)
      camera.left = -2 * Math.max(1, w / h)
      camera.right = -camera.left
      camera.top = 2 * Math.max(1, h / w)
      camera.bottom = -camera.top
      camera.updateProjectionMatrix()
    },
    draw(y = 0, x = 0, zoom = 1) {
      model.rotation.set(x, y, 0, 'YXZ')
      camera.zoom = zoom
      camera.updateProjectionMatrix()
      renderer.render(scene, camera)
    },
    dispose() {
      clear()
      env.dispose()
      renderer.dispose()
      renderer.forceContextLoss()
    },
  }
}

// All geometry is built in model space. Normalize once, then orbit its center.
function makeModel({ category, name, accent = '#087f70' }) {
  const root = new T.Group()
  let parent = root
  const hash = [...name].reduce((n, c) => (n * 31 + c.charCodeAt(0)) >>> 0, 0)
  const paint = colors[name] || paints[hash % paints.length]
  const material = (color, metalness = 0.15, roughness = 0.38) =>
    new T.MeshStandardMaterial({ color, metalness, roughness })
  const alloy = material(paint, 0.57, 0.3),
    steel = material(chrome, 0.94, 0.22)
  const glass = material('#131520', 0.45, 0.13)
  function mesh(geo, mat, x = 0, y = 0, z = 0) {
    const obj = new T.Mesh(geo, mat.isMaterial ? mat : material(mat))
    obj.position.set(x, y, z)
    parent.add(obj)
    return obj
  }
  function box(w, h, d, m, x = 0, y = 0, z = 0, r = 0.05) {
    return mesh(r ? new RoundedBoxGeometry(w, h, d, 3, r) : new T.BoxGeometry(w, h, d), m, x, y, z)
  }
  function disc(r, d, m, x, y, z) {
    const obj = mesh(new T.CylinderGeometry(r, r, d, 64), m, x, y, z)
    obj.rotation.x = pi / 2
    return obj
  }
  const ring = (r, d, m, x, y, z) => mesh(new T.TorusGeometry(r, d, 16, 80), m, x, y, z)
  const ball = (r, m, x, y, z) => mesh(new T.SphereGeometry(r, 40, 28), m, x, y, z)
  function display(w, h, z, y = 0, clock = false) {
    const c = document.createElement('canvas')
    c.width = 768
    c.height = Math.round((c.width * h) / w)
    const ctx = c.getContext('2d')
    ctx.scale(c.width, c.height)
    ctx.fillStyle = '#12111c'
    ctx.fillRect(0, 0, 1, 1)
    if (clock) {
      for (let i = 0; i < 3; i++) {
        ctx.strokeStyle = ['#fd552d', '#ffd45d', '#77dbdc'][i]
        ctx.lineWidth = 0.047
        ctx.beginPath()
        ctx.arc(0.5, 0.5, 0.46 - 0.065 * i, -pi / 2, pi * (1.21 - i * 0.21))
        ctx.stroke()
      }
      ctx.fillStyle = 'white'
      ctx.font = 'bold 0.2px sans-serif'
      ctx.textAlign = 'center'
      ctx.fillText('10:09', 0.5, 0.57)
    } else {
      const tint = ['#3346a4', '#ee5131', '#156e82', '#744add'][hash % 4]
      for (let i = 0; i < 8; i++) {
        const g = ctx.createLinearGradient(0, 0.12 * i, 0.84, 0.46 + 0.13 * i)
        g.addColorStop(0, '#101022')
        g.addColorStop(0.35, tint)
        g.addColorStop(0.76, i % 2 ? '#ff9761' : '#fddfc6')
        g.addColorStop(1, '#372356')
        ctx.fillStyle = g
        ctx.beginPath()
        ctx.moveTo(0, i * 0.13)
        ctx.bezierCurveTo(0.48, 0.04 + i * 0.07, 0.45, 0.44 + i * 0.145, 1, -0.1 + i * 0.14)
        ctx.lineTo(1, 1)
        ctx.lineTo(0, 1)
        ctx.fill()
      }
    }
    const texture = new T.CanvasTexture(c)
    texture.colorSpace = T.SRGBColorSpace
    return mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: texture }), 0, y, z)
  }

  root.rotation.set(0.23, -0.48, -0.09, 'YXZ')
  if (category === 'Assistant') {
    mesh(new T.TorusKnotGeometry(0.9, 0.34, 240, 32, 2, 3), material(accent, 0.45, 0.22))
  } else if (category === 'Headphones') {
    const light = name === 'QuietSpace Max'
    const foam = material(light ? '#b9ae9b' : '#25262b', 0, 0.82)
    const seam = light ? '#857a6e' : rubber
    // Rounded rectangular cross-section swept along the headband.
    function band(radius, thickness, depth, mat) {
      const shape = new T.Shape()
      const t = thickness / 2,
        d = depth / 2
      shape.moveTo(-d + t, -t)
      shape.lineTo(d - t, -t)
      shape.absarc(d - t, 0, t, -pi / 2, pi / 2, false)
      shape.lineTo(-d + t, t)
      shape.absarc(-d + t, 0, t, pi / 2, pi * 1.5, false)
      const path = new T.CatmullRomCurve3(
        Array.from({ length: 65 }, (_, i) => {
          const a = (i / 64) * (pi + 0.28) - 0.14
          return new T.Vector3(radius * Math.cos(a), 0.24 + radius * 1.07 * Math.sin(a), 0)
        }),
      )
      mesh(new T.ExtrudeGeometry(shape, { steps: 96, extrudePath: path }), mat)
    }
    band(1.31, 0.145, 0.43, alloy)
    band(1.212, 0.132, 0.412, foam)
    for (const s of [-1, 1]) {
      const cup = new T.Group()
      root.add(cup)
      parent = cup
      cup.position.set(s * 1.1, -0.59, 0)
      cup.rotation.z = s * 0.235
      cup.rotation.y = (s * pi) / 2
      box(0.18, 0.78, 0.115, steel, 0, 0.799, 0.14)
      box(0.265, 0.53, 0.19, alloy, 0, 0.973, 0.14, 0.08)
      box(0.27, 0.033, 0.2, seam, 0, 0.774, 0.14)
      // Lathed earcups, with a recessed face, a gasket, and a soft rolled cushion.
      function shell(points, mat) {
        const obj = mesh(
          new T.LatheGeometry(
            points.map(([x, y]) => new T.Vector2(x, y)),
            96,
          ),
          mat,
        )
        obj.rotation.x = pi / 2
        obj.scale.z = 1.23
        mat.side = T.DoubleSide
      }
      shell(
        [
          [0, -0.12],
          [0.61, -0.12],
          [0.66, -0.08],
          [0.68, 0.02],
          [0.677, 0.13],
          [0.66, 0.225],
          [0.62, 0.3],
          [0.56, 0.35],
          [0.46, 0.388],
          [0.3, 0.406],
          [0, 0.415],
        ],
        alloy,
      )
      shell(
        [
          [0.31, -0.11],
          [0.32, -0.29],
          [0.35, -0.391],
          [0.41, -0.452],
          [0.51, -0.469],
          [0.597, -0.444],
          [0.659, -0.383],
          [0.687, -0.311],
          [0.687, -0.219],
          [0.66, -0.151],
          [0.59, -0.11],
        ],
        foam,
      )
      disc(0.47, 0.06, seam, 0, 0, -0.14).scale.z = 1.24
      for (const [r, z, d, m] of [
        [0.65, -0.116, 0.018, seam],
        [0.675, 0.124, 0.007, seam],
        [0.682, -0.316, 0.006, seam],
        [0.441, 0.39, 0.007, steel],
      ])
        ring(r, d, m, 0, 0, z).scale.y = 1.23
      for (const k of [-1, 1])
        box(0.064, 0.225, 0.012, light ? '#756c61' : chrome, k * 0.041, 0, 0.417, 0.006).rotation.z = -0.38
      for (let i = -3; i <= 3; i++) disc(0.012, 0.02, seam, i * 0.04, -0.664, 0.329)
      const dial = disc(0.093, 0.088, steel, 0.31, 0.733, 0.124)
      dial.rotation.x = 0
      dial.rotation.z = -0.43
    }
    root.rotation.set(0.16, -0.68, -0.32, 'ZXY')
  } else if (name.startsWith('ShieldGlass')) {
    const protector = material('#aec3db', 0.4, 0.13)
    protector.transparent = true
    protector.opacity = 0.62
    box(1.51, 3, 0.044, protector)
    disc(0.047, 0.048, ink, 0, 1.35, 0)
    box(0.28, 0.03, 0.06, rubber, 0, 1.45, 0)
  } else if (category === 'Phones' || category === 'Tablets') {
    const phone = category === 'Phones'
    const w = phone ? 1.53 : 2.12
    box(w, 3, 0.19, alloy, 0, 0, 0, 0.094)
    box(w - 0.06, 2.94, 0.04, paint, 0, 0, 0.092, 0.02)
    box(0.056, 0.48, 0.076, steel, -w / 2, 0.46, 0)
    if (phone) {
      box(w - 0.035, 2.965, 0.025, rubber, 0, 0, -0.099)
      display(w - 0.124, 2.81, -0.115).rotation.y = pi
      box(0.38, 0.087, 0.036, ink, 0, 1.296, -0.12)
      box(0.88, 0.91, 0.103, alloy, -0.275, 0.96, 0.16, 0.051)
      for (const [x, y] of [
        [-0.452, 1.16],
        [-0.452, 0.77],
        [-0.11, 0.958],
      ]) {
        disc(0.189, 0.086, steel, x, y, 0.224)
        disc(0.165, 0.09, ink, x, y, 0.233)
        disc(0.108, 0.04, glass, x, y, 0.26)
        disc(0.043, 0.009, '#393965', x - 0.017, y + 0.017, 0.28)
        disc(0.016, 0.01, ivory, x + 0.04, y + 0.04, 0.282)
      }
      disc(0.066, 0.03, ivory, -0.12, 1.26, 0.21)
      for (const i of [-1, 1]) box(0.077, 0.26, 0.023, steel, i * 0.05, -0.08, 0.119).rotation.z = -0.4
    } else {
      box(w - 0.02, 2.98, 0.025, rubber, 0, 0, 0.113)
      display(w - 0.17, 2.79, 0.129)
    }
    root.rotation.set(0.16, -0.56, -0.21)
  } else if (['Laptops', 'Televisions', 'Monitors'].includes(category) || name.startsWith('HomeHub')) {
    const laptop = category === 'Laptops',
      tv = category === 'Televisions'
    const w = name.endsWith('34') ? 4.4 : 3.4
    box(w, 2, 0.115, laptop ? alloy : ink)
    box(w - 0.04, 1.95, 0.02, rubber, 0, 0, 0.059)
    display(w - 0.155, 1.8, 0.072)
    if (laptop) {
      box(w, 0.1, 2.15, alloy, 0, -1.01, 1.02)
      box(3, 0.023, 1.07, ink, 0, -0.95, 0.79)
      const keys = new T.BoxGeometry(0.207, 0.02, 0.175)
      for (let i = -6; i <= 6; i++)
        for (let j = -2; j <= 2; j++) mesh(keys, material('#393a40'), i * 0.228, -0.928, 0.794 + j * 0.205)
      box(1.08, 0.012, 0.576, steel, 0, -0.953, 1.69)
      root.rotation.set(0.37, 0.56, -0.1)
    } else if (tv) {
      for (const s of [-1, 1]) box(0.09, 0.12, 0.66, ink, s * 1.24, -1.044, 0).rotation.y = s * 0.46
    } else {
      box(0.26, 0.7, 0.19, steel, 0, -1.21, -0.09)
      box(1.45, 0.08, 0.82, steel, 0, -1.55, 0)
    }
  } else if (category === 'Smartwatches') {
    const strap = material(paint, 0, 0.57)
    const loop = ring(1, 0.135, strap, 0, 0, -1)
    loop.rotation.y = pi / 2
    loop.scale.z = 3.65
    loop.scale.y = 1.29
    for (let i = 0; i < 7; i++) box(0.38, 0.042, 0.02, ink, 0, 1.367, -0.7 - i * 0.115)
    box(1.45, 1.67, 0.44, steel, 0, 0, 0, 0.22)
    box(1.36, 1.58, 0.3, ink, 0, 0, 0.105, 0.15)
    display(1.24, 1.39, 0.258, 0, true)
    const crown = disc(0.13, 0.13, steel, 0.755, 0.36, 0)
    crown.rotation.y = pi / 2
    root.rotation.set(0.32, -0.7, -0.35)
  } else if (name.startsWith('ProLens')) {
    disc(1, 1.92, ink, 0, 0, 0)
    for (let i = 0; i < 32; i++) ring(0.996, 0.024, i === 28 ? paint : '#393a3f', 0, 0, -0.94 + i * 0.06)
    ring(0.945, 0.074, rubber, 0, 0, 0.97)
    disc(0.81, 0.05, glass, 0, 0, 0.975)
    ring(0.645, 0.056, ink, 0, 0, 1.014)
    ball(0.57, material('#24204d', 0.7, 0.17), 0, 0, 0.77).scale.z = 0.6
    root.rotation.set(0.45, 0.79, -0.2)
  } else if (name.startsWith('SnapMini')) {
    box(0.44, 1.6, 0.46, alloy, 0, -0.81, 0, 0.2)
    disc(0.14, 0.09, ink, 0, -0.43, 0.206)
    disc(0.25, 0.48, alloy, 0, 0, 0)
    box(1.19, 0.22, 0.24, paint, 0.45, 0.12, 0)
    box(0.24, 1.08, 0.24, paint, 0.918, 0.57, 0)
    disc(0.25, 0.4, steel, 0.918, 1, 0)
    box(1.36, 0.26, 0.26, alloy, 0.33, 1, 0.13)
    for (const s of [-1, 1]) box(0.69, 0.103, 0.52, ink, 0, 1 + s * 0.432, 0.24)
    box(0.36, 0.89, 0.12, ink, 0, 1, 0.063)
  } else if (category === 'Cameras' || category === 'Projectors') {
    const projector = category === 'Projectors'
    box(2.7, 1.55, projector ? 1.63 : 0.82, projector ? alloy : ink, 0, 0, 0, 0.16)
    if (projector) {
      for (let i = 0; i < 14; i++) box(0.039, 1, 0.02, ink, -1.12 + i * 0.067, 0, 0.82)
    } else {
      box(0.6, 1.57, 1, rubber, -1.026, 0, 0.162, 0.14)
      box(0.77, 0.38, 0.48, ink, 0.135, 0.838, 0)
      for (const x of [-0.95, 0.94]) disc(0.217, 0.163, steel, x, 0.807, 0).rotation.x = 0
    }
    const x = projector ? 0.573 : 0.18
    disc(0.664, 1, ink, x, 0, 0.773)
    for (let i = 0; i < 10; i++) ring(0.648, 0.022, i === 1 ? paint : '#36373b', x, 0, 0.832 + i * 0.046)
    disc(0.539, 0.045, glass, x, 0, 1.28)
    ring(0.41, 0.046, rubber, x, 0, 1.3)
    ball(0.31, material('#1e204a', 0.8, 0.1), x, 0, 1.12)
    root.rotation.y = 0.57
  } else if (category === 'Controllers') {
    box(2.55, 0.97, 0.61, alloy, 0, 0.17, 0, 0.3)
    for (const s of [-1, 1]) {
      box(0.791, 1.73, 0.705, alloy, s * 1.058, -0.144, 0, 0.35).rotation.z = s * 0.264
      disc(0.244, 0.15, ink, s * 0.511, -0.07, 0.339)
      disc(0.176, 0.09, rubber, s * 0.511, -0.07, 0.445)
      box(0.595, 0.245, 0.339, rubber, s * 0.972, 0.631, -0.05)
    }
    box(0.132, 0.51, 0.1, ink, -1, 0.234, 0.357)
    box(0.51, 0.132, 0.1, ink, -1, 0.234, 0.357)
    for (let i = 0; i < 4; i++)
      disc(
        0.083,
        0.1,
        [ink, '#f04a26', ink, ink][i],
        1 + 0.203 * Math.cos((i * pi) / 2),
        0.23 + 0.203 * Math.sin((i * pi) / 2),
        0.357,
      )
    box(0.653, 0.307, 0.032, ink, 0, 0.385, 0.31)
    root.rotation.set(0.21, 0.42, -0.26)
  } else if (category === 'Earbuds') {
    for (const s of [-1, 1]) {
      const bud = new T.Group()
      parent = bud
      root.add(bud)
      bud.position.set(s * 0.74, s * 0.21, 0)
      bud.rotation.z = s * 0.48
      ball(0.537, alloy, 0, 0.43, 0)
      box(0.313, 1.39, 0.325, alloy, s * 0.194, -0.22, 0.21, 0.155)
      ball(0.313, rubber, -s * 0.428, 0.463, 0.073)
      disc(0.131, 0.052, ink, 0, 0.493, 0.51)
      disc(0.135, 0.045, steel, s * 0.194, -0.89, 0.211).rotation.x = 0
    }
  } else if (name.startsWith('StreamMic')) {
    disc(0.52, 1.58, ink, 0, 0.48, 0).rotation.x = 0
    ball(0.52, ink, 0, 1.21, 0)
    for (let i = 0; i < 12; i++) ring(0.52, 0.016, '#52545a', 0, 0.58 + i * 0.06, 0).rotation.x = pi / 2
    disc(0.153, 0.108, steel, 0, 0.118, 0.525)
    for (const s of [-1, 1]) {
      box(0.084, 1.06, 0.17, alloy, s * 0.623, -0.17, 0)
      disc(0.15, 0.204, steel, s * 0.599, 0.292, 0).rotation.y = pi / 2
    }
    box(1.32, 0.096, 0.17, alloy, 0, -0.694, 0)
    box(0.16, 0.61, 0.16, steel, 0, -0.99, 0)
    disc(0.831, 0.116, ink, 0, -1.282, 0).rotation.x = 0
  } else if (category === 'Speakers' || name.startsWith('DeskSound')) {
    box(2.56, 1.5, 1.22, alloy, 0, 0, 0, 0.36)
    for (const x of [-0.58, 0.58]) {
      disc(0.523, 0.055, ink, x, 0, 0.61)
      ring(0.49, 0.025, steel, x, 0, 0.65)
      disc(0.405, 0.038, rubber, x, 0, 0.643)
      ball(0.213, glass, x, 0, 0.62).scale.z = 0.52
    }
    for (let i = -1; i <= 1; i++) box(0.124, 0.06, 0.101, rubber, 0.24 * i, 0.75, 0)
  } else if (category === 'Routers' || name.startsWith('KeyBoard')) {
    box(3, 0.28, 1.48, alloy)
    if (category === 'Routers') {
      for (const x of [-1.25, -0.43, 0.43, 1.25])
        box(0.112, 1.77, 0.131, ink, x, 0.84, -0.62).rotation.z = -x * 0.18
      for (let i = 0; i < 6; i++) disc(0.026, 0.02, '#50d997', -0.38 + 0.15 * i, 0, 0.74)
    } else {
      for (let i = -6; i <= 6; i++)
        for (let j = -2; j <= 2; j++) box(0.196, 0.09, 0.22, ink, i * 0.214, 0.18, j * 0.255, 0.015)
      root.rotation.x = 1
    }
  } else if (name.startsWith('ClickMaster')) {
    ball(1, alloy, 0, 0, 0).scale.set(0.81, 1.3, 0.515)
    box(0.15, 0.52, 0.18, rubber, 0, 0.48, 0.472)
  } else {
    box(1.66, 2.55, 0.56, alloy, 0, 0, 0, 0.19)
    box(1.49, 0.19, 0.025, ink, 0, 0.815, 0.284)
    for (let i = 0; i < 4; i++) disc(0.031, 0.024, ivory, -0.59 + i * 0.123, 0.816, 0.307)
    box(0.48, 0.118, 0.208, ink, 0, 1.249, 0)
    if (name.startsWith('ChargeHub'))
      for (const s of [-1, 1]) box(0.132, 0.65, 0.12, steel, s * 0.41, -1.52, 0)
    root.rotation.set(0.41, -0.57, -0.34)
  }
  const bounds = new T.Box3().setFromObject(root, true)
  root.position.sub(bounds.getCenter(new T.Vector3()))
  const pivot = new T.Group()
  pivot.add(root)
  pivot.scale.setScalar(3.53 / Math.max(...bounds.getSize(new T.Vector3()).toArray().slice(0, 2)))
  return pivot
}
