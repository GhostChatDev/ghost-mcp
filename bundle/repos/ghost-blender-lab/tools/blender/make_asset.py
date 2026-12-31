"""Build one Blender asset from its folder, check it, export it, and write a report.

    python tools/blender/make_asset.py assets-src/blender/supply-crate [--out dist]
    Blender -b --factory-startup --python-exit-code 1 -P tools/blender/make_asset.py -- assets-src/blender/supply-crate

Runs in plain Python with the `bpy` module from PyPI (see requirements-blender.txt): no Blender install, no GPU,
no window. It also runs inside an installed Blender app (second line), for example on a Mac; tools/blender/build.sh
does either. The asset folder holds asset.json (size, budgets, export preset, output path) and, by its "kind":
  "build" (default)  build.py: build() makes the objects in an empty scene and returns their names
  "blockout"         blockout.json: a level plan built into greybox blocks with marker and prop slots (blockout.py)
  "import"           an outside model (.glb, .gltf, .fbx, .obj) made game-ready: fitted, reduced, recorded (ingest.py)

Every check ends as "passed", "failed" or "unverified" (could not run here, with the reason). The exit code is 1 when
any check failed, 0 otherwise. Outputs go to --out: the .glb, review images, the .blend, and report.json.
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import time
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(HERE, "vendor")
REPO = os.path.dirname(os.path.dirname(HERE))
for skill in ("blender-asset-qa", "blender-game-optimization", "blender-export-pipelines"):
    sys.path.insert(0, os.path.join(VENDOR, skill, "scripts"))
sys.path.insert(0, HERE)
import blockout  # noqa: E402
import ingest  # noqa: E402
import export_asset  # noqa: E402  (upstream, MIT, see vendor/LICENSE)
import mesh_stats  # noqa: E402
import qa_check  # noqa: E402
import review_shots  # noqa: E402

checks = []
# Inside the Blender app, bpy.app.binary_path is the Blender executable and our arguments follow "--".
# As the PyPI module it is empty and sys.argv is ours.
IN_APP = bool(bpy.app.binary_path)
ARGS = sys.argv[sys.argv.index("--") + 1:] if IN_APP and "--" in sys.argv else sys.argv[1:]


def record(name, result, detail):
    checks.append({"check": name, "result": result, "detail": detail})
    print(f"{result.upper():10} {name}: {detail}", flush=True)


def world_size(names):
    lo, hi = [float("inf")] * 3, [float("-inf")] * 3
    for n in names:
        ob = bpy.data.objects[n]
        for corner in ob.bound_box:
            w = ob.matrix_world @ __import__("mathutils").Vector(corner)
            for i in range(3):
                lo[i], hi[i] = min(lo[i], w[i]), max(hi[i], w[i])
    return [round(hi[i] - lo[i], 4) for i in range(3)], [round(lo[i], 4) for i in range(3)]


def tri_count(names):
    deps = bpy.context.evaluated_depsgraph_get()
    total = 0
    for n in names:
        ev = bpy.data.objects[n].evaluated_get(deps)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        total += len(mesh.loop_triangles)
        ev.to_mesh_clear()
    return total


def action_fcurves(act):
    """Every F-curve of an action: Blender 5 keeps them in layers / strips / channel bags (one bag per slot)."""
    if hasattr(act, "layers"):
        return [fc for layer in act.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    return list(act.fcurves)


def rig_checks(names, spec):
    """A skinned asset: one armature, within the bone budget, and every vertex bound to real bones with weights that
    add up to 1 and no more influences than a game engine takes (glTF and three.js read 4)."""
    rigs = [bpy.data.objects[n] for n in names if bpy.data.objects[n].type == "ARMATURE"]
    if not rigs and "rig" not in spec:
        return
    limit = spec.get("budget", {}).get("bones", 64)
    bones = len(rigs[0].data.bones) if len(rigs) == 1 else 0
    record("rig", "passed" if len(rigs) == 1 and 0 < bones <= limit else "failed",
           f"{len(rigs)} armature(s), {bones} bones (budget {limit})")
    if len(rigs) != 1:
        return
    rig, most = rigs[0], spec.get("rig", {}).get("max_influences", 4)
    bone_names = {b.name for b in rig.data.bones}
    problems, verts = [], 0
    for n in names:
        ob = bpy.data.objects[n]
        if ob.type != "MESH":
            continue
        if not any(m.type == "ARMATURE" and m.object == rig for m in ob.modifiers):
            problems.append(f"{n}: no Armature modifier on {rig.name}")
            continue
        groups = {g.index: g.name for g in ob.vertex_groups}
        for v in ob.data.vertices:
            verts += 1
            ws = [(groups[g.group], g.weight) for g in v.groups if g.weight > 0]
            if not ws:
                problems.append(f"{n}: vertex {v.index} is bound to no bone")
            elif any(name not in bone_names for name, _ in ws):
                problems.append(f"{n}: vertex {v.index} uses a group with no bone")
            elif len(ws) > most:
                problems.append(f"{n}: vertex {v.index} has {len(ws)} influences (most {most})")
            elif abs(sum(w for _, w in ws) - 1) > 0.01:
                problems.append(f"{n}: vertex {v.index} weights add up to {sum(w for _, w in ws):.3f}, not 1")
            if len(problems) > 5:
                break
    record("skinning", "failed" if problems else "passed",
           "; ".join(problems[:5]) if problems else f"{verts} vertices, each bound to 1..{most} bones with weights adding up to 1")


def load_build(folder):
    spec = importlib.util.spec_from_file_location("asset_build", os.path.join(folder, "build.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--no-review", action="store_true", help="skip the review images (used by the tests)")
    args = ap.parse_args(ARGS)
    folder = os.path.abspath(args.folder)
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    spec = json.load(open(os.path.join(folder, "asset.json")))
    budget = spec["budget"]
    glb = os.path.join(out, os.path.basename(spec["output"]))
    started = time.time()

    how = f"Blender app {bpy.app.binary_path}" if IN_APP else "bpy module"
    record("blender", "passed", f"{how} {bpy.app.version_string}, Python {sys.version.split()[0]}, background={bpy.app.background}")
    kind = spec.get("kind", "build")
    plan = None
    if kind == "blockout":
        plan = json.load(open(os.path.join(folder, "blockout.json")))
        plan_checks = blockout.validate(plan, REPO, spec.get("required_markers", ["spawn", "goal"]))
        for c in plan_checks:
            record(c[0] if c[0] == "plan" else f"plan: {c[0]}", c[1], c[2])
        if any(c[1] == "failed" for c in plan_checks):
            # A plan that breaks its own rules is not built: the geometry would be meaningless (or not buildable).
            record("built", "failed", "not built: fix the plan checks above first")
            return finish(spec, out, started, {}, {}, None)
    elif kind == "import":
        for c in ingest.check_record(spec, folder):
            record(c[0], c[1], c[2])
        if any(c["check"] == "source file" and c["result"] == "failed" and "not found" in c["detail"] for c in checks):
            return finish(spec, out, started, {}, {}, None)
    elif kind != "build":
        record("kind", "failed", f"unknown kind {kind!r}: build, blockout or import")
        return finish(spec, out, started, {}, {}, None)

    def build_once():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if kind == "blockout":
            n, nodes = blockout.build(plan, spec["name"])
            return n, nodes, {}, []
        if kind == "import":
            n, notes, extra = ingest.build(spec, folder)
            return n, {}, notes, extra
        return load_build(folder).build(), {}, {}, []

    # 1. Build in an empty scene, twice, to prove it is repeatable.
    builds = []
    for attempt in (1, 2):
        names, nodes, notes, extra = build_once()
        meshes = [n for n in names if bpy.data.objects[n].type == "MESH"]
        builds.append((sorted(names), tri_count(meshes)))
    same = builds[0] == builds[1]
    record("repeatable", "passed" if same else "failed",
           f"two builds gave {len(builds[0][0])} objects / {builds[0][1]} triangles and {len(builds[1][0])} / {builds[1][1]}"
           if len(names) > 3 else f"two builds gave {builds[0]} and {builds[1]}")
    for c in extra:
        record(c[0], c[1], c[2])

    # Animated assets are measured at the first frame of their clip (the rest pose).
    bpy.context.scene.frame_set(bpy.context.scene.frame_start)
    wanted = spec.get("animations", [])
    if wanted:
        fps = bpy.context.scene.render.fps
        for a in wanted:
            act = bpy.data.actions.get(a["name"])
            if not act:
                record(f"animation {a['name']}", "failed", f"no action named {a['name']} (has: {[x.name for x in bpy.data.actions]})")
                continue
            secs = (act.frame_range[1] - act.frame_range[0]) / fps
            ok = abs(secs - a["seconds"]) <= 1e-3 and act.frame_range[0] == 0  # a frame (0.04 s at 24 fps) too long fails
            if act.frame_range[0] != 0:
                record(f"animation {a['name']} starts at frame 0", "failed",
                       f"starts at frame {act.frame_range[0]:g}: glTF times keys from frame 0, so the clip would run {act.frame_range[1] / fps:.3f} s and hitch when it loops")
            closes = True
            if a.get("loop"):
                # A loop must end where it starts: every animated value (object or bone) is the same at the last frame
                # as at the first; for an Euler rotation a whole number of turns counts as the same.
                tau = 2 * 3.141592653589793
                turn = lambda d: min(abs(d) % tau, tau - abs(d) % tau)  # noqa: E731
                f0, f1 = act.frame_range
                closes = all((turn if "rotation_euler" in fc.data_path else abs)(fc.evaluate(f1) - fc.evaluate(f0)) < 1e-4
                             for fc in action_fcurves(act))
            record(f"animation {a['name']}", "passed" if ok and closes else "failed",
                   f"{secs:.3f} s at {fps} fps (brief {a['seconds']} s)" + ("; loops cleanly" if a.get("loop") and closes else "; does NOT end where it starts" if a.get("loop") else ""))

    rig_checks(names, spec)

    # 2. Size and placement, in Blender's Z-up metres (meshes only: marker nodes have no size).
    size, low = world_size(meshes)
    tol = spec.get("size_tolerance", 0.01)
    if kind == "import" and "fit" in spec:
        fit = spec["fit"]
        got = max(size) if fit.get("axis", "largest") == "largest" else size["xyz".index(fit["axis"])]
        record("size", "passed" if abs(got - fit["meters"]) <= tol else "failed",
               f"{size} m; {fit.get('axis', 'largest')} = {got} m, brief {fit['meters']} m (+-{tol})")
    else:
        want = spec["size_m"]
        ok = all(abs(size[i] - want[i]) <= tol for i in range(3))
        record("size", "passed" if ok else "failed", f"{size} m, brief {want} m (+-{tol})")
    record("on the ground", "passed" if abs(low[2]) <= 0.001 else "failed", f"lowest point z = {low[2]} m (origin at the bottom)")

    # 3. Budgets (upstream mesh_stats plus our own counts).
    stats = mesh_stats.run(objects=meshes)
    tris = tri_count(meshes)
    mats = {m.name for n in meshes for m in bpy.data.objects[n].data.materials if m}
    images = [i for i in bpy.data.images if i.users and i.source == "FILE"]
    record("triangles", "passed" if tris <= budget["tris"] else "failed", f"{tris} (budget {budget['tris']})")
    record("materials", "passed" if len(mats) <= budget["materials"] else "failed", f"{len(mats)} {sorted(mats)} (budget {budget['materials']})")
    record("textures", "passed" if len(images) <= budget["textures"] else "failed", f"{len(images)} (budget {budget['textures']})")

    # 4. Upstream geometry gate.
    qa = qa_check.run(objects=meshes, profile=spec.get("qa_profile", "game"))
    detail = f"{len(qa['errors'])} error(s), {len(qa['warnings'])} warning(s)"
    if qa["errors"] or qa["warnings"]:
        detail += ": " + "; ".join((qa["errors"] + qa["warnings"])[:6])
    record("geometry (upstream qa_check)", "passed" if qa["pass"] else "failed", detail)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, spec["name"] + ".blend"), compress=True)

    # 5. Review images, in a separate process: upstream renders them with Workbench, which needs OpenGL (a GPU or
    # Mesa's software EGL). Without it Blender can crash outright, so a crash or a timeout here is "unverified", never
    # a failed build and never a pass.
    blend = os.path.join(out, spec["name"] + ".blend")
    for mode in (() if args.no_review else ("solid", "wire")):
        target = os.path.join(out, f"review-{mode}.png")
        try:
            me = os.path.abspath(__file__)
            cmd = ([bpy.app.binary_path, "-b", "--factory-startup", "--python-exit-code", "1", "-P", me, "--"]
                   if IN_APP else [sys.executable, me])
            run = subprocess.run(cmd + ["--review", blend, target, mode], capture_output=True, text=True, timeout=300)
            okp = run.returncode == 0 and os.path.exists(target) and os.path.getsize(target) > 1000
            why = (run.stderr or run.stdout).strip().splitlines()[-1:] if not okp else []
            record(f"review images ({mode})", "passed" if okp else "unverified",
                   f"{os.path.relpath(target)} rendered; a person still has to look at it" if okp
                   else f"could not render here (exit {run.returncode}): {' '.join(why)[:200]}")
        except subprocess.TimeoutExpired:
            record(f"review images ({mode})", "unverified", "render timed out after 300 s")

    # 6. Export with the plain glTF preset.
    exp = export_asset.run(preset=spec.get("export_preset", "gltf"), objects=names, out=glb)
    f = exp["files"][0] if exp.get("files") else {}
    summary = f.get("summary", {})
    record("export", "passed" if exp["ok"] else "failed", f"{os.path.relpath(glb)} {f.get('kb')} KB, summary {summary}")
    record("file size", "passed" if f.get("kb", 1e9) <= budget["kb"] else "failed", f"{f.get('kb')} KB (budget {budget['kb']} KB)")
    exts = summary.get("extensions") or summary.get("extensionsUsed") or []
    record("no compression extensions", "passed" if not exts else "failed", f"extensions used: {exts or 'none'}")

    # 7. Fresh import: the .glb, opened in an empty scene, has the same triangles and size.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    bpy.context.scene.frame_set(0)  # an animated asset is measured in its rest pose, at the start of its clip
    # (The importer adds a hidden bone-display mesh for a rig, in a "glTF_not_exported" collection: not part of the asset.)
    imported = [o.name for o in bpy.data.objects if o.type == "MESH" and not any(c.name.startswith("glTF_not_exported") for c in o.users_collection)]
    itris = tri_count(imported)
    isize, _ = world_size(imported)
    okr = itris == tris and all(abs(isize[i] - size[i]) <= 0.001 for i in range(3))
    record("fresh import", "passed" if okr else "failed", f"{len(imported)} mesh(es), {itris} triangles, size {isize} m")
    if "rig" in spec:
        back_rigs = [o for o in bpy.data.objects if o.type == "ARMATURE"]
        nb = len(back_rigs[0].data.bones) if back_rigs else 0
        okk = summary.get("skins") == 1 and len(back_rigs) == 1 and nb == len(bpy.data.armatures[0].bones)
        record("rig in the .glb", "passed" if okk and nb > 0 else "failed", f"{summary.get('skins')} skin(s) in the file; re-imported {len(back_rigs)} armature(s) with {nb} bones")
    for a in wanted:
        clip = [x for x in bpy.data.actions if a["name"] in x.name]
        exported = a["name"] in (summary.get("animation_names") or [])
        secs = (clip[0].frame_range[1] - clip[0].frame_range[0]) / bpy.context.scene.render.fps if clip else 0
        okc = exported and clip and abs(secs - a["seconds"]) <= 1e-3
        record(f"animation {a['name']} in the .glb", "passed" if okc else "failed",
               f"in the export summary: {exported}; re-imported as {[x.name for x in clip]} lasting {secs:.3f} s")
    if nodes:
        back = {o.name: [round(v, 4) for v in o.matrix_world.translation] for o in bpy.data.objects if o.type == "EMPTY"}
        wrong = [n for n, p in nodes.items() if n not in back or any(abs(back[n][i] - p[i]) > 0.001 for i in range(3))]
        record("marker and prop nodes", "failed" if wrong else "passed",
               f"missing or moved: {wrong}" if wrong else f"{len(nodes)} nodes in the .glb at their planned places: {sorted(nodes)}")
    return finish(spec, out, started, nodes, notes, {"size_m": size, "tris": tris, "mesh_stats": stats, "glb": os.path.relpath(glb),
                                                    "animations": wanted})


def finish(spec, out, started, nodes, notes, built):
    report = {
        "asset": spec["name"], "kind": spec.get("kind", "build"), "blender": bpy.app.version_string,
        "seconds": round(time.time() - started, 1), "checks": checks, "nodes": nodes, "notes": notes,
        "upstream": json.load(open(os.path.join(HERE, "upstream.lock.json"))),
        **(built or {}),
    }
    json.dump(report, open(os.path.join(out, "report.json"), "w"), indent=2, default=str)
    failed = [c for c in checks if c["result"] == "failed"]
    unverified = [c for c in checks if c["result"] == "unverified"]
    print(f"\n{len(checks)} checks: {len(failed)} failed, {len(unverified)} unverified. Report: {os.path.relpath(out)}/report.json")
    return 1 if failed else 0


def review(blend, target, mode):
    # Child process: open the saved .blend and let upstream render the contact sheet straight to `target`.
    bpy.ops.wm.open_mainfile(filepath=blend)
    names = [o.name for o in bpy.data.objects if o.type == "MESH"]
    shot = review_shots.run(objects=names, out=target, mode=mode, res=384)
    print(json.dumps(shot, default=str))
    return 0 if os.path.exists(target) else 1


if __name__ == "__main__":
    if len(ARGS) == 4 and ARGS[0] == "--review":
        sys.exit(review(*ARGS[1:4]))
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        sys.exit(1)
