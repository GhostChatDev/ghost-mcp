#!/usr/bin/env python3
"""python3 scripts/test_heights.py : bakes both painted recipes at five heights; each bake must pass check_bake.
The heights are baked one after another and this takes about four minutes."""
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake  # noqa: E402
import bake_painted  # noqa: E402
import check_bake  # noqa: E402


class PaintedHeights(unittest.TestCase):
    """Both painted recipes must pass the check at every height the baker takes."""

    def test_both_recipes_pass_at_every_height(self):
        import bake_painted
        for path in bake_painted.paint_figure.EXAMPLES:
            figure = bake_painted.Painted(path)
            for height in (60, 100, 150, 170, 300):
                with self.subTest(recipe=os.path.basename(path), height=height), tempfile.TemporaryDirectory() as tmp:
                    bake.bake(figure, tmp, height)
                    self.assertEqual(check_bake.check(os.path.join(tmp, "frames")), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
