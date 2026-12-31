"""Arcade heroes: clay by formula -> light -> pixels by a rule -> the face by hand.

  python3.13 arcade.py steps  FIGURE.py OUT              one picture with every step beside the other
  python3.13 arcade.py make   FIGURE.py OUT [view=front] [palette=night] [pose=stand] [high=226] [upto=coat]
  python3.13 arcade.py sheet  FIGURE.py OUT              front, side, back and all palettes

FIGURE.py says STEPS, PALETTES, GAIN, POSES, FRAME, face(); see wanderer.py. Sizes are metres, z is up, the figure looks to -y."""
import importlib.util, math, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(1, os.environ.get("BLENDER_PATH") or os.path.expanduser("~/.local/share/remi-tools/blender-5.3.1"))
import numpy as np
from clay import ball, bone, box, carve, common, grid, lock, melt, skin, way  # noqa: F401 (figures take them from here)

A = np.array
VIEWS = {"front": (-0.34, -0.94, 0.05), "side": (-0.96, -0.28, 0.05), "back": (0.34, 0.94, 0.05), "other": (0.60, -0.80, 0.05)}


def unit(v):
    v = A(v, float)
    return v / np.linalg.norm(v)


# --- what makes a smooth form look like cloth -------------------------------------------------------------------------------------

def noise(q, f, seed=0):
    """Small uneven waves, about f per 2 pi metres: cloth is never flat."""
    r, out = np.random.default_rng(seed), 0
    for i in range(5):
        k = unit(r.normal(size=3)) * f * (0.7 + 0.25 * i)
        out = out + np.sin(q @ k + r.uniform(0, 6.28)) / (1 + 0.3 * i)
    return out / 3


def ridges(q, at, axis, wide, deep, many, seed=0, twist=1.0):
    """Gathered cloth round a joint: rings that wander. Take it away from a distance (d - ridges(...))."""
    axis = unit(axis)
    d = q - A(at)
    z, side = d @ axis, unit(np.cross(axis, [0.3, 1, 0.2]))
    a = np.arctan2(d @ np.cross(axis, side), d @ side)
    r = np.sin(z * many * 6.28 / wide * 0.5 + twist * 2.0 * np.sin(a + seed) + 1.1 * np.sin(2 * a + seed * 1.7))
    return deep * np.exp(-(z / wide) ** 2) * np.maximum(r, -0.45)


def shell(d, thick):
    """Only the skin of a form: plates, belts, coats."""
    return np.abs(d) - thick


