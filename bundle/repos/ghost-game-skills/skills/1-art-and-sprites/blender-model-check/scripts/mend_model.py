#!/usr/bin/env python3.13
"""Mends what can be mended safely, writes a new .glb and checks it again. The old file stays as it is.
  python3.13 mend_model.py MODEL.glb NEW.glb [--tall 1.8] [the words of check_model.py]
Mends: size left on parts, wrong height (with --tall), feet and middle to zero, parts inside out, triangles twice or without area,
loose points, dots in names. Does not mend: holes, floating parts, too many triangles; those need a decision.
Models with bones, clips or shape keys keep their points as they are: only names are mended there."""
import os, sys
from check_model import bpy, check, gather, load, options, quiet, report, study
import bmesh
import numpy as np
from mathutils import Matrix, Vector


def mend(objects, tall=None):
    done = []; scene = bpy.data.objects
    for o in scene:
        new = "".join("_" if c in "./:@" else c for c in o.name)
        if new != o.name: done.append(f"name {o.name} is now {new}"); o.name = new
    if any(o.type == "ARMATURE" for o in scene) or bpy.data.actions or any(o.data.shape_keys for o in objects): print("It has bones, clips or shape keys: its points stay as they are."); return done
    # Every part keeps its turning point and its turn, but the size goes into its points
    g = gather(objects); high = float(g["high"][2] - g["low"][2]); grow = tall / high if tall and high > 0 and abs(high - tall) > tall * 0.002 else 1.0
    middle = (g["low"] + g["high"]) / 2; wide = max(g["high"][:2] - g["low"][:2]); off = max(abs(middle[:2])) > wide * 0.5; feet = abs(g["low"][2]) > max(0.002, high * 0.01)
    shift = Matrix.Scale(grow, 4) @ Matrix.Translation((-middle[0] if off else 0, -middle[1] if off else 0, -g["low"][2] if feet or grow != 1 else 0))
    if grow != 1: done.append(f"{grow:.4g} times as large: {high:.3g} m is now {tall:.3g} m")
    if off: done.append("moved to the middle")
    if feet: done.append("feet at zero")
    for o in objects:
        if o.data.users > 1: o.data = o.data.copy()
        for m in [m for m in o.modifiers]:
            with bpy.context.temp_override(object=o, active_object=o):
                try: bpy.ops.object.modifier_apply(modifier=m.name)
                except RuntimeError: o.modifiers.remove(m)
    old = {o: shift @ o.matrix_world for o in scene}; order = sorted(scene, key=lambda o: len([1 for _ in iter_parents(o)])); sized = 0
    for o in order:
        place, turn, size = old[o].decompose(); new = Matrix.Translation(place) @ turn.to_matrix().to_4x4()
        if o.parent is None and o.type == "MESH" and (off or feet) and not o.children: new = Matrix.Translation(Vector((0, 0, 0))) @ turn.to_matrix().to_4x4()
        if o.type == "MESH":
            sized += max(abs(x / grow - 1) for x in size) > 1e-3 or old[o].determinant() < 0
            rest = new.inverted() @ old[o]; o.data.transform(rest)
            if rest.determinant() < 0: o.data.flip_normals()
        o.matrix_parent_inverse = Matrix(); o.matrix_world = new; bpy.context.view_layer.update()
    if sized: done.append(f"size put into the points of {sized} parts")
    # Turn round what is inside out, and take away what nobody can see
    turned = gone = 0
    for o in objects:
        g = study(gather([o])); wrong = set(g["inside_out"]); b = bmesh.new(); b.from_mesh(o.data); before = len(b.faces) + len(b.verts)
        bmesh.ops.dissolve_degenerate(b, dist=g["size"] * 1e-6, edges=b.edges[:])
        seen = {}; size = g["size"] * 1e-5; spot = lambda v: tuple(round(x / size) for x in v.co)
        bmesh.ops.delete(b, geom=[f for f in b.faces if seen.setdefault(tuple(sorted(map(spot, f.verts))), f) is not f], context="FACES")
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS"); gone += before - len(b.faces) - len(b.verts)
        if wrong or g["against"]:
            bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=size); bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); turned += max(1, len(wrong))
            b.to_mesh(o.data); o.data.update()
            for name in ("custom_normal", "sharp_edge"):
                if name in o.data.attributes: o.data.attributes.remove(o.data.attributes[name])
            o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=0.6)
            still = set(study(gather([o]))["inside_out"])                                  # open sheets: the sky decides, not Blender
            if still:
                g = study(gather([o])); bad = {i for i in g["use"].tolist() if g["piece"][i] in still}; o.data.calc_loop_triangles()
                faces = {o.data.loop_triangles[i].polygon_index for i in bad}; b.free(); b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); bmesh.ops.reverse_faces(b, faces=[b.faces[i] for i in faces]); b.to_mesh(o.data)
        else: b.to_mesh(o.data)
        b.free(); o.data.update()
    if turned: done.append(f"{turned} parts turned right side out (their soft and hard edges were made anew, at 34 degrees)")
    if gone: done.append(f"{gone} useless points and faces taken away")
    return done


def iter_parents(o):
    while o.parent: o = o.parent; yield o


if __name__ == "__main__":
    rest, o = options(sys.argv[1:])
    if len(rest) != 2 or not rest[1].endswith(".glb"): sys.exit(__doc__)
    if os.path.abspath(rest[0]) == os.path.abspath(rest[1]): sys.exit("Give the new file another name: the old one stays")
    objects = load(rest[0], merge=True)
    if not objects: sys.exit("There is no visible model in this file")
    before = sum(k == "MEND" for k, _, _ in check(objects, "x", **o)[0]); done = mend(objects, o["tall"])
    os.makedirs(os.path.dirname(os.path.abspath(rest[1])), exist_ok=True)
    for a in bpy.data.armatures: a.pose_position = "POSE"  # measured at rest, saved with its moves
    with quiet(): bpy.ops.export_scene.gltf(filepath=os.path.abspath(rest[1]), export_format="GLB", export_yup=True, export_apply=False)
    print("Mended:" if done else "Nothing to mend by itself."); [print(f"  {x}") for x in done]
    after = report(rest[1], os.path.dirname(os.path.abspath(rest[1])), o); print(f"Faults: {before} before, {after} now"); sys.exit(1 if after else 0)
