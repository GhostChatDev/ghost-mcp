// The heavy part (three.js, MIT): one model, soft studio light, turned by hand. Draws only while something moves and is seen.
import {
  AnimationMixer, Box3, DirectionalLight, Group, Mesh, NeutralToneMapping, PCFSoftShadowMap, PerspectiveCamera, PlaneGeometry,
  PMREMGenerator, Scene, ShadowMaterial, Vector3, WebGLRenderer,
} from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

const rad = (d) => (d * Math.PI) / 180;

async function fetchModel(url, progress) {
  const answer = await fetch(url);
  if (!answer.ok) throw new Error(`${url} answered ${answer.status}`);
  const size = Number(answer.headers.get("content-length")), packed = answer.headers.get("content-encoding"), parts = [];
  let got = 0;
  for (const reader = answer.body.getReader(); ;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value); got += value.length;
    progress(size && !packed ? got / size : 0);
  }
  return new Blob(parts).arrayBuffer();
}

export async function stage(figure, progress, back) {
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const data = await fetchModel(figure.dataset.model, progress);
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(data, new URL(figure.dataset.model, document.baseURI).href);

  const canvas = document.createElement("canvas");
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" });
  renderer.toneMapping = NeutralToneMapping; // made for things on show: colours stay what the maker chose
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFSoftShadowMap;

  const scene = new Scene(), camera = new PerspectiveCamera(26, 1, 0.01, 100), turntable = new Group();
  const room = new PMREMGenerator(renderer), box = new RoomEnvironment();
  scene.environment = room.fromScene(box, 0.04).texture;
  scene.environmentIntensity = 0.65;
  room.dispose();

  // Any size and any origin: one unit high or wide, middle of its feet on the turntable
  const model = gltf.scene, bounds = new Box3().setFromObject(model), size = bounds.getSize(new Vector3()), middle = bounds.getCenter(new Vector3());
  const unit = 1 / (Math.max(size.x, size.y, size.z) || 1);
  model.scale.multiplyScalar(unit);
  model.position.sub(new Vector3(middle.x, bounds.min.y, middle.z)).multiplyScalar(unit);
  model.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });
  turntable.add(model);
  scene.add(turntable);
  const high = size.y * unit, round = Math.hypot(size.x, size.z) * unit * 0.5; // the circle it needs while it turns

  // Key from the upper left in front, a cool edge from behind. They stay while the model turns, so the light plays over it.
  const key = new DirectionalLight(0xfff1df, 2.4), edge = new DirectionalLight(0xbfd6ff, 1.6), reach = Math.max(high, round * 2);
  key.position.set(-0.7, 2.6, 1.1); key.target.position.set(0, high / 2, 0);
  key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.radius = 9; key.shadow.bias = -0.0004; key.shadow.normalBias = 0.01;
  Object.assign(key.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 0.1, far: 6 });
  edge.position.set(1.4, 1.5, -1.8);
  const floor = new Mesh(new PlaneGeometry(8, 8), new ShadowMaterial({ opacity: 0.22 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true;
  scene.add(key, key.target, edge, floor);

  // A clip that is asked for sets the first pose always, and plays unless people asked for less motion
  const clip = "clip" in figure.dataset && gltf.animations.find((a) => a.name === figure.dataset.clip);
  if ("clip" in figure.dataset && !clip) throw new Error(`no clip "${figure.dataset.clip}", it has: ${gltf.animations.map((a) => a.name).join(", ") || "none"}`);
  const poser = clip && new AnimationMixer(model);
  if (poser) { poser.clipAction(clip).play(); poser.update(0); }
  const mixer = poser && !calm.matches ? poser : null;

  const home = { turn: rad(Number(figure.dataset.turn ?? -30)), tilt: rad(Number(figure.dataset.tilt ?? 8)) };
  const now = { ...home }, speed = { turn: 0 };
  let ratio = Math.min(devicePixelRatio, 2), seen = true, loop = 0, last = 0, hand = null, slow = 0, drawn = 0, gone = false;

  function fit() {
    const w = figure.clientWidth, h = figure.clientHeight;
    if (!w || !h) return;
    renderer.setPixelRatio(ratio); renderer.setSize(w, h, false);
    camera.aspect = w / h;
    const up = Math.tan(rad(camera.fov / 2)), side = up * camera.aspect;
    const far = Math.max((high / 2 + round * Math.sin(Math.abs(now.tilt))) / up, round / side) * 1.02 + round * 0.8;
    camera.position.set(0, high / 2 + Math.sin(now.tilt) * far, Math.cos(now.tilt) * far);
    camera.lookAt(0, high / 2, 0);
    camera.updateProjectionMatrix();
  }
  function draw() { turntable.rotation.y = now.turn; fit.tilt !== now.tilt && fit(); fit.tilt = now.tilt; renderer.render(scene, camera); drawn++; figure.dataset.drawn = drawn; }
  function step(time) {
    loop = 0;
    const real = last ? time - last : 16, dt = Math.min(real, 50) / 1000;
    last = time;
    // A weak phone: fewer pixels, never fewer frames
    slow = real > 24 && real < 200 ? slow + 1 : Math.max(0, slow - 1);
    if (slow > 12 && ratio > 1) { ratio = Math.max(1, ratio * 0.75); slow = 0; fit(); }
    if (!hand) { now.turn += speed.turn * dt; speed.turn *= Math.exp(-3.2 * dt); now.tilt += (home.tilt - now.tilt) * (1 - Math.exp(-5 * dt)); }
    mixer?.update(dt);
    draw();
    if (mixer || hand || Math.abs(speed.turn) > 0.01 || Math.abs(now.tilt - home.tilt) > 0.002) wake(); else last = 0;
  }
  const wake = () => { if (!loop && seen && !document.hidden && !gone) loop = requestAnimationFrame(step); };

  canvas.tabIndex = 0;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", `${figure.querySelector("img")?.alt || "3D model"}. Turn it with the arrow keys.`);
  canvas.addEventListener("pointerdown", (e) => { if (e.button) return; hand = { id: e.pointerId, x: e.clientX, y: e.clientY, at: e.timeStamp }; speed.turn = 0; canvas.setPointerCapture(e.pointerId); wake(); });
  canvas.addEventListener("pointermove", (e) => {
    if (hand?.id !== e.pointerId) return;
    const by = ((e.clientX - hand.x) / figure.clientWidth) * Math.PI * 1.5; // once across = three quarters round
    now.turn += by;
    speed.turn = 0.6 * speed.turn + 0.4 * (by / Math.max(0.004, (e.timeStamp - hand.at) / 1000));
    if (e.pointerType === "mouse") now.tilt = Math.min(rad(45), Math.max(rad(-5), now.tilt + ((e.clientY - hand.y) / figure.clientHeight) * 1.5));
    Object.assign(hand, { x: e.clientX, y: e.clientY, at: e.timeStamp });
    wake();
  });
  const release = (e) => {
    if (hand?.id !== e.pointerId) return;
    if (calm.matches || e.type === "pointercancel" || e.timeStamp - hand.at > 90) speed.turn = 0;
    speed.turn = Math.max(-9, Math.min(9, speed.turn));
    hand = null; wake();
  };
  canvas.addEventListener("pointerup", release);
  canvas.addEventListener("pointercancel", release); // the finger scrolls the page: let go
  canvas.addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey) return; // Alt and left is "back" in the browser
    const by = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (e.key === "Home") now.turn = home.turn; else if (by) now.turn += by * rad(15); else return;
    e.preventDefault(); wake();
  });
  canvas.addEventListener("webglcontextlost", () => { stop(); back("the graphics card dropped the picture"); });

  const eye = new IntersectionObserver(([s]) => { seen = s.isIntersecting; last = 0; wake(); });
  const frame = new ResizeObserver(() => { fit(); draw(); });
  const awake = () => { last = 0; wake(); };
  document.addEventListener("visibilitychange", awake);
  function stop() {
    gone = true; cancelAnimationFrame(loop); eye.disconnect(); frame.disconnect();
    document.removeEventListener("visibilitychange", awake);
    scene.traverse((o) => { o.geometry?.dispose(); for (const m of [o.material].flat()) if (m) { Object.values(m).forEach((v) => v?.isTexture && v.dispose()); m.dispose(); } });
    scene.environment.dispose(); box.dispose(); renderer.dispose(); canvas.remove();
  }

  fit();
  await renderer.compileAsync(scene, camera); // no stutter at the first touch
  draw();
  figure.append(canvas);
  eye.observe(figure); frame.observe(figure);
  return { stop, turnTo: (degrees) => { now.turn = rad(degrees); speed.turn = 0; draw(); }, picture: (type, quality) => { draw(); return canvas.toDataURL(type, quality); }, info: () => ({ triangles: renderer.info.render.triangles, calls: renderer.info.render.calls, ratio }) };
}
