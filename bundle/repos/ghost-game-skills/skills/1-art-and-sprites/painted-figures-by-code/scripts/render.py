"""Turns the posed pieces into a picture: triangles into per-pixel piece / paint place / normal / depth, then light,
a smoothing pass that looks like a brush, dark outer and inner lines, a cool rim and a broken white line."""
import numpy as np
from brush import STUFF, bright, mix, shade, soft
from body import rot, unit

KEY = unit(np.array([-.50, .62, .60]))                 # from the upper left of the picture
LINE = np.array([.055, .034, .068])


def normals(part, pts):
    du = np.gradient(pts, axis=0)
    dv = (np.roll(pts, -1, 1) - np.roll(pts, 1, 1)) if part.closed else np.gradient(pts, axis=1)
    n = unit(np.cross(du, dv))
    out = pts - (pts.mean(1, keepdims=True) if part.closed else (pts[:, :1] + pts[:, -1:]) / 2)
    if part.closed and (n * out).sum(2).mean() < 0:
        n = -n
    elif not part.closed:
        mid = pts.shape[1] // 2
        if (n[:, mid] * out[:, mid]).sum(1).mean() < 0:
            n = -n
    return n


def raster(tri, W, H):
    """tri: (count, 3, 3) screen x, y, depth. Returns pixel index, triangle, two weights; the nearest comes last."""
    lo = np.floor(tri[..., :2].min(1)).astype(int); hi = np.ceil(tri[..., :2].max(1)).astype(int)
    size = (hi - lo).max(1) + 1
    got = [[], [], [], [], []]
    low = 0
    for k in (4, 7, 12, 20, 36, 70, 140, 300):
        ids = np.where((size > low) & (size <= k))[0]; low = k
        step = max(1, 400000 // (k * k))
        oy, ox = np.mgrid[0:k, 0:k].reshape(2, -1)
        for s in range(0, len(ids), step):
            i = ids[s:s + step]; t = tri[i]
            x = lo[i, 0][:, None] + ox[None]; y = lo[i, 1][:, None] + oy[None]
            (x0, y0), (x1, y1), (x2, y2) = (t[:, n, :2].T[..., None] for n in range(3))
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            flat = np.abs(den) < 1e-6                       # a triangle with no area covers nothing (else: stray lines)
            den = np.where(flat, 1.0, den)
            px, py = x + .5 - x2, y + .5 - y2
            a = ((y1 - y2) * px + (x2 - x1) * py) / den
            b = ((y2 - y0) * px + (x0 - x2) * py) / den
            inside = ~flat & (a >= -.002) & (b >= -.002) & (a + b <= 1.002) & (x >= 0) & (x < W) & (y >= 0) & (y < H)
            row, col = np.nonzero(inside)
            a, b = a[row, col], b[row, col]
            z = a * t[row, 0, 2] + b * t[row, 1, 2] + (1 - a - b) * t[row, 2, 2]
            for lst, v in zip(got, (y[row, col] * W + x[row, col], i[row], a, b, z)):
                lst.append(v)
    idx, tid, a, b, z = (np.concatenate(g) for g in got)
    order = np.argsort(z, kind="stable")
    return idx[order], tid[order], a[order], b[order]


def shift(a, dy, dx, fill=0):
    out = np.full_like(a, fill)
    H, W = a.shape[:2]
    out[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = a[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]
    return out


def blur(a, r):
    for axis in (0, 1):
        pad = [(r + 1, r) if k == axis else (0, 0) for k in range(a.ndim)]
        s = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis)
        n = a.shape[axis]
        a = (s.take(range(2 * r + 1, 2 * r + 1 + n), axis) - s.take(range(n), axis)) / (2 * r + 1)
    return a


def brushy(img, extra, keep, r):
    """Each pixel takes the mean of the calmest of four windows at its corners: flat dabs with sharp edges."""
    lum = img.mean(2)
    m, ms = blur(lum, r), blur(lum * lum, r)
    var = ms - m * m
    stack = [blur(img, r)] + [blur(extra, r)]
    best = np.full(lum.shape, 1e9)
    out, ex = img.copy(), extra.copy()
    for dy in (-r, r):
        for dx in (-r, r):
            v = shift(var, dy, dx, 1e9)
            take = (v < best) & ~keep
            best = np.where(take, v, best)
            out[take] = shift(stack[0], dy, dx)[take]
            ex[take] = shift(stack[1], dy, dx)[take]
    return out, ex


def draw(parts, flats, px, view=28.0, frame=None, over=2, lines=True, light=True):
    """px: pixels per figure height in the result. frame: (left, right, bottom, top) in figure heights."""
    M = rot("y", view)
    P = px * over
    pts = [p.grid @ M.T for p in parts]
    if frame is None:
        frame = bounds(parts, view)
    x0, x1, y0, y1 = frame
    W, H = int(round((x1 - x0) * px)) * over, int(round((y1 - y0) * px)) * over
    tris, attr, owner = [], [], []
    for n, (part, f, q) in enumerate(zip(parts, flats, pts)):
        nr = normals(part, q)
        rows, cols = q.shape[:2]
        sc = np.stack([(q[..., 0] - x0) * P, (y1 - q[..., 1]) * P, q[..., 2]], -1)
        i = np.arange(rows) / (rows - 1) * (f.nu - 1)
        j = np.arange(cols + 1) / cols * f.nv if part.closed else np.arange(cols) / (cols - 1) * (f.nv - 1)
        if part.closed:
            sc, nr = (np.concatenate([a, a[:, :1]], 1) for a in (sc, nr))
        uv = np.stack(np.broadcast_arrays(i[:, None], j[None]), -1)
        full = np.concatenate([nr, uv], -1)
        for c0, c1, c2 in (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1))):
            for store, a in ((tris, sc), (attr, full)):
                store.append(np.stack([a[r: a.shape[0] - 1 + r, c: a.shape[1] - 1 + c].reshape(-1, a.shape[2])
                                       for r, c in (c0, c1, c2)], 1))
            owner.append(np.full(tris[-1].shape[0], n))
    tris, attr, owner = np.concatenate(tris), np.concatenate(attr), np.concatenate(owner)
    idx, tid, a, b = raster(tris, W, H)
    w = np.stack([a, b, 1 - a - b], 1)[..., None]
    G = np.zeros((H * W, 6))                                   # normal, paint row, paint column, depth
    G[idx, :5] = (attr[tid] * w).sum(1)
    G[idx, 5] = (tris[tid, :, 2] * w[..., 0]).sum(1)
    piece = np.full(H * W, -1)
    piece[idx] = owner[tid]
    piece, G = piece.reshape(H, W), G.reshape(H, W, 6)
    for _ in range(3):                                          # a lone pixel or two where pieces meet is no gap
        around = sum((shift(piece, dy, dx, -1) >= 0).astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        lone = (piece < 0) & (around >= 5)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            take = lone & (piece < 0) & (shift(piece, dy, dx, -1) >= 0)
            G[take] = shift(G, dy, dx)[take]
            piece[take] = shift(piece, dy, dx, -1)[take]
    mask = piece >= 0
    N, U, Vv, Z = unit(G[..., :3]), G[..., 3], G[..., 4], np.where(mask, G[..., 5], -9.0)

    albedo, height = np.zeros((H, W, 3)), np.full((H, W), .5)
    hair, gloss = np.zeros((H, W), bool), np.zeros((H, W))
    facey, weight = np.zeros((H, W), bool), np.zeros((H, W))
    back = mask & (N[..., 2] < 0)
    N = np.where(back[..., None], -N, N)
    for n, (part, f) in enumerate(zip(parts, flats)):
        m = piece == n
        if not m.any():
            continue
        u = np.clip(U[m], 0, f.nu - 1.001); v = Vv[m]
        v = np.mod(v, f.nv) if part.closed else np.clip(v, 0, f.nv - 1.001)
        u0, v0 = u.astype(int), v.astype(int)
        fu, fv = (u - u0)[:, None], (v - v0)[:, None]
        v1 = (v0 + 1) % f.nv
        t = f.col
        albedo[m] = (t[u0, v0] * (1 - fv) + t[u0, v1] * fv) * (1 - fu) + (t[u0 + 1, v0] * (1 - fv) + t[u0 + 1, v1] * fv) * fu
        height[m] = f.height[u0, v0]
        hair[m] = f.hair[u0, v0]
        gloss[m] = STUFF[part.stuff][3]
        facey[m] = part.stuff == "face"
        weight[m] = part.line
        if part.name.startswith("arm_"):                     # a sleeve grows out of the trunk: no line there
            weight[m] = part.line * soft(U[m] / f.nu, .18, .42)
        if not part.closed:                                   # the inside of an open sheet
            inside = np.zeros((H, W), bool); inside[m] = back[m]
            albedo[inside] *= np.array([.62, .55, .70])
    glow = np.isin(piece, [n for n, p in enumerate(parts) if p.stuff == "glow"])
    facey &= ~hair

    # ---- light
    h = (height - .5) * np.where(facey, .2, 1.0)             # on a face a ragged shadow edge reads as stubble
    ndl = N @ KEY
    lx, ly = KEY[0], -KEY[1]                                  # toward the light, on screen
    cast = np.zeros((H, W))
    step = max(1, int(P * .006))
    for k in range(2, 12):
        dx, dy = int(round(-lx * step * k)), int(round(-ly * step * k))
        nz = shift(Z, dy, dx, -9.0)
        rise = step * k / P
        cast = np.maximum(cast, ((nz > Z + rise * .75 + .012) & (nz < Z + .20) & mask) * 1.0)
    cast = blur(cast, max(1, int(P * .004)))
    r = max(2, int(P * .018))
    cover = blur(mask * 1.0, r)
    near = blur(np.where(mask, Z, 0.0), r) / np.maximum(cover, 1e-3)
    ao = np.clip((near - Z - .004) / .040, 0, 1) * mask
    soften = np.where(facey, .45, 1.0)                         # a face stays out of deep shade
    lit = soft(ndl + .55 * h - (.75 * cast + .30 * ao) * soften + .22 * facey, .02, .44)
    dark = mix(shade(albedo), albedo * np.array([.66, .60, .84]), np.where(facey | ((gloss == .2) & ~hair), .65, .25))
    col = mix(dark, albedo * np.array([1.08, 1.02, .93]), lit)
    col = mix(col, shade(col), .45 * soft(-ndl + .4 * h, -.05, .6) * soften + .30 * ao * soften)     # core shadow, hollows
    col = mix(col, bright(col), .42 * soft(ndl + .5 * h, .62, 1.0))
    halfway = unit(KEY + np.array([0, 0, 1.0]))
    spec = np.clip(N @ halfway, 0, 1) ** (10 + 36 * gloss)
    col = mix(col, bright(bright(col)), soft(spec + .35 * h, .42, .62) * gloss ** 2 * .7)
    rim = np.clip(1 - N[..., 2], 0, 1) ** 2 * soft(N[..., 0], .25, .75)                              # cool rim, other side
    col = mix(col, np.array([.62, .84, 1.0]), rim * np.where(facey, .18, .55))
    if glow.any():                                                                                   # the lamp lights what is near
        ys, xs = np.nonzero(glow)
        yy, xx = np.mgrid[0:H, 0:W]
        deep_ = (Z - Z[glow].mean()) * P
        d = np.sqrt((xx - xs.mean()) ** 2 + (yy - ys.mean()) ** 2 + np.where(mask, deep_, 0) ** 2) / (P * .24)
        f = np.clip(1 - d * d, 0, 1) ** 2 * ~glow
        col = col + f[..., None] * np.array([1.0, .69, .38]) * (col * .6 + .04)
        col = np.where(glow[..., None], albedo * 1.06, col)
    under = soft(-N[..., 1], .15, .75) * (1 - lit) * mask                     # warm light thrown back from the ground
    col = col + (under * soft(-N[..., 1], .15, .75) * N[..., 2].clip(0, 1))[..., None] * np.array([.10, .045, .01])
    rise = np.clip((frame[3] - np.arange(H)[:, None] / P) / .9, 0, 1)         # richer and lighter toward the face
    col = col * (.88 + .17 * rise)[..., None]
    grey = col @ np.array([.30, .59, .11])
    col = grey[..., None] + (col - grey[..., None]) * np.where(facey, 1.06, 1.20)[..., None]
    col = np.clip(col, 0, 1) if light else albedo.copy()
    col, albedo = brushy(np.where(mask[..., None], col, 0.0), np.where(mask[..., None], albedo, 0.0),
                         ~mask | facey | (weight > 1.5), max(1, int(round(P / 420))))

    alpha = mask.copy()
    if lines:
        thick = float(np.clip(1.9 / px, .0048, .013)) * P
        col, alpha = outline(col, piece, Z, mask, weight, facey, thick, 1.5 * over)
        col = edge_light(col, mask, height, facey, P, thick)
    rgba = np.dstack([col * alpha[..., None], alpha * 1.0])
    small = rgba.reshape(H // over, over, W // over, over, 4).mean((1, 3))
    a = small[..., 3:]
    small[..., :3] /= np.maximum(a, 1e-4)
    close_pinholes(small, max(6, int((px * .012) ** 2)))
    pick = lambda m: m[over // 2::over, over // 2::over]
    return {"rgba": np.clip(small, 0, 1), "piece": pick(piece), "u": pick(U), "v": pick(Vv), "albedo": pick(albedo),
            "lit": pick(lit), "mask": pick(mask), "frame": frame, "px": px, "hair": pick(hair)}


def close_pinholes(img, most):
    """A see-through speck of a few pixels, shut in by solid paint, is not air between two things: fill it."""
    solid = img[..., 3] > .5
    H, W = solid.shape
    beside = shift(solid, 0, 1, False) | shift(solid, 0, -1, False) | shift(solid, 1, 0, False) | shift(solid, -1, 0, False)
    seen = np.zeros_like(solid)
    for start in zip(*np.nonzero(beside & ~solid)):
        if seen[start]:
            continue
        cells, stack, shut, mine = [], [start], True, {start}
        seen[start] = True
        while stack and len(cells) <= most:
            y, x = stack.pop(); cells.append((y, x))
            shut &= 0 < y < H - 1 and 0 < x < W - 1
            for a, b in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= a < H and 0 <= b < W and not solid[a, b]:
                    if not seen[a, b]:
                        seen[a, b] = True; mine.add((a, b)); stack.append((a, b))
                    elif (a, b) not in mine:
                        shut = False                 # it runs on into a large space already given up as open air
        if not shut or stack or len(cells) > most:
            continue
        for y, x in cells:
            near = img[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3].reshape(-1, 4)
            near = near[near[:, 3] > .5]
            if len(near):
                img[y, x, :3], img[y, x, 3] = near[:, :3].mean(0), 1.0
    solid = img[..., 3] > .5                     # and a half-clear pixel with solid paint all round it is paint
    ring = np.ones_like(solid)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ring &= shift(solid, dy, dx, False)
    img[..., 3] = np.where(ring, 1.0, img[..., 3])


def disc(r):
    n = int(np.ceil(r))
    return [(y, x) for y in range(-n, n + 1) for x in range(-n, n + 1) if 0 < x * x + y * y <= r * r + .5]


def outline(col, piece, Z, mask, weight, facey, thick, least):
    """A dark line round the whole figure, and a thinner one where a nearer piece lies over a farther one."""
    inner = np.zeros(mask.shape)
    for dy, dx in disc(max(1.0, thick * .55)):
        nz, np_, nw = shift(Z, dy, dx, -9.0), shift(piece, dy, dx, -1), shift(weight, dy, dx)
        hit = mask & (np_ >= 0) & (np_ != piece) & (nz > Z + .016)
        far = (dy * dy + dx * dx) ** .5 <= thick * .55 * np.clip(nw, 0, 1) + .2
        inner = np.maximum(inner, (hit & far & (nw > 0)) * np.clip(.35 + nw * .55, 0, .92))
    line = LINE + .18 * col
    col = mix(col, line, inner * np.where(facey, .55, 1.0))
    outer = np.zeros_like(mask)
    near = col * 0
    toward = np.array([-.78, -.63])                         # (down, right) toward the light
    for dy, dx in sorted(disc(max(least, thick * 1.08)), key=lambda d: d[0] * d[0] + d[1] * d[1]):
        d = (dy * dy + dx * dx) ** .5                       # the line is thin where the light falls, heavy under
        if d > max(least, thick * (.80 - .34 * (dy * toward[0] + dx * toward[1]) / d)):   # never under 1.5 px
            continue
        m = shift(mask, dy, dx, False) & ~mask & ~outer
        near[m] = shift(col, dy, dx)[m]
        outer |= m
    col = np.where(outer[..., None], LINE * .7 + .30 * near, col)
    return col, mask | outer


def edge_light(col, mask, height, facey, P, thick):
    """Just inside the outline: a broken warm-white line on the lit side, a cool one on the other."""
    r = max(2, int(P * .006))
    b = blur(blur(mask * 1.0, r), r)
    gy, gx = np.gradient(b)
    n = np.sqrt(gx * gx + gy * gy) + 1e-9
    toward = (-gx / n) * KEY[0] + (gy / n) * KEY[1]              # outward direction . light
    deep = mask.copy()
    for dy, dx in disc(max(1.5, thick * .6)):
        deep &= shift(mask, dy, dx, False)
    band = mask & ~deep
    yy, xx = np.mgrid[0:mask.shape[0], 0:mask.shape[1]]
    broken = soft(np.sin(xx / P * 71 + 2 * np.sin(yy / P * 43)) + np.sin(yy / P * 97) + 3 * (height - .5), -.7, .5)
    col = mix(col, np.array([1.0, .96, .84]), band * soft(toward, .25, .8) * broken * np.where(facey, .15, .75))
    return mix(col, np.array([.64, .84, 1.0]), band * soft(-toward, .2, .8) * np.where(facey, .1, .55))


def bounds(parts, view, pad=.035):
    q = np.concatenate([p.grid.reshape(-1, 3) for p in parts]) @ rot("y", view).T
    return (q[:, 0].min() - pad, q[:, 0].max() + pad, min(q[:, 1].min() - pad, -.02), q[:, 1].max() + pad)