def smooth(spots, faces, times):
    f = A(faces)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 3]], f[:, [3, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    n = np.bincount(e[:, 0], minlength=len(spots))[:, None]
    for _ in range(times):
        spots = spots * 0.5 + 0.5 * np.stack([np.bincount(e[:, 0], spots[e[:, 1], i], len(spots)) for i in range(3)], 1) / np.maximum(n, 1)
    return spots


class Model:
    """A list of parts: name, points, faces, material. Names that begin with `hard` get sharp edges."""
    def __init__(self):
        self.parts = []

    def add(self, name, low, high, form, mat, step=0.0045, times=3):
        """form(q) is the distance to the part; low and high are the box it is looked for in. A smaller step is finer and slower."""
        axes, q = grid(low, high, step)
        d = form(q)
        if not (d < 0).any():
            raise SystemExit(f"{name}: nothing of it lies in its box {np.round(low, 2)} to {np.round(high, 2)}")
        p, f = skin(d, axes)
        self.parts.append([name, smooth(p, f, times), f, mat])

    def raw(self, name, points, faces, mat):
        self.parts.append([name, A(points), faces, mat])


# --- light: Blender tells for every ray which part, which way, how far, how lit ------------------------------------------------------

def shoot(model, look, at, tall, w, h, fine=4, key=(-0.55, 0.75, 0.62), rim=(0.9, 0.35, -0.55)):
    """key: the sun (right, up, to us) with its shadows. rim: a second light from behind on the other side."""
    import bpy
    from mathutils import Matrix, Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device, c.use_denoising, c.max_bounces, c.use_adaptive_sampling = "CPU", False, 0, False
    c.pixel_filter_type, c.filter_width = "BOX", 0.01
    s.render.resolution_x, s.render.resolution_y, s.render.film_transparent = w * fine, h * fine, True
    s.view_settings.view_transform = "Raw"
    i = s.render.image_settings
    i.file_format, i.color_mode, i.color_depth = "OPEN_EXR", "RGBA", "32"
    mats, things = sorted({p[3] for p in model.parts}), []
    for n, (name, p, f, mat) in enumerate(model.parts):
        m = bpy.data.meshes.new(name)
        m.from_pydata(p.tolist(), [], [tuple(int(k) for k in q) for q in f])
        m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
        if mat.startswith("steel") or name.startswith("hard"):
            m.set_sharp_from_angle(angle=math.radians(28))
        o = bpy.data.objects.new(name, m)
        s.collection.objects.link(o)
        m.materials.append(None)
        things.append((o, mats.index(mat), n))
    look = Vector(look).normalized()
    eye = bpy.data.objects.new("eye", bpy.data.cameras.new("eye"))
    s.collection.objects.link(eye)
    eye.data.type, eye.data.ortho_scale = "ORTHO", tall * max(w / h, 1.0)
    eye.matrix_world = Matrix.Translation(Vector(at) + look * 6) @ look.to_track_quat("Z", "Y").to_matrix().to_4x4()
    s.camera = eye
    turn = eye.matrix_world.to_3x3()
    right, up, ahead = A(turn @ Vector((1, 0, 0))), A(turn @ Vector((0, 1, 0))), A(look)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.collection.objects.link(sun)
    sun.data.energy, sun.data.angle = math.pi, 0.05

    def lamp(v):
        sun.matrix_world = Vector(unit(v[0] * right + v[1] * up + v[2] * ahead)).to_track_quat("Z", "Y").to_matrix().to_4x4()

    def glow(name, wire):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        t = m.node_tree
        t.nodes.clear()
        e, o = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
        t.links.new(e.outputs[0], o.inputs["Surface"])
        wire(t, e)
        return m

    def geometry(what):
        return glow(what, lambda t, e: t.links.new(t.nodes.new("ShaderNodeNewGeometry").outputs[what], e.inputs[0]))

    def openness(t, e):
        a = t.nodes.new("ShaderNodeAmbientOcclusion")
        a.inputs["Distance"].default_value, a.samples = 0.16, 8
        t.links.new(a.outputs["AO"], e.inputs[0])
    white = bpy.data.materials.new("white")
    white.use_nodes = True
    t = white.node_tree
    t.nodes.clear()
    d, o = t.nodes.new("ShaderNodeBsdfDiffuse"), t.nodes.new("ShaderNodeOutputMaterial")
    d.inputs[0].default_value = (1, 1, 1, 1)
    t.links.new(d.outputs[0], o.inputs["Surface"])
    out = {}
    with tempfile.TemporaryDirectory() as desk:
        def take(what, choose, samples=1):
            for o, m, n in things:
                o.data.materials[0] = choose(m, n)
            c.samples, s.render.filepath = samples, os.path.join(desk, what + ".exr")
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(s.render.filepath, check_existing=False)
            a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
            im.pixels.foreach_get(a)
            out[what] = a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
            bpy.data.images.remove(im)
        take("id", lambda m, n: glow(f"id{n}", lambda t, e: setattr(e.inputs[0], "default_value", ((m + 1) / 64, (n + 1) / 256, 0, 1))))
        normal, place, ao = geometry("Normal"), geometry("Position"), glow("ao", openness)
        take("normal", lambda m, n: normal)
        take("place", lambda m, n: place)
        lamp(key)
        take("key", lambda m, n: white, 2)
        lamp(rim)
        take("rim", lambda m, n: white)
        take("ao", lambda m, n: ao, 4)
    seen = out["id"][..., 3] > 0.5
    return dict(seen=seen, mat=np.where(seen, np.rint(out["id"][..., 0] * 64).astype(int) - 1, -1), piece=np.where(seen, np.rint(out["id"][..., 1] * 256).astype(int) - 1, -1),
                n=out["normal"][..., :3], far=np.where(seen, -(out["place"][..., :3] @ ahead), 1e3), key=out["key"][..., 0], rim=out["rim"][..., 0], ao=out["ao"][..., 0],
                names=mats, right=right, up=up, look=ahead, at=A(at), tall=tall, w=w, h=h, fine=fine)


def project(g, p):
    """Where a point of the figure lies in the picture, in pixels."""
    d, k = A(p) - g["at"], g["h"] / g["tall"]
    return g["w"] / 2 + (d @ g["right"]) * k, g["h"] / 2 - (d @ g["up"]) * k


# --- pixels by a rule ---------------------------------------------------------------------------------------------------------------

def hexs(c):
    return A([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)


def pixels(g, ramps, line="#0b0a10", gain=None):
    """Every pixel belongs to ONE part (most rays win), takes ONE tone of that part's ramp, and dark lines go where one part lies before another."""
    f, h, w = g["fine"], g["h"], g["w"]
    blocks = lambda a: a.reshape(h, f, w, f).swapaxes(1, 2).reshape(h, w, -1)
    piece, mat, far = blocks(g["piece"]), blocks(g["mat"]), blocks(g["far"])
    full, who = (piece >= 0).sum(-1) * 2 >= f * f, np.full((h, w), -1)
    for y, x in zip(*np.nonzero(full)):
        v = piece[y, x]
        who[y, x] = np.bincount(v[v >= 0]).argmax()
    mine = (piece == who[..., None]) & full[..., None]
    count = np.maximum(mine.sum(-1), 1)
    mean = lambda a: np.where(mine, blocks(a), 0).sum(-1) / count
    m = np.where(full, np.where(mine, mat, -1).max(-1), -1)
    key, rim, ao = mean(g["key"]), mean(g["rim"]), mean(g["ao"])
    depth = np.where(full, mean(np.where(g["seen"], g["far"], 0)), 1e3)
    nx, ny, nz = mean(g["n"] @ g["right"]), mean(g["n"] @ g["up"]), mean(g["n"] @ g["look"])
    val = np.clip(0.16 + 0.78 * np.clip(key, 0, 1) ** 0.85, 0, 1) * np.clip(0.30 + 0.85 * ao, 0, 1.05) + 0.05 * ny
    out, tone = np.zeros((h, w, 4), np.uint8), np.zeros((h, w), int)
    for i, name in enumerate(g["names"]):
        n, v = len(ramps[name]), val
        if name.startswith("steel"):    # steel mirrors: bands that follow the bend, not the light
            v = np.clip(0.12 + 0.55 * key ** 0.7 + 0.55 * np.clip(np.sin(ny * 5.2 + nx * 3.0 + 0.6), 0, 1) ** 2.0 + 0.25 * ny, 0, 1) * np.clip(0.4 + 0.7 * ao, 0, 1)
        if name.startswith("leather"):  # leather shines only where the light hits straight
            v = v + 0.35 * np.clip(key, 0, 1) ** 6
        t = np.clip(((v + (gain or {}).get(name, 0)) * n).astype(int), 0, n - 1)
        t = np.where((rim > 0.45) & (key < 0.35) & (nz < 0.62), np.maximum(t, n - 3), t)   # the light edge on the dark side
        tone = np.where(m == i, t, tone)
    for _ in range(2):                  # no lonely pixels
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                if full[y, x]:
                    same = [tone[y + a, x + b] for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)) if who[y + a, x + b] == who[y, x]]
                    if len(same) >= 3 and all(q != tone[y, x] for q in same):
                        tone[y, x] = np.bincount(same).argmax()
    for i, name in enumerate(g["names"]):
        on = m == i
        out[on, :3], out[on, 3] = A([hexs(c) for c in ramps[name]])[tone[on]], 255
    ink, k, edge = hexs(line), g["tall"] / h, np.zeros((h, w), bool)
    for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        o, df = np.roll(np.roll(who, -a, 0), -b, 1), np.roll(np.roll(depth, -a, 0), -b, 1)
        lean = k * 1.7 / np.maximum(nz, 0.25)
        edge |= full & (o >= 0) & (o != who) & (depth - df > 0.012 + lean) | full & (o == who) & (depth - df > 0.030 + 2.2 * lean)
    out[edge, :3] = ink * 0.75 + out[edge, :3] * 0.12
    ring = np.zeros_like(full)          # one dark pixel all round, outside
    ring[1:] |= full[:-1]; ring[:-1] |= full[1:]; ring[:, 1:] |= full[:, :-1]; ring[:, :-1] |= full[:, 1:]
    out[ring & ~full] = (*ink, 255)
    return out


def stamp(im, rows, at, colours):
    """Rows of letters set over the picture, one letter = one pixel, '.' leaves it as it is. For faces and knuckles."""
    x0, y0 = int(round(at[0])), int(round(at[1]))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in colours and 0 <= y0 + y < im.shape[0] and 0 <= x0 + x < im.shape[1]:
                im[y0 + y, x0 + x] = (*hexs(colours[ch]).astype(int), 255)


# --- the three commands -------------------------------------------------------------------------------------------------------------

def load(path):
    sys.path.insert(1, os.path.dirname(os.path.abspath(path)))
    spec = importlib.util.spec_from_file_location("figure", path)
    fig = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fig)
    return fig


