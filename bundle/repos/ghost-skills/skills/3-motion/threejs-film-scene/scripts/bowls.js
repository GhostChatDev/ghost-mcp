// Three glazed bowls drop into each other: a 6 second product scene in 3D that plays on a page and can be filmed.
//   npm install three@0.188.0 esbuild            in an empty folder, with bowls.js and bowls.html copied into it
//   npx esbuild bowls.js --bundle --minify --outfile=bowls.bundle.js        then open bowls.html
// Film it with film.mjs of the skill titles-and-text-motion. Your own thing: change the bowls, the colours and seek().
import * as THREE from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'

const canvas = document.querySelector('canvas'), calm = matchMedia('(prefers-reduced-motion: reduce)').matches
const filming = new URLSearchParams(location.search).has('film')
let renderer
try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: filming }) }
catch (e) { document.querySelector('#sorry').hidden = false; throw e }       // the picture under it stays
renderer.setPixelRatio(filming ? 1 : Math.min(devicePixelRatio, 2))
renderer.toneMapping = THREE.ACESFilmicToneMapping
renderer.shadowMap.enabled = true
renderer.shadowMap.type = THREE.PCFShadowMap

const scene = new THREE.Scene()
scene.background = new THREE.Color('#2b3a42')
scene.fog = new THREE.Fog('#2b3a42', 9, 20)
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture   // soft light from all sides
scene.environmentIntensity = 0.35
const sun = new THREE.DirectionalLight('#ffd9a0', 3.2)                         // one low window, warm
sun.position.set(-5, 4, 3); sun.castShadow = true
sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 5; sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.03
Object.assign(sun.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4, near: 1, far: 16 })
scene.add(sun)

const table = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 0.2, 96), new THREE.MeshStandardMaterial({ color: '#5f7480', roughness: 0.9 }))
table.position.y = -0.1; table.receiveShadow = true; scene.add(table)

// A bowl is one line, turned round: outside up, over the rim, inside down.
const line = [[0, 0], [.42, 0], [.44, .1], [.95, .42], [1.18, .86], [1.2, .9], [1.14, .9], [.9, .5], [.4, .2], [0, .16]].map(([x, y]) => new THREE.Vector2(x, y))
const shape = new THREE.LatheGeometry(new THREE.SplineCurve(line).getPoints(60), 96)
const stack = new THREE.Group(); scene.add(stack)
const bowls = ['#c8553d', '#e9d8b4', '#3f7d7a'].map((color, i) => {
  const b = new THREE.Mesh(shape, new THREE.MeshPhysicalMaterial({ color, roughness: 0.42, clearcoat: 0.6, clearcoatRoughness: 0.25, side: THREE.DoubleSide }))
  b.castShadow = b.receiveShadow = true; b.scale.setScalar(1 - i * 0.16); stack.add(b)
  return b
})

const LENGTH = 6, camera = new THREE.PerspectiveCamera(32, 1, 0.1, 60)
const part = (t, from, secs) => Math.min(1, Math.max(0, (t - from) / secs)), travel = k => k * k * (3 - 2 * k)
let last = 0
function seek(t) {                                   // the picture depends on t and on nothing else
  last = t
  bowls.forEach((b, i) => {
    const fall = part(t, 0.4 + i * 0.55, 0.42), rock = Math.exp(-6 * Math.max(0, t - 0.82 - i * 0.55)) * (fall === 1 ? 1 : 0)
    b.visible = fall > 0
    b.position.y = i * 0.36 + 3.2 * (1 - fall * fall)                        // falls faster and faster
    b.rotation.z = 0.1 * rock * Math.sin((t - 0.82 - i * 0.55) * 26)         // then rocks and lies still
  })
  const go = travel(part(t, 0.3, 5)), a = -0.5 + 0.55 * go
  camera.position.set(Math.sin(a) * (7.2 - go), 3.1 - 0.7 * go, Math.cos(a) * (7.2 - go)); camera.lookAt(0, 0.65, 0)
  renderer.render(scene, camera)
}
function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight
  renderer.setSize(w, h, false); camera.aspect = w / h
  camera.fov = w < h ? 48 : 32; camera.updateProjectionMatrix()              // upright: wider, or the sides are cut
}
addEventListener('resize', () => { resize(); seek(last) })
resize()
window.film = { length: LENGTH, fps: 30, width: innerWidth, height: innerHeight, seek, ready: Promise.resolve() }
if (calm) seek(LENGTH)                               // less motion: the finished picture
else if (!filming) { const t0 = performance.now(); renderer.setAnimationLoop(now => { const t = (now - t0) / 1000; seek(Math.min(t, LENGTH)); if (t > LENGTH) renderer.setAnimationLoop(null) }) }
