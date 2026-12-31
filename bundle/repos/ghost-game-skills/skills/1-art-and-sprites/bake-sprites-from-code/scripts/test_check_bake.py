#!/usr/bin/env python3
"""python3 scripts/test_check_bake.py : bakes a small plain figure, then breaks it one way at a time.
The good bake must pass and each broken one must fail in the check that is meant for it."""
import json
import os
import shutil
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake  # noqa: E402
import check_bake  # noqa: E402
from paint import rgb  # noqa: E402


class Figure:
    """A light ball on two feet that walk, without outlines: the hardest case for a clean edge."""
    CLIPS = {"walk": dict(frames=[dict(t=i / 8) for i in range(8)], ticks=[6] * 8, loop=True, travel=0.4 / 48, planted=[
        ["a"] if i < 4 else ["b"] for i in range(8)])}

    @staticmethod
    def start():
        return {}

    @staticmethod
    def step(state, pose, move):
        pass

    @staticmethod
    def paint(cv, pose, state):
        t = pose["t"]
        feet = {"a": np.array([0.1 - 0.4 * t, 0.0]), "b": np.array([0.1 - 0.4 * ((t + 0.5) % 1), 0.0])}
        for name, f in feet.items():
            lift = 0.0 if (t < 0.5) == (name == "a") else 0.08
            cv.mark(cv.oval(f + (0, -0.04 - lift), 0.07, 0.04), rgb("#d9b070"))
        cv.mark(cv.oval((0.02 * np.sin(2 * np.pi * t), -0.55), 0.28, 0.42), rgb("#e8d8b0"))
        return feet


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        bake.bake(Figure, cls.tmp, 120)
        cls.good = os.path.join(cls.tmp, "frames")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def broken(self, change, files=("walk_03.png",), note=None):
        """A copy with `change(array) -> array` done to some frames -> the names of the checks that fail."""
        folder = tempfile.mkdtemp(dir=self.tmp)
        shutil.copytree(self.good, folder, dirs_exist_ok=True)
        for f in files:
            p = os.path.join(folder, f)
            Image.fromarray(change(np.array(Image.open(p)))).save(p)
        if note:
            p = os.path.join(folder, "clips.json")
            with open(p) as fh:
                data = json.load(fh)
            note(data)
            with open(p, "w") as fh:
                json.dump(data, fh)
        return {f.split(":")[0] for f in check_bake.check(folder)}

    def every(self):
        return [f"walk_{i:02d}.png" for i in range(8)]

    def test_good_bake_passes(self):
        self.assertEqual(check_bake.check(self.good), [])

    def test_canvas(self):
        self.assertIn("canvas", self.broken(lambda a: np.pad(a, ((0, 4), (0, 0), (0, 0)))))

    def test_edge(self):
        self.assertIn("edge", self.broken(lambda a: np.roll(a, a.shape[1] // 2, 1)))

    def test_foot(self):
        self.assertIn("foot", self.broken(lambda a: np.roll(a, -6, 0)))

    def test_dark_halo(self):
        def premultiplied_saved_as_straight(a):
            a = a.copy()
            a[..., :3] = (a[..., :3] * (a[..., 3:] / 255.0)).astype(np.uint8)
            return a
        self.assertEqual(self.broken(premultiplied_saved_as_straight, self.every()), {"halo"})

    def test_light_halo(self):
        def cut_from_white(a):
            a = a.copy()
            al = a[..., 3:] / 255.0
            a[..., :3] = (a[..., :3] * al + 255 * (1 - al)).astype(np.uint8)
            return a
        dim = lambda a: np.dstack([a[..., :3] // 2, a[..., 3]]).astype(np.uint8)
        self.assertEqual(self.broken(lambda a: cut_from_white(dim(a)), self.every()), {"halo"})

    def test_loop(self):
        self.assertIn("loop", self.broken(lambda a: np.roll(a, 14, 1), ("walk_07.png",)))

    def test_size(self):
        def smaller(a):
            h, w = a.shape[:2]
            im = Image.fromarray(a).resize((int(w * .8), int(h * .8)), Image.LANCZOS)
            out = Image.new("RGBA", (w, h))
            out.paste(im, ((w - im.width) // 2, h - im.height - 2))
            return np.array(out)
        self.assertIn("size", self.broken(smaller, ("walk_03.png", "walk_04.png", "walk_05.png", "walk_06.png", "walk_07.png")))

    def test_jump(self):
        self.assertIn("jump", self.broken(lambda a: np.roll(a, 8, 1)))

    def test_colour(self):
        def recoloured(a):
            a = a.copy()
            a[..., :3] = a[..., 2::-1]
            return a
        self.assertIn("colour", self.broken(recoloured))

    def test_see_through(self):
        def half(a):
            a = a.copy()
            a[..., 3] = (a[..., 3] * .55).astype(np.uint8)
            return a
        self.assertIn("solid", self.broken(half, self.every()))

    def test_cut(self):
        def sliced(a):
            a = a.copy()
            xs = np.nonzero(a[..., 3] > 127)[1]
            a[:, :int(xs.min() + (xs.max() - xs.min()) * .25), 3] = 0
            return a
        self.assertIn("cut", self.broken(sliced))

    def test_hole(self):
        def holed(a):
            a = a.copy()
            ys, xs = np.nonzero(a[..., 3] > 127)
            y, x = int(np.median(ys)), int(np.median(xs))
            a[y - 7:y + 7, x - 7:x + 7, 3] = 0
            return a
        self.assertIn("hole", self.broken(holed))

    def test_wrong_frame_in_a_loop(self):
        def other(a):
            return np.array(Image.fromarray(a).transpose(Image.FLIP_LEFT_RIGHT).rotate(14))
        self.assertIn("step", self.broken(other))

    def test_black_rim(self):
        def rimmed(a):
            a = a.copy()
            a[..., :3][(a[..., 3] > 0) & (a[..., 3] < 220)] = 0
            return a
        self.assertIn("halo", self.broken(rimmed, self.every()))

    def test_no_bleed(self):
        def bare(a):
            a = a.copy()
            a[..., :3][a[..., 3] == 0] = 0
            return a
        self.assertEqual(self.broken(bare, self.every()), {"bleed"})

    def test_slide_cannot_be_skipped(self):
        def no_planted(data):
            data["clips"]["walk"]["travel"] *= 3
            del data["clips"]["walk"]["planted"]

        def no_points(data):
            data["clips"]["walk"]["travel"] = 9
            del data["clips"]["walk"]["points"]
        for change in (no_planted, no_points):
            self.assertIn("slide", self.broken(lambda a: a, note=change))

    def test_slide(self):
        def too_fast(data):
            data["clips"]["walk"]["travel"] *= 2
        self.assertEqual(self.broken(lambda a: a, note=too_fast), {"slide"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