def build(fig, upto=None, pose="stand"):
    """Runs the steps in order. The bare body is shown only while the figure is not finished."""
    names = [n for n, _ in fig.STEPS]
    if upto and upto not in names:
        raise SystemExit(f"upto= takes one of: {', '.join(names)}")
    if pose not in fig.POSES:
        raise SystemExit(f"pose= takes one of: {', '.join(fig.POSES)}")
    fig.pose(pose)
    last, model = names.index(upto) if upto else len(names) - 1, Model()
    for i, (name, step) in enumerate(fig.STEPS[:last + 1]):
        if name != "body" or last < len(names) - 1:
            step(model)
    return model


def picture(fig, model, view="front", palettes=("night",), high=226, finished=True, fine=4):
    look, (at, tall) = VIEWS[view], fig.FRAME
    g = shoot(model, look, at, tall, int(high * fig.WIDE), high, fine)
    out = []
    for p in palettes:
        im = pixels(g, {"clay": ["#3c3a3e", "#5e5a5c", "#857f7e", "#aaa39f", "#cbc4bc", "#e6e0d6"], **fig.PALETTES[p]}, gain=fig.GAIN)
        if finished and view == "front":
            fig.face(im, g)
        out.append(im)
    return out


def board(pictures, scale, names, path):
    from PIL import Image, ImageDraw
    big = [Image.fromarray(p).resize((p.shape[1] * scale, p.shape[0] * scale), 0) for p in pictures]
    o = Image.new("RGB", (sum(b.width for b in big), max(b.height for b in big) + 26), (236, 232, 220))
    x = 0
    for b, n in zip(big, names):
        o.paste(b, (x, 0), b)
        ImageDraw.Draw(o).text((x + b.width * 0.4, o.height - 20), n, fill=(26, 22, 32))
        x += b.width
    o.save(path)
    print(path, o.size)


