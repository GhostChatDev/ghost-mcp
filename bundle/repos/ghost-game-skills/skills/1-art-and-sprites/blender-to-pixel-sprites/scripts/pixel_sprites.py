#!/usr/bin/env python3
"""From a 3D body to a pixel sprite sheet: flat camera, 3 flat tones, one palette, small picture, lines, sheet and JSON.
  python3.13 pixel_sprites.py demo OUT_FOLDER                    a fox runner, one move of 8 frames: fox.png, fox.json, fox_big.png, run.gif
  python3.13 pixel_sprites.py make MODEL.glb MOVE OUT/hero.png   your model and one of its moves. Extra words, any order:
      tall=56      height of the body in pixels        frames=8          how many, evenly over the move
      colours=20   size of the palette                 at=0,6,10,13,17   or exactly these frames of the move (60 in a second)
      way=0.7      metres of one walk or run cycle: gives pixels_per_cycle
      turn=-66     where the camera stands: 0 in front, -90 at its right side        mark=3   places in the clip that hit, from 0
The JSON is the one of the skill sprite-sheet-packer: frames with x y w h, the feet px py, ms and ticks, and clips by name.
Needs bpy 5.3.1 in $BLENDER_PATH or ~/.local/share/remi-tools/blender-5.3.1 (see SKILL.md)."""
import contextlib, json, math, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.expanduser(os.environ.get("BLENDER_PATH", "~/.local/share/remi-tools/blender-5.3.1")))
try:
    import bpy
except ImportError:
    sys.exit("Blender is not here as a Python module, or this is not python3.13. SKILL.md says how to get it.")
import numpy as np
from mathutils import Vector
from PIL import Image

LIGHT = Vector((-0.12, 0.86, 0.5)).normalized()                  # seen by the camera: from above, hardly from a side, so a mirrored sprite stays right
TONES = ((0.05, (0.42, 0.38, 0.62)), (0.62, (0.86, 0.84, 0.9)), (9, (1.14, 1.08, 0.98)))      # up to this much light: colour times this
FINE = 4                                                          # each finished pixel is chosen out of FINE x FINE small ones


@contextlib.contextmanager
def quiet():
    sys.stdout.flush(); old = os.dup(1); no = os.open(os.devnull, os.O_WRONLY); os.dup2(no, 1)
    try: yield
    finally: sys.stdout.flush(); os.dup2(old, 1); os.close(old); os.close(no)


# --- in Blender ----------------------------------------------------------------------------------------------------------------------
def nodes(name):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    t = m.node_tree; t.nodes.clear()
    def add(kind, *inputs, out=0, **sets):
        n = t.nodes.new("ShaderNode" + kind)
        for k, v in sets.items(): setattr(n, k, v)
        for i, v in enumerate(inputs):
            if isinstance(v, bpy.types.NodeSocket): t.links.new(v, n.inputs[i])
            elif v is not None: n.inputs[i].default_value = v
        return n.outputs[out] if len(n.outputs) else m
    return add


