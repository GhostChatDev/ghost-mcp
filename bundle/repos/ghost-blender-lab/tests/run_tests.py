"""Pipeline tests: every case breaks one thing in a copy of an example asset and requires the matching check to fail;
the "good" cases require a clean pass. Run with the Python that has bpy (the same one build.sh uses):

    .venv-blender/bin/python tests/run_tests.py

Review images are skipped (--no-review) to keep it quick; the asset workflow renders them.
"""
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAKE = os.path.join(ROOT, "tools", "blender", "make_asset.py")
SRC = os.path.join(ROOT, "assets-src", "blender")


def run_asset(folder, out):
    p = subprocess.run([sys.executable, MAKE, folder, "--out", out, "--no-review"], capture_output=True, text=True, timeout=600)
    try:
        report = json.load(open(os.path.join(out, "report.json")))
    except FileNotFoundError:
        report = {"checks": [], "crash": (p.stderr or p.stdout)[-600:]}
    return p.returncode, report


def copy_asset(name, tmp):
    dst = os.path.join(tmp, name)
    shutil.copytree(os.path.join(SRC, name), dst)
    return dst


def edit_json(path, change):
    data = json.load(open(path))
    change(data)
    json.dump(data, open(path, "w"), indent=2)


def plan_edit(change):
    return lambda d: edit_json(os.path.join(d, "blockout.json"), change)


def asset_edit(change):
    return lambda d: edit_json(os.path.join(d, "asset.json"), change)


def add_piece(piece):
    return plan_edit(lambda p: p["pieces"].append(piece))


def taller_crate(d):
    path = os.path.join(d, "build.py")
    code = open(path).read()
    open(path, "w").write(code.replace("cy - 0.05, cy + 0.05, 0.0, 0.8, 1)", "cy - 0.05, cy + 0.05, 0.0, 0.9, 1)"))


def fresh_messy_model(d):
    # A different messy model (another seed), as if a new download arrived: the same import must make it game-ready.
    src = os.path.join(d, "source.glb")
    subprocess.run([sys.executable, os.path.join(ROOT, "tests", "make_messy_model.py"), src, "--seed", "11"],
                   capture_output=True, check=True, timeout=300)
    digest = hashlib.sha256(open(src, "rb").read()).hexdigest()
    edit_json(os.path.join(d, "asset.json"), lambda a: a["source"].update(sha256=digest))


def build_edit(old, new):
    def change(d):
        path = os.path.join(d, "build.py")
        code = open(path).read()
        assert old in code, old
        open(path, "w").write(code.replace(old, new))
    return change


CASES = [
    # (name, asset, change, check that must fail, or None for "everything passes")
    ("crate as it is", "supply-crate", None, None),
    ("crate 10 cm taller than its brief", "supply-crate", taller_crate, "size"),
    ("arena as planned", "arena-blockout", None, None),
    ("piece outside the bounds", "arena-blockout",
     add_piece({"id": "far", "type": "cover", "shape": "box", "at": [5.5, 0], "size": [2, 1, 1], "on": "floor"}), "plan: in bounds"),
    ("piece off the grid", "arena-blockout",
     add_piece({"id": "odd", "type": "cover", "shape": "box", "at": [0.1, 0], "size": [1, 1, 1], "on": "floor"}), "plan: on the grid"),
    ("piece standing on nothing", "arena-blockout",
     add_piece({"id": "ghost", "type": "cover", "shape": "box", "at": [0, 0], "size": [1, 1, 1], "on": "missing"}), "plan: supported"),
    ("marker standing on the ramp", "arena-blockout",
     plan_edit(lambda p: p["markers"].append({"id": "lookout", "at": [3.5, 0], "on": "ramp"})), "plan: supported"),
    ("no goal marker", "arena-blockout",
     plan_edit(lambda p: p.update(markers=[m for m in p["markers"] if m["id"] != "goal"])), "plan: markers"),
    ("prop slot for an asset that does not exist", "arena-blockout",
     plan_edit(lambda p: p["props"].append({"asset": "golden-throne", "at": [0, 0], "on": "floor"})), "plan: prop assets exist"),
    ("two blocks sharing faces (z-fighting)", "arena-blockout",
     add_piece({"id": "platform_copy", "type": "platform", "shape": "box", "at": [3.5, 2.5], "size": [3, 3, 1], "on": "floor"}),
     "geometry (upstream qa_check)"),
    ("gem with its Idle loop", "spin-gem", None, None),
    ("animation shorter than its brief", "spin-gem", asset_edit(lambda a: a["animations"][0].update(seconds=3)), "animation Idle"),
    ("loop that does not end where it starts", "spin-gem",
     build_edit("ob.rotation_euler = (0, 0, 2 * math.pi * u)", "ob.rotation_euler = (0, 0, math.pi * u)"), "animation Idle"),
    ("keys from frame 1 (a clip one frame too long)", "spin-gem",
     build_edit("scene.frame_start, scene.frame_end = 0, LOOP_FRAMES\n    for f in range(0, 1 + LOOP_FRAMES, 6):\n        u = f / LOOP_FRAMES",
                "scene.frame_start, scene.frame_end = 1, 1 + LOOP_FRAMES\n    for f in range(1, 2 + LOOP_FRAMES, 6):\n        u = (f - 1) / LOOP_FRAMES"),
     "animation Idle starts at frame 0"),
    ("scout rigged, with Idle, Walk and Run", "scout", None, None),
    ("a body part bound to no bone", "scout",
     build_edit('groups[bone].add([index_of[v]], 1.0, "REPLACE")', 'groups[bone].add([index_of[v]], 1.0, "REPLACE") if bone != "head" else None'), "skinning"),
    ("more bones than the budget", "scout", asset_edit(lambda a: a["budget"].update(bones=6)), "rig"),
    ("a walk cycle that does not end where it starts", "scout",
     build_edit("s, b = math.sin(2 * math.pi * u), 0.5 * (1 - math.cos(4 * math.pi * u))", "s, b = math.sin(1.8 * math.pi * u), 0.5 * (1 - math.cos(4 * math.pi * u))"),
     "animation Walk"),
    ("rock as recorded", "lumpy-rock", None, None),
    ("a different messy model, same import", "lumpy-rock", fresh_messy_model, None),
    ("source with no licence recorded", "lumpy-rock", asset_edit(lambda a: a["source"].pop("licence")), "source recorded"),
    ("source file changed after it was pinned", "lumpy-rock", asset_edit(lambda a: a["source"].update(sha256="0" * 64)), "source file"),
    ("too many triangles and reduction turned off", "lumpy-rock", asset_edit(lambda a: a.update(decimate=False)), "face limit"),
]


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, asset, change, must_fail) in enumerate(CASES, 1):
            case_dir = os.path.join(tmp, f"case{i}")
            os.makedirs(case_dir)
            folder = copy_asset(asset, case_dir)
            if change:
                change(folder)
            code, report = run_asset(folder, os.path.join(case_dir, "out"))
            failed = [c["check"] for c in report["checks"] if c["result"] == "failed"]
            if must_fail is None:
                ok = code == 0 and not failed and report["checks"]
                why = "all checks passed" if ok else f"failed: {failed or report.get('crash')}"
            else:
                ok = code != 0 and must_fail in failed
                why = f"'{must_fail}' failed as it must" if ok else f"'{must_fail}' did not fail (failed: {failed}, exit {code}) {report.get('crash', '')}"
            print(f"{'PASS' if ok else 'FAIL'}: {i:2}. {name}: {why}", flush=True)
            bad += not ok
    print(f"\n{len(CASES) - bad} of {len(CASES)} pipeline tests passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
