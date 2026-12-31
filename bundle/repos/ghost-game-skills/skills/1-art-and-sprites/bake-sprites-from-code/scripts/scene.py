#!/usr/bin/env python3
"""Plays ANY baked figure in a small scene: it walks up, does one move at the edge, and water or dust answers.
  python3 scripts/scene.py OUT/frames --move blow                  water beyond the edge -> scene.gif, scene.png
  python3 scripts/scene.py OUT/frames --move blow --ground stone   dry stone all the way
It reads clips.json and the frames. The effect starts at the frame's "tip" point (else "tool_hand") and sits() says
where it lands. Nothing of the effect is baked."""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import example_scene as ex  # noqa: E402
from sits import sits  # noqa: E402

SURFACE = ex.WATER + 14          # the water line the blow meets: well inside the visible water, not on its far edge


class Dust:
    """Grit off a dry floor: it falls to where sits() says, and a low flat puff lies there."""

    def __init__(self):
        self.grit, self.puffs, self.tip = [], [], None

    def throw(self, x, y, vx, vy):
        rnd = np.random.default_rng(int(x))
        self.grit = [dict(x=x, y=y, vx=vx * rnd.uniform(.3, .9), vy=vy + rnd.uniform(-.6, 1.2)) for _ in range(14)]

    def step(self):
        for p in self.puffs:
            p["age"] += 1
            p["x"] += p["vx"]
            p["vx"] *= .86
        self.puffs = [p for p in self.puffs if p["age"] < 20]
        left = []
        for g in self.grit:
            floor = sits(ex.SURFACES, g["x"], g["y"])[1]
            g["vy"] += .34
            g["x"] += g["vx"]
            g["y"] += g["vy"]
            if floor is not None and g["y"] >= floor:
                self.puffs.append(dict(x=g["x"], y=floor, vx=g["vx"], age=0))
            elif g["y"] < ex.H:
                left.append(g)
        self.grit = left

    def draw(self, over):
        d, s = ImageDraw.Draw(over), ex.S
        for p in self.puffs:
            r, fade = 5 + p["age"] * .8, 1 - p["age"] / 20
            d.ellipse([(p["x"] - r) * s, (p["y"] - r * .5) * s, (p["x"] + r) * s, (p["y"] + 1) * s],
                      fill=(226, 204, 176, int(245 * fade)), outline=(120, 96, 92, int(220 * fade)), width=s)
        for g in self.grit:
            d.ellipse([(g["x"] - 1.4) * s, (g["y"] - 1.4) * s, (g["x"] + 1.4) * s, (g["y"] + 1.4) * s],
                      fill=(232, 214, 184, 255))


def load(folder):
    path = os.path.join(folder, "clips.json")
    if not os.path.isfile(path):
        sys.exit(f"{folder} holds no clips.json: give the frames folder of a bake")
    with open(path) as f:
        data = json.load(f)
    frames = {n: [Image.open(os.path.join(folder, f"{n}_{i:02d}.png")).convert("RGBA") for i in range(len(c["ticks"]))]
              for n, c in data["clips"].items()}
    return data, frames


def play(data, frames, move, ground):
    """-> one picture every 3 ticks: stand, walk up to the edge, the move, stand."""
    water_at = ground == "water"
    ex.SURFACES[:] = [(0, ex.EDGE if water_at else ex.W, ex.GROUND, "stone")] + (
        [(ex.EDGE, ex.W, SURFACE, "water")] if water_at else [])
    back = ex.background()
    if not water_at:                                      # the quay goes on
        back[ex.GROUND:ex.H, ex.EDGE - 8:] = back[ex.GROUND:ex.H, ex.EDGE - 8 - (ex.W - ex.EDGE + 8):ex.EDGE - 8]
    clips, foot = data["clips"], data["feet"]
    effect = ex.Water() if water_at else Dust()
    stop, x = ex.EDGE - 22.0, ex.EDGE - 190.0
    out, struck = [], [0]

    def shoot(clip, i, t):
        effect.step()
        if t % 3 == 0:
            img = ex.shadow(back, x, ex.GROUND + 2, 30, .55) if water_at else back
            pic = Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)).convert("RGBA")
            f = frames[clip][i]
            pic.alpha_composite(f, (max(int(round(x)) - foot[0], 0), max(ex.GROUND + 1 - foot[1], 0)))
            over = Image.new("RGBA", (ex.W * ex.S, ex.H * ex.S))
            effect.draw(over)
            pic.alpha_composite(over.resize((ex.W, ex.H), Image.LANCZOS))
            out.append(pic.convert("RGB"))

    idle = "idle" if "idle" in clips else move
    for t in range(36):
        shoot(idle, ex.at_tick(clips[idle], t % sum(clips[idle]["ticks"])), t)
    walk = clips.get("walk")
    if walk and walk.get("travel"):
        gone, t = 0.0, 0
        while x < stop:
            x += walk["travel"]
            gone += walk["travel"]
            shoot("walk", int(gone / (walk["cycle"] / len(walk["ticks"]))) % len(walk["ticks"]), t)   # by distance
            t += 1
    x = stop
    clip = clips[move]
    hit = (clip.get("hit") or [len(clip["ticks"]) // 2])[0]
    thrown = False
    for t in range(sum(clip["ticks"])):
        i = ex.at_tick(clip, t)
        if i == hit and not thrown:
            thrown = True
            struck[0] = len(out)
            p = clip["points"][i].get("tip") or clip["points"][i].get("tool_hand")
            if not p:
                sys.exit(f"the move '{move}' has no 'tip' or 'tool_hand' point to start the effect from")
            tx, ty = x + p[0], ex.GROUND + p[1]
            if water_at:
                tx = max(tx, ex.EDGE + 6)                  # a tip short of the edge throws from the edge
            effect.throw(tx, ty, 2.4, 2.6)
        shoot(move, i, t)
    for t in range(66):
        shoot(idle, ex.at_tick(clips[idle], t % sum(clips[idle]["ticks"])), t)
    return out, struck[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames")
    ap.add_argument("--move", help="the clip to do at the edge (default: blow, else the last one)")
    ap.add_argument("--ground", choices=("water", "stone"), default="water")
    a = ap.parse_args()
    data, frames = load(a.frames)
    names = list(data["clips"])
    move = a.move or ("blow" if "blow" in names else names[-1])
    if move not in names:
        sys.exit(f"there is no move '{move}'; this bake has: {', '.join(names)}")
    if data["feet"][1] > ex.GROUND:
        sys.exit("this figure is too tall for the scene: bake it at --height 190 or less")
    film, hit = play(data, frames, move, a.ground)
    out = os.path.dirname(os.path.abspath(a.frames))
    pal = film[len(film) // 2].quantize(200, Image.MEDIANCUT)
    q = [p.quantize(palette=pal, dither=Image.NONE) for p in film]
    q[0].save(os.path.join(out, "scene.gif"), save_all=True, append_images=q[1:], duration=50, loop=0, optimize=True)
    picks = [film[max(0, min(len(film) - 1, hit + k))] for k in (-6, 1, 6, 10)]   # wind-up, hit, splash, rings
    sheet = Image.new("RGB", (ex.W * 2, ex.H * 2))
    for n, p in enumerate(picks):
        sheet.paste(p, (n % 2 * ex.W, n // 2 * ex.H))
    sheet.save(os.path.join(out, "scene.png"), optimize=True)
    print(f"{out}: scene.gif ({len(film)} pictures), scene.png")


if __name__ == "__main__":
    main()