def flat(old):
    """Three tones without a soft border. Takes the plain colour or the colour picture of the old material."""
    add = nodes("flat"); body = next((n for n in old.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if old and old.node_tree else None
    colour = add("RGB")
    if body:
        s = body.inputs["Base Color"]
        if s.is_linked and s.links[0].from_node.type == "TEX_IMAGE": colour = add("TexImage"); colour.node.image = s.links[0].from_node.image
        else: colour.default_value = s.default_value
    way = bpy.context.scene.camera.matrix_world.to_3x3() @ LIGHT
    lit = add("VectorMath", add("NewGeometry", out="Normal"), tuple(way), operation="DOT_PRODUCT", out="Value"); tone = TONES[0][1]
    for (end, _), (_, much) in zip(TONES, TONES[1:]):
        over = add("Math", lit, end, operation="GREATER_THAN"); n = add("Mix", data_type="VECTOR").node
        over.id_data.links.new(over, n.inputs["Factor"])
        if isinstance(tone, tuple): n.inputs[4].default_value = tone
        else: over.id_data.links.new(tone, n.inputs[4])
        n.inputs[5].default_value = much; tone = n.outputs[1]
    return add("OutputMaterial", add("Emission", add("VectorMath", colour, tone, operation="MULTIPLY"), 1.0))


FLAT = {}
def make_flat():
    """Every material on the stage is exchanged for its flat one; each is made once."""
    for o in bpy.context.scene.objects:
        for s in o.material_slots if o.type == "MESH" else ():
            if s.material and not s.material.name.startswith("flat"):
                if s.material.name not in FLAT: FLAT[s.material.name] = flat(s.material)
                s.material = FLAT[s.material.name]


def camera(turn, tilt=5):
    scene = bpy.context.scene; r = scene.render
    r.engine, r.film_transparent, r.use_persistent_data, r.threads_mode, r.threads, r.dither_intensity = "CYCLES", True, False, "FIXED", 2, 0
    r.image_settings.color_mode, r.image_settings.color_depth = "RGBA", "16"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces, scene.cycles.pixel_filter_type = 1, False, 0, "BOX"   # one ray: no soft pixels
    scene.view_settings.view_transform = "Standard"
    eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye")); eye.data.type = "ORTHO"; scene.collection.objects.link(eye); scene.camera = eye
    a, b = math.radians(turn), math.radians(tilt); eye.rotation_euler = (math.pi / 2 - b, 0, a); bpy.context.view_layer.update(); return eye


def corners(eye):
    """All corners as they stand now, in the way of the camera: right, up, towards it."""
    graph, out = bpy.context.evaluated_depsgraph_get(), []
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and not o.hide_render:
            e = o.evaluated_get(graph); m = e.to_mesh(); p = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", p)
            w = np.array(e.matrix_world); out.append(p.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]); e.to_mesh_clear()
    return np.concatenate(out) @ np.array(eye.matrix_world.to_3x3())


def shoot(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False); img.colorspace_settings.name = "Non-Color"; w, h = img.size
    p = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(p); bpy.data.images.remove(img); os.remove(path)
    return p.reshape(h, w, 4)[::-1]


def bake(eye, show, many, tall, out):
    """show(i) puts frame i on the stage. Gives the raw pictures (colour and distance), the cell and the place of the feet in it."""
    boxes = []
    for i in range(many): show(i); c = corners(eye); boxes.append((c.min(0), c.max(0)))
    low, high = np.min([b[0] for b in boxes], 0), np.max([b[1] for b in boxes], 0)
    unit = tall / float(np.median([b[1][1] - max(b[0][1], 0) for b in boxes]))                         # pixels in a metre: the middle one of all heights
    left, right, up, down = (math.ceil(v * unit) + 3 for v in (-low[0], high[0], high[1], -low[1])); w, h = left + right, up + down
    r = bpy.context.scene.render; r.resolution_x, r.resolution_y = w * FINE, h * FINE; eye.data.ortho_scale = max(w, h) / unit
    eye.location = eye.matrix_world.to_3x3() @ Vector(((right - left) / 2 / unit, (up - down) / 2 / unit, float(high[2]) + 1)); deep = float(high[2] - low[2]) + 2
    eye.data.clip_start, eye.data.clip_end = 0.01, deep + 1
    add = nodes("distance"); far = add("OutputMaterial", add("Emission", add("Math", add("CameraData", out="View Z Depth"), 1 / deep, operation="MULTIPLY"), 1.0))
    raw, layer = [], bpy.context.view_layer
    for i in range(many):
        show(i)
        make_flat()
        layer.material_override = None; colour = shoot(out + ".tmp.png"); layer.material_override = far; z = shoot(out + ".tmp.png"); layer.material_override = None
        z = z[..., 0]; raw.append((colour, np.where(z <= 0.04045, z / 12.92, ((z + 0.055) / 1.055) ** 2.4) * deep))
    return raw, (w, h), (left, up), unit


# --- from many small pixels to few good ones --------------------------------------------------------------------------------------------
def oklab(c):
    c = np.where(c <= 0.04045, c / 12.92, ((np.maximum(c, 0) + 0.055) / 1.055) ** 2.4)
    m = np.cbrt(c @ np.array([[0.4122, 0.2119, 0.0883], [0.5363, 0.6807, 0.2817], [0.0515, 0.1074, 0.63]]))
    return m @ np.array([[0.2105, 1.978, 0.0259], [0.7936, -2.4286, 0.7828], [-0.0041, 0.4506, -0.8087]])


def palette_of(raw, many):
    """One palette for the whole sheet, or the colours flicker from frame to frame. Colours that look alike are joined, the more common one leads."""
    solid = np.concatenate([(c[..., :3][c[..., 3] > 0.5] * 255 + 0.5).astype(int) for c, _ in raw]); seen, count = np.unique(solid // 4 * 4 + 2, axis=0, return_counts=True)
    order = np.argsort(-count); seen, count = seen[order][:1500].astype(float), count[order][:1500].astype(float); lab = oklab(seen / 255)
    keep = [0]; near = np.linalg.norm(lab - lab[0], axis=1)
    while len(keep) < min(many, len(seen)) and near.max() > 0.035:                                          # next: what is far from all so far and not rare
        k = int(np.argmax(near * count ** 0.22)); keep.append(k); near = np.minimum(near, np.linalg.norm(lab - lab[k], axis=1))
    who = np.linalg.norm(lab[:, None] - lab[keep][None], axis=2).argmin(1)
    return np.array([np.average(seen[who == i], axis=0, weights=count[who == i]) for i in range(len(keep))]).round(), np.array([count[who == i].sum() for i in range(len(keep))]) / count.sum()


def small(colour, z, palette, share, reach):
    """One small picture as numbers of the palette, -1 is empty. reach: metres that something must stand in front to get a line."""
    h, w = colour.shape[0] // FINE, colour.shape[1] // FINE; lab, there = oklab(palette / 255), colour[..., 3] > 0.5
    who = np.linalg.norm(oklab(colour[..., :3])[:, :, None] - lab[None, None], axis=3).argmin(2); vote = np.zeros((h, w, len(palette)))
    for y in range(FINE):
        for x in range(FINE): np.add.at(vote, (*np.mgrid[:h, :w], who[y::FINE, x::FINE]), there[y::FINE, x::FINE])
    full = vote.sum(2) >= FINE * FINE * 0.4; rare = share < 0.012; vote *= np.where(rare, 2.2, 1.0)          # eyes and buckles speak louder, or they vanish
    pic = np.where(full, vote.argmax(2), -1)
    total = lambda a: a.reshape(h, FINE, w, FINE).sum((1, 3)); far = np.where(full, total(z * there) / np.maximum(total(there), 1), 99)       # how far away
    def shade(i):                                                                                           # the colour of the palette that is its shadow: darker, of the same kind
        below = [j for j in range(len(palette)) if 0.06 < lab[i, 0] - lab[j, 0] < 0.3]
        return min(below, key=lambda j: np.linalg.norm((lab[i] - lab[j])[1:]) + 0.3 * abs(lab[i, 0] - lab[j, 0] - 0.14), default=i)
    darker = [shade(i) for i in range(len(palette))]
    line = np.zeros((h, w), bool)
    for way, step in ((0, 1), (0, -1), (1, 1), (1, -1)): line |= full & (np.roll(full, step, way)) & (far - np.roll(far, step, way) > reach)
    out = np.where(line & ~rare[pic], np.array(darker)[pic], pic)                                         # an arm in front of the body: the body gets the line
    for y, x in zip(*np.nonzero(full)):                                                                     # lonely pixels take the colour that is most common round them
        round_ = out[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2].ravel()
        if not rare[out[y, x]] and (round_ == out[y, x]).sum() == 1: around = round_[(round_ >= 0)]; out[y, x] = np.bincount(around).argmax()
    return out


def paint(pic, palette, edge):
    h, w = pic.shape; out = np.zeros((h, w, 4), np.uint8); full = pic >= 0; out[full, :3] = palette[pic[full]]; out[full, 3] = 255
    p = np.pad(full, 1); rim = ~full & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]); out[rim] = (*edge, 255)
    return out


