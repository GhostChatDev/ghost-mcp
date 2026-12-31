#!/usr/bin/env python3
"""One HTML file that plays a packed sheet and opens from disk: python3 scripts/make_player.py OUT/hero.json OUT/play.html"""
import base64
import json
import os
import sys

if len(sys.argv) != 3:
    sys.exit(__doc__)
with open(sys.argv[1]) as f:
    data = json.load(f)
with open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), data["image"]), "rb") as f:
    image = "data:image/png;base64," + base64.b64encode(f.read()).decode()
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "player.html")) as f:
    page = f.read()
with open(sys.argv[2], "w") as f:
    f.write(page.replace("/*DATA*/null", json.dumps(data, separators=(",", ":"))).replace("/*IMAGE*/", image))
print(f"{sys.argv[2]}: {os.path.getsize(sys.argv[2]) // 1024} KB, open it in a browser")
