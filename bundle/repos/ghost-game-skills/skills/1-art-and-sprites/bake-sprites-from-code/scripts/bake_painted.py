#!/usr/bin/env python3
"""Bakes a figure from painted-figures-by-code into its moves: idle, walk, and a blow from the recipe's
windup, hit and settle poses (without them: its first pose).

  python3 scripts/bake_painted.py OUT [recipe.txt] [--height 170]
  OUT/frames + OUT/sheet_check.png, the same as bake.py writes: check with check_bake.py, pack with sprite-sheet-packer.

The paint is made once, on the standing figure, and bends with every frame. All moves share one view and one scale.
"""
import argparse
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
# the painter is a sibling tool in a game, and a sibling skill in the skills folder
PAINTERS = [os.path.join(HERE, "..", "painted-figures-by-code"), os.path.join(HERE, "..", "..", "painted-figures-by-code", "scripts")]
PAINTER = next((p for p in PAINTERS if os.path.isfile(os.path.join(p, "paint_figure.py"))), None)
if not PAINTER:
    sys.exit("The painter is not here. Copy it beside this tool: add_tool painted-figures-by-code")
sys.path[:0] = [HERE, PAINTER]
import bake  # noqa: E402
import paint_figure  # noqa: E402
import render  # noqa: E402

VIEW = 45                       # one view for all moves: near enough the side to walk, the face still shows
STRIDE, DOWN = 0.44, 0.625      # figure heights one walk cycle covers; share of the cycle a foot is on the ground
FACES = paint_figure.recipe.FACES


def v(x, y, z):
    return np.array([x, y, z], float)