def sprites(out, clip, show, eye, ticks, tall, colours, loop, hit=(), per_cycle=None):
    os.makedirs(os.path.dirname(out), exist_ok=True); many = len(ticks)
    with quiet(): raw, (w, h), feet, unit = bake(eye, show, many, tall, out)
    palette, share = palette_of(raw, colours - 1); dark = palette[palette.sum(1).argmin()]; edge = tuple(int(v) for v in dark * 0.55 + np.array([10, 4, 16]))
    pics = [paint(small(c, z, palette, share, 0.075 * tall / unit), palette, edge) for c, z in raw]; name = os.path.basename(out)[:-4]
    Image.fromarray(np.concatenate(pics, 1)).save(out)
    note = {"image": name + ".png", "size": [w, h], "frames": [{"x": i * w, "y": 0, "w": w, "h": h, "px": feet[0], "py": feet[1], "ms": round(t * 1000 / 60, 1), "ticks": t, "name": f"{clip}_{i:02d}"} for i, t in enumerate(ticks)],
            "clips": {clip: {"frames": list(range(many)), "loop": loop, "hit": list(hit)}}, "pixels_per_metre": round(unit, 2), "palette": ["#%02x%02x%02x" % tuple(int(v) for v in p) for p in palette]}
    if per_cycle: note["pixels_per_cycle"] = round(per_cycle * unit, 1)
    json.dump(note, open(out[:-4] + ".json", "w"), indent=1); look(out[:-4] + ".json", per_cycle)
    return check(out[:-4] + ".json", colours, loop)


