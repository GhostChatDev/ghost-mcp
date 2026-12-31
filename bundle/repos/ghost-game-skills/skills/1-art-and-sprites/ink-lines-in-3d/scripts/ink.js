// Needs three (MIT): npm install three. Tried with 0.188.
// The ink look: every pixel knows which part it belongs to and which way it faces. Where that changes, a line is drawn: thick on
// buildings, thin on characters. Just inside the line, on the lit side, a broken white line: the highlight of a tattoo.
import * as THREE from "three"; THREE.ColorManagement.enabled = false;
export function inkRenderer(canvas, w, h, { paper = "#e9dcc0", ink = "#17131a", thick = 5, thin = 1.6, white = 1 } = {}) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: true, premultipliedAlpha: false, preserveDrawingBuffer: true }); r.setPixelRatio(1); r.setSize(w, h, false);
  const target = (type = THREE.HalfFloatType) => new THREE.WebGLRenderTarget(w, h, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, type });
  const colour = target(), ids = target(THREE.FloatType) /* half floats round the numbers above 2048: lines between parts got lost in large scenes */, SH = 2048, shade = new THREE.WebGLRenderTarget(SH, SH, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, type: THREE.HalfFloatType }), sun = new THREE.OrthographicCamera(-6.5, 6.5, 6.5, -6.5, 1, 40), sunM = { value: new THREE.Matrix4() }, light = new THREE.Vector3(-0.55, 0.75, 0.5).normalize();
  // Colour in three flat tones, no soft shading: as printed.
  const V = "varying vec3 vN; varying vec3 vW; varying vec3 vO; void main(){ vN = normalize(mat3(modelMatrix)*normal); vec4 p = modelMatrix*vec4(position,1.); vW = p.xyz; vO = position; gl_Position = projectionMatrix*viewMatrix*p; }";
  const flat = (hex, glow) => new THREE.ShaderMaterial({ uniforms: { c: { value: new THREE.Color(hex) }, L: { value: light }, g: { value: glow ? 1 : 0 }, S: { value: shade.texture }, M: sunM }, side: THREE.DoubleSide, vertexShader: V,
    fragmentShader: `varying vec3 vN; varying vec3 vW; uniform vec3 c; uniform vec3 L; uniform float g; uniform sampler2D S; uniform mat4 M;
      void main(){ vec3 n = normalize(vN); float d = dot(n, L); vec4 p = M*vec4(vW + n*.05, 1.); vec3 s = p.xyz/p.w*.5 + .5; float lit = 0.; for (int i = 0; i < 4; i++) { vec2 o = vec2(float(i == 1 || i == 3), float(i > 1))/2048.; float z = texture2D(S, s.xy + o).r; lit += (z < .001 || s.z < z + .0035) ? .25 : 0.; }
      d = min(d, lit > .5 ? 1. : -.02); float t = d > .62 ? 1.1 : d > .3 ? .96 : d > .02 ? .78 : .5; t *= mix(.86, 1.04, smoothstep(0., 5., vW.y)); vec3 k = d > .02 ? c*t*vec3(1.03, 1., .95) : c*t*vec3(.88, .9, 1.18); gl_FragColor = vec4(mix(k, c, g), 1.); }` });
  const idMat = (id, kind) => new THREE.ShaderMaterial({ uniforms: { id: { value: id }, k: { value: kind } }, side: THREE.DoubleSide, vertexShader: V,
    fragmentShader: "varying vec3 vN; uniform float id; uniform float k; void main(){ vec3 n = normalize(vN); gl_FragColor = vec4(id, n.x, n.y + n.z*.61, k); }" });
  const depthMat = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: V, fragmentShader: "void main(){ gl_FragColor = vec4(gl_FragCoord.z, 0., 0., 1.); }" });
  let next = 1;
  // kind: how thick its lines are. 1 a building, 0.45 the small things on it (tiles, stones, bars), 0.2 a character.
  // group: parts of one group have fine lines between them, two groups a thick one. bare: no white line (ground, smoke).
  const groups = new Map([["", 0]]);
  const used = new Map(), number = (g) => { const n = (used.get(g) ?? 0) + 1; used.set(g, n); return 1 + ((n - 1) % 999); }; // counted in each group, or part 1000 would fall into the next group
  const part = (geo, hex, { kind = 1, glow = false, group = "", bare = false } = {}) => { if (!groups.has(group)) groups.set(group, groups.size); const m = new THREE.Mesh(geo, flat(hex, glow)); m.userData = { colour: m.material, depth: glow ? null : depthMat, id: idMat(groups.get(group) * 1000 + number(group), kind + (bare ? 2 : 0)) }; return m; };
  const post = new THREE.ShaderMaterial({ uniforms: { C: { value: colour.texture }, I: { value: ids.texture }, px: { value: new THREE.Vector2(1 / w, 1 / h) }, thick: { value: thick }, thin: { value: thin }, white: { value: white }, clear: { value: 0 }, ink: { value: new THREE.Color(ink) }, paper: { value: new THREE.Color(paper) } },
    vertexShader: "varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }",
    fragmentShader: `varying vec2 u; uniform sampler2D C, I; uniform vec2 px; uniform float thick, thin, white, clear; uniform vec3 ink, paper;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1)))*43758.5); }
    float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
    float kind(float k){ return k > 1.5 ? k - 2. : k; }
    float wide(float k){ return k > .3 ? thick*k : thin; }
    bool other(vec4 a, vec4 b){ return abs(a.x-b.x) > .5 || distance(a.yz, b.yz) > .55; }
    // How thick the line between two parts is, on this side of the edge.
    float lineOf(vec4 me, vec4 o){ float a1 = kind(me.w), b1 = kind(o.w); if (me.x > .5 && o.x > .5 && (a1 < .05 || b1 < .05)) return 0.; // drawn on, no line around it
      bool air = me.x < .5 || o.x < .5, person = (me.x > .5 && a1 < .3) || (o.x > .5 && b1 < .3), apart = floor(me.x/1000.) != floor(o.x/1000.);
      float w = person ? thin : air ? thick*1.2 : apart ? thick*max(max(a1, b1), .8) : wide(min(a1, b1)); if (person && air) w *= 1.35; if (abs(me.x-o.x) < .5) w *= .6; return w; }
    void main(){
      vec4 me = texture2D(I, u); vec3 col = me.x < .5 ? paper : texture2D(C, u).rgb; vec2 q = u/px; float wob = .82 + .36*noise(q/(thick*4.6)); float line = 0.;
      for (int i = 0; i < 20; i++) { float a = 6.2832*float(i)/20.; vec2 d = vec2(cos(a), sin(a));
        for (int j = 1; j <= 5; j++) { float far = float(j)/5.*thick*1.2; vec4 o = texture2D(I, u + d*far*wob*px); float lw = lineOf(me, o); if (lw > 0. && other(me, o) && far <= lw + .01) line = 1.; } }
      // The white line: walk towards the light to the nearest edge. It lies directly against the black, as in a tattoo, and breaks off now and then.
      float hi = 0.; if (line < .5 && me.x > .5 && me.w < 1.5) { vec2 d = normalize(vec2(-.62, .78)); float km = kind(me.w), wd = thick*(km < .3 ? .2 : km > .5 ? .3 : .2); bool want = km > .5 || km < .3 || fract(me.x*.37) > .74;
        for (int j = 1; j <= 26; j++) { float far = float(j)*thick*.1; vec4 o = texture2D(I, u + d*far*px); if (other(me, o)) { float w = lineOf(me, o)*wob; if (w <= 0.) break; float past = far - w; if (want && past <= wd + w*.3) { float along = dot(q, vec2(d.y, -d.x)); hi = step(.52, noise(vec2(along/(thick*9.), me.x*7.3))); } break; } } }
      if (me.x < .5) { float sunD = length((u - vec2(.5, .6))*vec2(px.y/px.x, 1.)); col = mix(col, vec3(.965, .84, .6), (1. - smoothstep(.385, .39, sunD))*.55); float grain = noise(q*3.5/thick)*.05; col -= grain; }
      col = mix(col, vec3(1., .985, .94), hi*white*.95); col = mix(col, ink, line);
      gl_FragColor = vec4(col, me.x < .5 && line < .5 ? 1. - clear : 1.); }` });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), post), flatScene = new THREE.Scene(), flatCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad.frustumCulled = false; flatScene.add(quad);
  const clear = new THREE.Color(0, 0, 0);
  const pass = (scene, cam, which, to) => { scene.traverse((o) => { if (o.userData[which]) o.material = o.userData[which]; }); r.setRenderTarget(to); r.setClearColor(clear, 0); r.clear(); r.render(scene, cam); };
  return { part, set: (k, v) => (post.uniforms[k].value = v), draw(scene, cam) { sun.position.copy(light).multiplyScalar(18); sun.lookAt(0, 1.5, 0); sun.updateMatrixWorld(); sunM.value.multiplyMatrices(sun.projectionMatrix, sun.matrixWorldInverse); pass(scene, sun, "depth", shade); pass(scene, cam, "colour", colour); pass(scene, cam, "id", ids); r.setRenderTarget(null); r.render(flatScene, flatCam); } };
}