class Painted:
    """The small interface bake.py asks for, around one painted figure."""

    def __init__(self, path):
        self.fig = paint_figure.Figure(path)
        r = self.fig.r
        stout, self.tall = r["body"]["stout"], r["body"]["tall"]
        # every pose names every number, so that one pose can turn into another tick by tick
        self.stand = {k: (np.array(n, float) if isinstance(n, tuple) else float(n))
                      for k, n in paint_figure.body.stand_of(stout).items()}
        self.stand.update(lean=0.0, nod=0.0, turn=0.0, crouch=0.004, breath=0.0, sway=0.0, flap=0.0, face=0.0)
        self.CLIPS = {"idle": self.idle(), "walk": self.walk()}
        own = r["poses"]
        if "windup" in own and "hit" in own:
            self.CLIPS["blow"] = self.blow(own["windup"], own["hit"], own.get("settle", own["hit"]))
        elif own:
            name, goal = next(iter(own.items()))
            self.CLIPS[name] = self.show(goal)

    def pose(self, **changes):
        out = dict(self.stand)
        for k, n in changes.items():
            if k == "face":
                out[k] = float(FACES.index(n)) if isinstance(n, str) else float(n)
            elif k in out:
                out[k] = np.array(n, float) if isinstance(n, (tuple, list, np.ndarray)) else n
        return out

    def part(self, goal, k, face=None):
        """Between standing (0) and the goal (1); over 1 goes past it."""
        out = {n: self.stand[n] + (goal[n] - self.stand[n]) * k for n in self.stand}
        out["face"] = goal["face"] if face is None else face
        return out

    def idle(self):
        frames = []
        for i in range(6):
            s = np.sin(2 * np.pi * i / 6)
            up = (1 - np.cos(2 * np.pi * i / 6)) / 2            # one breath: the shoulders rise 2 px and more
            frames.append(self.pose(breath=.017 * up, nod=-2.0 * up, flap=.006 * s,
                                    hand_l=self.stand["hand_l"] + v(.010 * up, .012 * up, 0),
                                    hand_r=self.stand["hand_r"] + v(-.006 * up, .010 * up, 0)))
        return {"frames": frames, "ticks": [9] * 6, "loop": True}

    def walk(self, n=8, ticks=6):
        frames, planted = [], []
        stride = STRIDE * self.tall
        for i in range(n):
            feet, down = {}, []
            for name, x, shift in (("near", -.075, 0.0), ("far", .075, 0.5)):
                t = (i / n + shift) % 1.0
                front, back = stride * DOWN / 2, -stride * DOWN / 2
                if t < DOWN:
                    feet[name] = v(x, .045, front - stride * t)
                    down.append(name)
                else:
                    k = (t - DOWN) / (1 - DOWN)
                    feet[name] = v(x, .045 + .085 * np.sin(np.pi * k), back + (front - back) * (1 - np.cos(np.pi * k)) / 2)
            swing = np.cos(2 * np.pi * i / n)                  # +1: the near (right) foot is in front
            step = np.cos(4 * np.pi * i / n)                   # twice a cycle: the bob
            late = np.sin(4 * np.pi * i / n)                   # what hangs follows a little later
            frames.append(self.pose(foot_r=feet["near"], foot_l=feet["far"], lean=8 + 1.5 * late,
                                    crouch=.032 + .014 * step, turn=7 * swing, nod=-2.0 * late, face="calm",
                                    hand_l=(.235, .47 + .02 * abs(swing), .03 + .19 * swing),
                                    hand_r=(-.225, .465 - .014 * step, .10 - .06 * swing),
                                    aim=(-.34, 1, -.16 + .10 * late), sway=-.045 - .020 * late,
                                    flap=.030 * np.sin(4 * np.pi * i / n + .8)))
            planted.append(down)
        travel = np.sin(np.radians(VIEW)) * stride / (n * ticks)   # on screen, the side of the view that shows
        return {"frames": frames, "ticks": [ticks] * n, "loop": True, "travel": float(travel), "planted": planted}

    def blow(self, windup, hit, settle):
        """The recipe's windup, hit and settle poses: three deepening wind-up frames, two flash frames, the landing,
        a held settle and the way back."""
        windup, hit, settle = self.pose(**windup), self.pose(**hit), self.pose(**settle)
        between = lambda k: {n: windup[n] + (hit[n] - windup[n]) * k for n in self.stand}
        a, b = between(.35), between(.75)
        a["face"] = b["face"] = hit["face"]
        past = {n: hit[n] + (hit[n] - windup[n]) * .05 for n in self.stand}
        past["face"] = hit["face"]
        frames = [self.part(windup, .55), self.part(windup, .86), self.part(windup, 1.0), a, b, past, settle,
                  self.part(settle, .45, 0.0), self.part(settle, 0, 0.0)]
        return {"frames": frames, "ticks": [7, 8, 8, 2, 2, 3, 9, 6, 6], "loop": False, "from": "idle", "hit": [5]}

    def show(self, goal):
        """A pose without a blow as a move: a dip the other way, a fast middle, a held settle, back."""
        goal = self.pose(**goal)
        return {"frames": [self.part(goal, -.16, 0.0), self.part(goal, -.30, 0.0), self.part(goal, .55),
                           self.part(goal, 1.08), self.part(goal, 1.0), self.part(goal, .4, 0.0), self.part(goal, 0, 0.0)],
                "ticks": [7, 8, 3, 3, 14, 6, 6], "loop": False, "from": "idle", "hit": [3]}

    def start(self):
        return {}

    def step(self, state, pose, move):
        pass                                                   # nothing hangs by itself in the painted figure

    def paint(self, canvas, pose, state):
        k = bake.K
        px = canvas.unit // k                                  # the height on screen
        stout, tall = self.fig.r["body"]["stout"], self.tall
        parts, joints = paint_figure.body.build(self.fig.r, pose)
        # the floor under the figure: the lowest point of the standing boots and of the dark line round them.
        # One number for every frame and every move, so a lifted foot stays lifted and nothing is snapped.
        stand = paint_figure.body.build(self.fig.r, {})[0]
        line = max(1.06 * float(np.clip(1.9 / px, .0048, .013)), 1.5 / px)
        floor = min(p.grid[..., 1].min() for p in stand if p.name.startswith("foot_")) - line
        x0, x1, y0, y1 = render.bounds(parts, VIEW, pad=.06)
        fx, fy = canvas.foot[0] // k, canvas.foot[1] // k
        left, right = int(np.floor(x0 * px)), int(np.ceil(x1 * px))
        low, high = int(np.floor((y0 - floor) * px)), int(np.ceil((y1 - floor) * px))
        # drawn k times larger inside the renderer, so lines and dabs are as wide as this screen size needs
        flats = self.fig.wearing(FACES[int(round(min(max(pose["face"], 0), len(FACES) - 1)))])
        got = render.draw(parts, flats, px, view=VIEW, over=k,
                          frame=(left / px, right / px, floor + low / px, floor + high / px))["rgba"]
        got[..., :3] *= got[..., 3:]                           # the canvas holds premultiplied colour
        big = got.repeat(k, 0).repeat(k, 1)                    # bake.py averages these k x k blocks back exactly
        y, x = (fy - high) * k, (fx + left) * k
        canvas.img[y:y + big.shape[0], x:x + big.shape[1]] = big
        turn = render.rot("y", VIEW)

        def seen(p):                                           # figure heights from the foot point, y down
            q = turn @ p
            return q[0], floor - q[1]
        points = {}
        for name, side, hand in (("near", "r", "tool_hand"), ("far", "l", "free_hand")):
            ankle = joints.leg[side][2]
            points[name] = seen(v(ankle[0], ankle[1] - .040, ankle[2]))      # just above the sole, under the ankle
            points[hand] = seen(joints.arm[side][2])
        points["tip"] = seen(joints.tip)                        # the blade, the ladle, the lamp: effects start here
        return points


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("out")
    a.add_argument("recipe", nargs="?", default=paint_figure.EXAMPLES[0])
    a.add_argument("--height", type=int, default=170, help="the figure's height on screen, px")
    o = a.parse_args()
    if not 60 <= o.height <= 300:
        sys.exit("--height must be 60 to 300")
    bake.bake(Painted(o.recipe), o.out, o.height)