def cut(path):
    note = json.load(open(path)); sheet = np.array(Image.open(os.path.join(os.path.dirname(path), note["image"])).convert("RGBA"))
    return note, [sheet[f["y"]:f["y"] + f["h"], f["x"]:f["x"] + f["w"]] for f in note["frames"]]


def look(path, per_cycle):
    """<sheet>_big.png: every frame 4 times larger. <clip>.gif: in the time of the game, with a floor that runs along."""
    note, pics = cut(path); clip = next(iter(note["clips"])); w, h = note["size"]; ground = note["frames"][0]["py"]; run, done, films = note.get("pixels_per_cycle", 0), 0, []
    for p, f in zip(pics, note["frames"]):
        back = Image.new("RGB", (w, h), "#4b5d78"); a = np.array(back); a[ground:] = (46, 52, 70)
        for x in range(w): a[ground:ground + 2, x] = (92, 110, 128) if (x + int(done)) % 16 < 8 else (70, 84, 104)
        done += run * f["ticks"] / sum(g["ticks"] for g in note["frames"]); back = Image.fromarray(a); back.paste(Image.fromarray(p), (0, 0), Image.fromarray(p)); films.append(back.resize((w * 4, h * 4), 0))
    big = Image.new("RGB", (w * 4 * min(4, len(films)), h * 4 * math.ceil(len(films) / 4)))
    for i, f in enumerate(films): big.paste(f, (i % 4 * w * 4, i // 4 * h * 4))
    here = os.path.dirname(path); big.save(path.removesuffix(".json") + "_big.png"); films[0].save(os.path.join(here, clip + ".gif"), save_all=True, append_images=films[1:], duration=[round(f["ms"]) for f in note["frames"]], loop=0)


def check(path, colours, loop):
    note, pics = cut(path); bad = []; every = np.concatenate([p.reshape(-1, 4) for p in pics]); solid = every[every[:, 3] > 0]; used = len(np.unique(solid[:, :3], axis=0)); feet = note["frames"][0]["py"]
    if used > colours: bad.append(f"{used} colours, only {colours} allowed")
    if set(np.unique(every[:, 3])) - {0, 255}: bad.append("there are half see-through pixels")
    lows = [np.nonzero(p[..., 3].any(1))[0].max() + 1 for p in pics]
    if not -1 <= max(lows) - feet <= 5: bad.append(f"the lowest pixel is in row {max(lows)}, the feet are said to be at {feet}")
    if any(p[[0, -1]].any() or p[:, [0, -1]].any() for p in pics): bad.append("a frame touches the edge of its cell")
    step = [(a != b).any(2).sum() / max(1, (a[..., 3] > 0).sum()) for a, b in zip(pics, pics[1:] + pics[:1])][:None if loop else -1]
    if min(step) < 0.02: bad.append("two frames in a row are nearly the same picture")
    if loop and step[-1] > 1.7 * np.mean(step[:-1]): bad.append("the way from the last frame to the first is a jump")
    tall = [int(p[..., 3].any(1).sum()) for p in pics]
    print(f"{'BAD ' if bad else 'OK  '} {os.path.basename(path)}: {len(pics)} frames of {note['size'][0]} x {note['size'][1]}, body {min(tall)} to {max(tall)} px high, {used} colours, feet at {feet}, {sum(f['ticks'] for f in note['frames'])} ticks")
    for b in bad: print("     " + b)
    return not bad


def plain(kind, err, trace):
    """A wrong file, word or number gives one clear line. To see the place in the code: python3 -X dev scripts/..."""
    if sys.flags.dev_mode or not issubclass(kind, (OSError, ValueError, KeyError, TypeError, RuntimeError)): return sys.__excepthook__(kind, err, trace)
    what = f"{err.filename}: {err.strerror}" if getattr(err, "strerror", None) else f"{err} is missing in the file" if kind is KeyError else ("broken JSON file, " if "JSON" in kind.__name__ else "") + str(err).strip()
    print(f"This does not work: {what}\n  you asked for: {' '.join(sys.argv[1:])}", file=sys.stderr)


if __name__ == "__main__":
    sys.excepthook = plain
    word = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a); rest = [a for a in sys.argv[1:] if "=" not in a]; bpy.ops.wm.read_factory_settings(use_empty=True)
    if len(rest) == 2 and rest[0] == "demo":
        import fox; eye = camera(-74)
        sys.exit(0 if sprites(os.path.abspath(os.path.join(rest[1], "fox.png")), "run", lambda i: fox.stand(i / 8), eye, [4] * 8, 56, 20, True, per_cycle=fox.STRIDE) else 1)
    if len(rest) != 4 or rest[0] != "make": sys.exit(__doc__)
    scene = bpy.context.scene; scene.render.fps = 60; open(rest[1], "rb").close()       # not there: say so, before Blender does
    with quiet(): bpy.ops.import_scene.gltf(filepath=os.path.abspath(rest[1]), disable_bone_shape=True)
    rig = next((o for o in scene.objects if o.animation_data), None); moves = {a.name: a for a in bpy.data.actions}
    name = next((n for n in moves if n.removesuffix("-loop") == rest[2].removesuffix("-loop")), None)
    if not rig or not name: sys.exit(f"There is no move {rest[2]}. There is: {', '.join(moves) or 'none'}")
    for t in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(t)
    rig.animation_data.action = moves[name]; rig.animation_data.action_slot = moves[name].slots[0]
    end, loop, many = moves[name].frame_range[1], name.endswith("-loop"), int(word.get("frames", 8))
    at = [float(v) for v in word["at"].split(",")] if "at" in word else [end * i / (many if loop else many - 1) for i in range(many)]
    whole = [round(v) for v in at + [end]]; ticks = [max(1, b - a) for a, b in zip(whole, whole[1:])]            # whole ticks that add up to the length of the move
    good = sprites(os.path.abspath(rest[3]), name.removesuffix("-loop"), lambda i: scene.frame_set(int(at[i]), subframe=at[i] % 1), camera(float(word.get("turn", -66))), ticks,
                   int(word.get("tall", 56)), int(word.get("colours", 20)), loop, [int(v) for v in word["mark"].split(",")] if "mark" in word else [], float(word.get("way", 0)))
    sys.exit(0 if good else 1)