def main(args):
    if len(args) < 3 or args[0] not in ("steps", "make", "sheet"):
        raise SystemExit(__doc__)
    from PIL import Image
    what, path, out = args[:3]
    o = dict(a.split("=", 1) for a in args[3:])
    fig, first = load(path), None
    os.makedirs(out, exist_ok=True)
    first = o.get("palette", next(iter(fig.PALETTES)))
    if what == "steps":                 # built once, a picture after every step
        fig.pose(o.get("pose", "stand"))
        model, got, names = Model(), [], [n for n, _ in fig.STEPS]
        for i, (name, step) in enumerate(fig.STEPS):
            step(model)
            if i == 0:
                bare = len(model.parts)
            last, seen = i == len(names) - 1, Model()
            seen.parts = model.parts[bare:] if last else model.parts
            got.append(picture(fig, seen, palettes=[first], high=int(o.get("high", 150)), finished=last, fine=2)[0])
        board(got, 2, [f"{i + 1} {n}" for i, n in enumerate(names)], os.path.join(out, "steps.png"))
        return
    model = build(fig, o.get("upto"), o.get("pose", "stand"))
    print(len(model.parts), "parts,", sum(len(p[2]) for p in model.parts), "faces")
    high = int(o.get("high", 226))
    if what == "sheet":
        got = picture(fig, model, palettes=list(fig.PALETTES), high=high) + [picture(fig, model, v, [first], high)[0] for v in ("side", "back")]
        board(got, 2, list(fig.PALETTES) + ["side", "back"], os.path.join(out, "sheet.png"))
        return
    im = picture(fig, model, o.get("view", "front"), [first], high, not o.get("upto"))[0]
    Image.fromarray(im).save(os.path.join(out, "hero.png"))
    board([im], 5, [""], os.path.join(out, "hero_big.png"))
    if o.get("view", "front") == "front" and not o.get("upto"):
        x, y = (int(v) for v in project(dict(at=A(fig.FRAME[0]), tall=fig.FRAME[1], w=int(high * fig.WIDE), h=high, **axes(VIEWS["front"])), fig.MARKS["nose"]))
        board([im[max(y - 24, 0):y + 20, max(x - 24, 0):x + 24]], 16, [""], os.path.join(out, "face_big.png"))


def axes(look):
    look = unit(look)
    right = unit(np.cross([0, 0, 1], look))
    return dict(right=right, up=np.cross(look, right))


if __name__ == "__main__":
    main(sys.argv[1:])
