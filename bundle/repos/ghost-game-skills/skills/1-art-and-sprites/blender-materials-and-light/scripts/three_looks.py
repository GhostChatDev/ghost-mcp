#!/usr/bin/env python3
"""One model, three looks, one light: cel shading with 3 tones and an outline, painted, clean low poly. Side by side in one picture.
  python3.13 three_looks.py demo OUT_FOLDER            a small mushroom wanderer in the three looks, with checks
  python3.13 three_looks.py make MODEL.glb OUT.png     the same with your model (looks along +Z in the .glb, colours in "Base Color")
Works without a screen: everything is Cycles on the processor. The light is written down once, in LIGHT, and hangs on the camera.
Needs bpy 5.3.1 in $BLENDER_PATH or ~/.local/share/remi-tools/blender-5.3.1 (SKILL.md says how to get it)."""
import contextlib, math, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.expanduser(os.environ.get("BLENDER_PATH", "~/.local/share/remi-tools/blender-5.3.1")))
try:
    import bpy, bmesh
except ImportError:
    sys.exit("Blender is not here as a Python module, or this is not python3.13. SKILL.md says how to get it.")
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw

# Where the light comes from, seen by the camera: x to the right, y up, z towards the camera. The same for every model of the game.
LIGHT = {"key": Vector((-0.55, 0.65, 0.62)).normalized(), "rim": Vector((0.85, 0.35, -0.35)).normalized()}
VIEW = (28, 14)                                          # the camera: degrees round the model, degrees above it
# A tone is a colour that the base colour is multiplied with. Shadows go cool and stay clear of black, lights go warm.
TONES = {"shadow": (0.36, 0.34, 0.62), "middle": (0.80, 0.78, 0.84), "light": (1.12, 1.06, 0.96)}
STEPS = (0.05, 0.52)                                     # where shadow ends and where light begins (1 = straight into the light)
RIM, LINE, GROUND = (0.75, 0.95, 1.0), "#221b38", "#59627a"
NO_LINE = ("eye", "gleam", "cheek", "mouth")            # materials with these names get no outline


@contextlib.contextmanager
def quiet():
    sys.stdout.flush(); old = os.dup(1); no = os.open(os.devnull, os.O_WRONLY); os.dup2(no, 1)
    try: yield
    finally: sys.stdout.flush(); os.dup2(old, 1); os.close(old); os.close(no)


