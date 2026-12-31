#!/usr/bin/env python3
"""Where an effect sits. One function: find the surface UNDER a point and say what may be drawn there.
  python3 scripts/sits.py demo OUT     # wrong.png and right.png, the pictures in references/where-it-sits.md
No surface in reach, or the cause not touching it yet: no ring, no puddle, no shadow. Only things that fall."""
import os
import sys

sys.dont_write_bytecode = True
TOUCH = 4.0                                          # px: nearer than this counts as touching
EFFECT = {"water": "ring", "wet": "splash", "ground": "dust", "stone": "dust", "deck": "dust"}


def sits(surfaces, x, y, touch=TOUCH, reach=600.0):
    """surfaces: [(x0, x1, top_y, kind)], y grows downward. -> (what, floor_y)
    what: "ring", "splash", "dust" = draw it centred at (x, floor_y), flattened, on that line
          "fall" = the cause is in the air: draw drops or sparks that move down; they end at floor_y (None: nothing there)."""
    under = [(top, kind) for x0, x1, top, kind in surfaces if x0 <= x < x1 and -touch <= top - y <= reach]
    if not under:
        return "fall", None
    top, kind = min(under)
    if top - y > touch:
        return "fall", top
    return EFFECT.get(kind, "dust"), top


def demo(out):
    import example_scene
    os.makedirs(out, exist_ok=True)
    example_scene.stills(out)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "demo":
        demo(sys.argv[2])
    else:
        sys.exit(__doc__)
