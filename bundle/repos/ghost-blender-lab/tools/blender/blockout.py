"""Blockout: a level plan (blockout.json) becomes a greybox level of coloured blocks, with marker and prop slots.

The idea comes from Scenario for Blender's Blockout (a scene description becomes a greybox layout of coloured
primitives, one colour per category, blocks later swapped for real assets). Here the agent writes the plan as JSON
in the repository, so it is free, reviewable and rebuilds identically; no code was copied from that project.

Plan format (metres; x to the right, y away from the default camera; Blender Z-up):
{
  "grid": 0.5,                    # every position and size is a multiple of half this
  "bounds": [12, 12],             # width (x) and depth (y), centred on the origin
  "pieces": [                     # built in order; "on" names "ground" or an earlier piece
    {"id": "floor", "type": "floor", "shape": "box", "at": [0, 0], "size": [12, 12, 0.2], "on": "ground"},
    {"id": "ramp_a", "type": "ramp", "shape": "ramp", "at": [3, 0], "size": [2, 4, 1], "on": "floor", "rot": 0}
  ],
  "markers": [{"id": "spawn", "at": [-4, -4], "on": "floor"}],     # game positions, exported as empty nodes
  "props": [{"asset": "supply-crate", "at": [2, -3], "on": "floor", "rot": 90}]   # slots for real assets
}
shape: box | ramp (rises along +y before rotation) | cylinder (size [diameter, diameter, height]).
type: floor | wall | platform | ramp | cover | prop | hazard (sets the greybox colour). rot: 0, 90, 180 or 270.
"""
import math
import os

import bpy  # first: with the PyPI bpy module, bmesh and mathutils exist only after bpy
import bmesh  # noqa: E402

import shapes

SINK = 0.01  # a piece sinks 1 cm into what it stands on: no shared faces, so no z-fighting, and nothing floats
COLOURS = {"floor": "#9AA5B1", "wall": "#5F6B7A", "platform": "#D6B85A", "ramp": "#7FA7D9",
           "cover": "#B07A5A", "prop": "#6FAF6F", "hazard": "#D9544D"}
SHAPES = ("box", "ramp", "cylinder")
NODE_NAME = "abcdefghijklmnopqrstuvwxyz0123456789_-"


def _footprint(p):
    """Axis-aligned footprint [x0, x1, y0, y1] after rotation."""
    w, d = p["size"][0], p["size"][1]
    if p.get("rot", 0) in (90, 270):
        w, d = d, w
    x, y = p["at"]
    return [x - w / 2, x + w / 2, y - d / 2, y + d / 2]


def _inside(pt, fp, eps=1e-6):
    return fp[0] - eps <= pt[0] <= fp[1] + eps and fp[2] - eps <= pt[1] <= fp[3] + eps


def _on_grid(v, step):
    return abs(v / step - round(v / step)) < 1e-6