def linear(text):
    c = np.array([int(text[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


class Net:
    """Shader nodes in one line each: net("Math", a, b, operation="ADD") gives the first output."""
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        if not self.m.node_tree: self.m.use_nodes = True
        self.t = self.m.node_tree; self.t.nodes.clear()
    def __call__(self, kind, *inputs, out=0, **sets):
        n = self.t.nodes.new("ShaderNode" + kind)
        for k, v in sets.items(): setattr(n, k, v)
        for i, v in enumerate(inputs):
            if v is None: continue
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[out] if len(n.outputs) else None
    def math(self, how, *a): return self("Math", *a, operation=how, use_clamp=False)
    def dot(self, a, b): return self("VectorMath", a, tuple(b), operation="DOT_PRODUCT", out="Value")
    def times(self, a, b): return self("VectorMath", a, b, operation="MULTIPLY")
    def pick(self, by, a, b):                            # by 0: a, by 1: b, between: mixed
        n = self.t.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"
        for s, v in ((n.inputs["Factor"], by), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, s)
            else: s.default_value = tuple(v) + (1,) if isinstance(v, (tuple, Vector)) else v
        return n.outputs[2]
    def done(self, shader): self("OutputMaterial", shader); return self.m


def base(old, net):
    """The colour of the old material inside of the new one: a picture or a plain colour. Nothing else is taken over."""
    body = next((n for n in old.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if old and old.node_tree else None
    if not body: return net("RGB")
    s = body.inputs["Base Color"]
    if s.is_linked and s.links[0].from_node.type == "TEX_IMAGE":
        out = net("TexImage"); out.node.image = s.links[0].from_node.image; return out
    out = net("RGB"); out.default_value = s.default_value; return out


def towards(name):                                       # a direction of LIGHT in the room
    return bpy.context.scene.camera.matrix_world.to_3x3() @ LIGHT[name]


def cel(old):
    """Three flat tones. The Raycast node looks from every point to the light: something in between, and the point is in shadow."""
    n = Net("cel"); normal, key = n("NewGeometry", out="Normal"), towards("key")
    lit = n.dot(normal, key)
    free = n.math("SUBTRACT", 1.0, n("Raycast", n.t.nodes[0].outputs["Position"], tuple(key), 10.0, only_local=True))
    lit = n.math("MULTIPLY", lit, free)
    tone = n.pick(n.math("GREATER_THAN", lit, STEPS[0]), TONES["shadow"], TONES["middle"])
    tone = n.pick(n.math("GREATER_THAN", lit, STEPS[1]), tone, TONES["light"])
    edge = n.math("MULTIPLY", n("LayerWeight", 0.5, out="Facing"), n.dot(normal, towards("rim")))
    colour = n.pick(n.math("GREATER_THAN", edge, 0.5), n.times(base(old, n), tone), RIM)
    return n.done(n("Emission", colour, 1.0))


def painted(old):
    """The same light, but the border between the tones is broken by brush marks, the base colour wanders a little, and folds are warm and dark."""
    n = Net("painted"); normal, key = n("NewGeometry", out="Normal"), towards("key"); spot = n("TexCoord", out="Object")
    brush = n("TexNoise", n("Mapping", spot, None, (0.5, 0.3, 0.9), (1.0, 1.0, 0.28)), None, 10.0, 2.0, 0.65)
    lit = n.math("ADD", n.dot(normal, key), n.math("MULTIPLY", n.math("SUBTRACT", brush, 0.5), 1.15))
    lit = n.math("MULTIPLY", lit, n.math("SUBTRACT", 1.0, n.math("MULTIPLY", n("Raycast", n.t.nodes[0].outputs["Position"], tuple(key), 10.0, only_local=True), 0.8)))
    def soft(a, b): return n("MapRange", lit, a, b, 0.0, 1.0)
    tone = n.pick(soft(-0.15, 0.12), TONES["shadow"], TONES["middle"]); tone = n.pick(soft(0.42, 0.62), tone, TONES["light"])
    tone = n.pick(soft(0.88, 1.0), tone, (1.35, 1.25, 1.02))
    wander = n("TexNoise", spot, None, 5.0, 3.0); tint = n.pick(n("MapRange", wander, 0.35, 0.65, 0.0, 1.0), (0.84, 0.92, 1.12), (1.14, 1.02, 0.86))
    fold = n("AmbientOcclusion", None, 0.16, samples=4, out="AO"); fold = n.pick(n("MapRange", fold, 0.25, 0.85, 0.0, 1.0), (0.62, 0.36, 0.42), (1.0, 1.0, 1.0))
    colour = n.times(n.times(n.times(base(old, n), tone), tint), fold)
    edge = n.math("MULTIPLY", n("LayerWeight", 0.5, out="Facing"), n.dot(normal, towards("rim")))
    return n.done(n("Emission", n.pick(n("MapRange", edge, 0.25, 0.75, 0.0, 0.6), colour, RIM), 1.0))


def low_poly(old):
    n = Net("low poly")
    return n.done(n("BsdfDiffuse", base(old, n), 1.0))


def black_line():
    """A second, slightly larger skin that is only seen from inside: what looks out behind the body is the line."""
    n = Net("line"); back = n("NewGeometry", out="Backfacing")
    return n.done(n("MixShader", back, n("Emission", linear(LINE) + (1,), 1.0), n("BsdfTransparent")))


# --- one stage for all looks ---------------------------------------------------------------------------------------------------------
def stage(body, wide, high):
    scene = bpy.context.scene; r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.film_transparent = "CYCLES", wide, high, True
    r.threads_mode, r.threads = "FIXED", 2
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces, scene.cycles.transparent_max_bounces = 24, False, 2, 8
    scene.view_settings.view_transform = "Standard"      # another view would change every colour of the palette
    eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye")); eye.data.type = "ORTHO"; scene.collection.objects.link(eye); scene.camera = eye
    dots = np.array([body.matrix_world @ v.co for v in body.data.vertices]); mid = Vector((dots.min(0) + dots.max(0)) / 2)
    a, b = (math.radians(v) for v in VIEW)
    eye.rotation_euler = (math.pi / 2 - b, 0, a); size = float(np.linalg.norm(dots.max(0) - dots.min(0)))
    eye.location = mid + Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))) * size * 3
    eye.data.clip_end = size * 9; bpy.context.view_layer.update()
    seen = (dots - np.array(eye.location)) @ np.array(eye.matrix_world)[:3, :3]
    eye.data.ortho_scale = max((abs(seen[:, 1]).max() * 2), abs(seen[:, 0]).max() * 2 * high / wide) * 1.12
    return size


def lamps():
    """The same two directions as real light, for materials that need it."""
    scene = bpy.context.scene
    for name, power, colour in (("key", 3.6, (1, 0.95, 0.86)), ("rim", 2.4, RIM)):
        sun = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN")); sun.data.energy, sun.data.color, sun.data.angle = power, colour, 0.02
        sun.rotation_euler = towards(name).to_track_quat("Z", "Y").to_euler(); scene.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("sky")
    if not scene.world.node_tree: scene.world.use_nodes = True
    s = scene.world.node_tree.nodes["Background"].inputs; s[0].default_value, s[1].default_value = (0.45, 0.5, 0.85, 1), 0.75


def one_body():
    bodies = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in bodies: o.select_set(True)
    bpy.context.view_layer.objects.active = bodies[0]
    if len(bodies) > 1: bpy.ops.object.join()
    return bodies[0]


def line_round(body, thick):
    """The outline: a copy of the body, pushed out by `thick` metres and turned inside out. Eyes, mouth and cheeks are drawing: no line."""
    skin = bpy.data.objects.new("line", body.data.copy()); skin.matrix_world = body.matrix_world; bpy.context.scene.collection.objects.link(skin)
    b = bmesh.new(); b.from_mesh(skin.data); names = [m.name.split(".")[0] if m else "" for m in skin.data.materials]
    bmesh.ops.delete(b, geom=[f for f in b.faces if names and names[f.material_index] in NO_LINE], context="FACES")
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=thick * 0.02); b.normal_update()    # a .glb splits its corners: without this the line tears
    for v in b.verts: v.co += v.normal * thick
    bmesh.ops.reverse_faces(b, faces=b.faces)
    for f in b.faces: f.material_index = 0
    b.to_mesh(skin.data); skin.data.materials.clear(); skin.data.materials.append(black_line())
    return skin


def three(out, low=None, cell=(420, 500)):
    """Gives the model one look after the other and puts the pictures side by side. low() builds a version with few faces, if there is one."""
    body = one_body(); size = stage(body, *cell); old = [s.material for s in body.material_slots]; shots = {}
    skin = line_round(body, size * 0.0065)
    for word, look in (("cel, 3 tones", cel), ("painted", painted), ("clean low poly", low_poly)):
        if look is low_poly:
            lamps()
            if low: bpy.data.objects.remove(body); bpy.data.objects.remove(skin); low(); body = one_body(); old = [s.material for s in body.material_slots]
            body.data.shade_flat()
        elif look is painted: skin.hide_render = True
        for slot, m in zip(body.material_slots, old): slot.material = look(m)
        bpy.context.scene.render.filepath = out
        with quiet(): bpy.ops.render.render(write_still=True)
        shots[word] = Image.open(out).convert("RGBA").copy()
    sheet = Image.new("RGB", (cell[0] * 3, cell[1]), GROUND); pen = ImageDraw.Draw(sheet)
    for i, (word, shot) in enumerate(shots.items()): sheet.paste(shot, (i * cell[0], 0), shot); pen.text((i * cell[0] + 12, 10), word, fill="#dfe5f0")
    sheet.save(out)
    return shots


def check(shots, colours):
    """Cel: nearly every solid pixel is one of the tones that we wrote down. All looks: light from the same side."""
    bad = []; px = np.array(shots["cel, 3 tones"]).astype(float) / 255; deep = px[..., 3] > 0.99
    for way in (0, 1):                                   # only pixels that lie quietly inside of a surface, not the soft ones on an edge
        for step in (1, -1): deep &= np.abs(px - np.roll(px, step, way)).max(-1) < 0.04
    solid = px[deep][:, :3]
    srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - 0.055)
    want = [np.clip(np.array(c) * t, 0, 1) for c in colours for t in TONES.values()] + [np.array(RIM), np.array(linear(LINE))]
    near = np.min([np.abs(solid - srgb(np.array(w))).max(1) for w in want], axis=0)
    share = float((near < 0.02).mean())
    if share < 0.95: bad.append(f"only {share:.0%} of the cel picture are the tones of the list")
    for word, shot in shots.items():
        a = np.array(shot).astype(float); on = a[..., 3] > 250; bright = a[..., :3].mean(-1); x = np.arange(a.shape[1])[None].repeat(a.shape[0], 0)
        mid = np.median(x[on]); left, right = bright[on & (x < mid)].mean(), bright[on & (x >= mid)].mean()
        if left <= right: bad.append(f"{word}: the left side should be lighter, {left:.0f} to {right:.0f}")
        print(f"     {word}: left side {left:.0f}, right side {right:.0f} of 255")
    print(f"{'BAD ' if bad else 'OK  '} {share:.0%} of the cel picture are the {len(want)} tones that were written down")
    for b in bad: print("     " + b)
    return not bad


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if len(sys.argv) == 3 and sys.argv[1] == "demo":
        from mushroom import build
        os.makedirs(sys.argv[2], exist_ok=True); colours = build(linear)
        sys.exit(0 if check(three(os.path.abspath(os.path.join(sys.argv[2], "looks.png")), low=lambda: build(linear, True)), colours) else 1)
    if len(sys.argv) == 4 and sys.argv[1] == "make":
        open(sys.argv[2], "rb").close()                        # not there: say so, before Blender does
        with quiet(): bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[2]))
        three(os.path.abspath(sys.argv[3])); print(f"OK   {sys.argv[3]}: three looks side by side, now judge by eye"); sys.exit(0)
    sys.exit(__doc__)