def validate(plan, repo_root, required_markers=("spawn", "goal")):
    """Checks on the plan itself, before anything is built. Returns [(check, result, detail)]."""
    out = []
    pieces, markers, props = plan.get("pieces", []), plan.get("markers", []), plan.get("props", [])
    problems = []
    seen = set()
    for p in pieces + markers:
        pid = str(p.get("id", ""))
        if not pid or any(c not in NODE_NAME for c in pid.lower()) or pid in seen:
            problems.append(f"id {pid!r} is empty, repeated or not a plain name (letters, digits, _ or -)")
        seen.add(pid)
    for p in pieces:
        if p.get("shape") not in SHAPES:
            problems.append(f"{p.get('id')}: shape {p.get('shape')!r} is not one of {SHAPES}")
        if p.get("type") not in COLOURS:
            problems.append(f"{p.get('id')}: type {p.get('type')!r} is not one of {tuple(COLOURS)}")
        if p.get("rot", 0) not in (0, 90, 180, 270):
            problems.append(f"{p.get('id')}: rot must be 0, 90, 180 or 270")
        if len(p.get("size", [])) != 3 or min(p.get("size", [0])) <= 0:
            problems.append(f"{p.get('id')}: size must be three positive numbers")
    out.append(("plan", "failed" if problems else "passed",
                "; ".join(problems[:5]) if problems else f"{len(pieces)} pieces, {len(markers)} markers, {len(props)} prop slots"))
    if problems:
        return out

    half_w, half_d = plan["bounds"][0] / 2, plan["bounds"][1] / 2
    area = [-half_w, half_w, -half_d, half_d]
    outside = []
    for p in pieces:
        fp = _footprint(p)
        if not (_inside((fp[0], fp[2]), area) and _inside((fp[1], fp[3]), area)):
            outside.append(p["id"])
    outside += [m.get("id", m.get("asset")) for m in markers + props if not _inside(m["at"], area)]
    out.append(("in bounds", "failed" if outside else "passed",
                f"outside {plan['bounds']} m: {outside}" if outside else f"everything inside {plan['bounds']} m"))

    step = plan.get("grid", 0) / 2
    if step:
        off = [p["id"] for p in pieces if not all(_on_grid(v, step) for v in list(p["at"]) + list(p["size"][:2]))]
        off += [m.get("id", m.get("asset")) for m in markers + props if not all(_on_grid(v, step) for v in m["at"])]
        out.append(("on the grid", "failed" if off else "passed",
                    f"not on the {step} m half-grid: {off}" if off else f"positions and sizes on the {step} m half-grid"))

    by_id, unsupported = {}, []
    for item in pieces + markers + props:
        on = item.get("on", "ground")
        if on != "ground":
            base = by_id.get(on)
            if base is None:
                unsupported.append(f"{item.get('id', item.get('asset'))} stands on {on!r}, which is not an earlier piece")
            elif base["shape"] == "ramp":
                unsupported.append(f"{item.get('id', item.get('asset'))} stands on the ramp {on!r}: only flat tops hold things")
            elif not _inside(item["at"], _footprint(base)):
                unsupported.append(f"{item.get('id', item.get('asset'))} is not over {on!r}")
        if item in pieces:
            by_id[item["id"]] = item
    out.append(("supported", "failed" if unsupported else "passed",
                "; ".join(unsupported[:5]) if unsupported else "every piece, marker and prop stands on the ground or a flat top"))

    ids = {m["id"] for m in markers}
    missing = [r for r in required_markers if r not in ids]
    out.append(("markers", "failed" if missing else "passed",
                f"missing {missing}" if missing else f"has {sorted(ids)}"))

    absent = []
    for pr in props:
        spec = os.path.join(repo_root, "assets-src", "blender", pr["asset"], "asset.json")
        if not os.path.exists(spec):
            absent.append(f"{pr['asset']} (no assets-src/blender/{pr['asset']})")
            continue
        import json
        glb = json.load(open(spec))["output"]
        if not os.path.exists(os.path.join(repo_root, glb)):
            absent.append(f"{pr['asset']} ({glb} not built)")
    if props:
        out.append(("prop assets exist", "failed" if absent else "passed",
                    f"missing: {absent}" if absent else f"{sorted({p['asset'] for p in props})} built"))
    out.append(("spawn reaches goal", "unverified",
                "the plan alone cannot prove a path; for arena-blockout, tools/check_play.mjs walks one in play.html"))
    return out


def _tops(plan):
    """Height of the flat top of every piece, in build order."""
    tops = {"ground": 0.0}
    for p in plan["pieces"]:
        tops[p["id"]] = tops[p.get("on", "ground")] + p["size"][2]
    return tops


def build(plan, name):
    """Build the plan into the current (empty) scene. Returns (object names, expected node positions)."""
    tops = _tops(plan)
    names, nodes = [], {}
    for p in plan["pieces"]:
        on = p.get("on", "ground")
        base = tops[on]
        z0 = base - SINK if on != "ground" else 0.0
        z1 = base + p["size"][2]
        w, d = p["size"][0], p["size"][1]
        bm = bmesh.new()
        if p["shape"] == "box":
            shapes.box(bm, -w / 2, w / 2, -d / 2, d / 2, z0, z1)
        elif p["shape"] == "ramp":
            shapes.ramp(bm, -w / 2, w / 2, -d / 2, d / 2, z0, z1)
        else:
            shapes.cylinder(bm, 0, 0, w / 2, z0, z1)
        rot = math.radians(p.get("rot", 0))
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0),
                         matrix=__import__("mathutils").Matrix.Rotation(rot, 3, "Z"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(p["at"][0], p["at"][1], 0))
        mat = shapes.flat_material(f"M_BLK_{p['type']}", COLOURS[p["type"]])
        ob = shapes.mesh_object(f"BLK_{p['id']}", bm, [mat])
        ob["blockout_type"] = p["type"]
        names.append(ob.name)
    for kind, items in (("MK", plan.get("markers", [])), ("PROP", plan.get("props", []))):
        counts = {}
        for m in items:
            if kind == "MK":
                node = f"MK_{m['id']}"
            else:
                counts[m["asset"]] = counts.get(m["asset"], 0) + 1
                node = f"PROP_{m['asset'].replace('-', '_')}_{counts[m['asset']]}"
            empty = bpy.data.objects.new(node, None)
            empty.empty_display_type = "ARROWS"
            empty.location = (m["at"][0], m["at"][1], tops[m.get("on", "ground")])
            empty.rotation_euler = (0, 0, math.radians(m.get("rot", 0)))
            bpy.context.scene.collection.objects.link(empty)
            names.append(empty.name)
            nodes[node] = [round(v, 4) for v in empty.location]
    return names, nodes
