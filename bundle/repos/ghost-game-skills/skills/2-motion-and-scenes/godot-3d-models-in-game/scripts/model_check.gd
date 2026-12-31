extends RefCounted
## Loads a .glb while the game runs, says what is wrong with it in plain words, and gives it a body to bump into.
##   const Model := preload("res://model_check.gd")
##   var got := Model.load_glb("res://hero.glb")        # {"node": Node3D or null, "facts": {...}, "faults": [...]}
## From the command line:   godot --headless -s demo.gd -- check /full/path/hero.glb
## For a game that ships its own models the editor's import is better (small, fast, compressed). This way is for tests,
## for models that players bring, and for a look at a new file without opening the editor.

const LOOPS: PackedStringArray = ["idle", "walk", "run", "fall", "swim", "fly"]    # clips with these words go round


static func load_glb(path: String, tall: Vector2 = Vector2(0.3, 4.0), triangles: int = 20000) -> Dictionary:
	var out := {"node": null, "facts": {}, "faults": PackedStringArray()}
	var state := GLTFState.new()
	var doc := GLTFDocument.new()
	var node: Node3D
	if path.begins_with("res://") and not FileAccess.file_exists(path) and ResourceLoader.exists(path):
		node = (load(path) as PackedScene).instantiate()     # an exported game: the raw file stays at home, Godot's import is in it
	else:
		var err := doc.append_from_file(ProjectSettings.globalize_path(path), state)
		if err != OK:
			out.faults.append("%s cannot be read: %s" % [path, error_string(err)])
			return out
		node = doc.generate_scene(state)
	if node == null:
		out.faults.append("%s has no scene inside" % path)
		return out
	out.node = node
	_real_meshes(node)
	var box := AABB()
	var names := {}
	var counted := 0
	var surfaces := 0
	var bare := 0
	var clear := 0
	for m: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		var place := _place_in(m, node)
		box = place * m.get_aabb() if box.size == Vector3.ZERO else box.merge(place * m.get_aabb())
		for s: int in m.mesh.get_surface_count():
			var a := m.mesh.surface_get_arrays(s)
			var index: Variant = a[Mesh.ARRAY_INDEX]
			counted += (index.size() if index != null and index.size() > 0 else a[Mesh.ARRAY_VERTEX].size()) / 3
			surfaces += 1
			var look := m.get_active_material(s)
			if look == null:
				bare += 1
			else:
				names[look.resource_name if look.resource_name != "" else str(look.get_rid())] = true
				clear += int(look is BaseMaterial3D and look.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED)
	var bones := 0
	for k: Skeleton3D in node.find_children("*", "Skeleton3D", true, false):
		bones += k.get_bone_count()
	var player := node.find_child("AnimationPlayer", true, false) as AnimationPlayer
	var clips := {}
	if player != null:
		_names(player)
		for clip: String in player.get_animation_list():
			var anim := player.get_animation(clip)
			for word: String in LOOPS:                       # .glb has no word for "goes round": we set it by name
				if word in clip.to_lower():
					anim.loop_mode = Animation.LOOP_LINEAR
			clips[clip] = snappedf(anim.length, 0.01)
	out.facts = {"height_m": snappedf(box.size.y, 0.01), "feet_y_m": snappedf(box.position.y, 0.01), "middle_m": Vector2(box.get_center().x, box.get_center().z).snappedf(0.01), "triangles": counted, "surfaces": surfaces,
		"materials": names.keys(), "bones": bones, "clips": clips, "ground_speed": {}}
	var bad: PackedStringArray = out.faults
	if surfaces == 0:
		bad.append("there is no mesh in it: was only a part selected when it was exported?")
		return out
	if box.size.y < tall.x or box.size.y > tall.y:
		bad.append("it is %.2f m tall, expected %.1f to %.1f: in Blender apply the scale (Ctrl+A), 1 unit = 1 m%s" % [box.size.y, tall.x, tall.y, ". 100 times too big: made in cm" if box.size.y > 50.0 else ""])
	if absf(box.position.y) > box.size.y * 0.04:
		bad.append("its lowest point is at %.2f m, not at 0: put the origin between the feet, or it floats or sinks" % box.position.y)
	if maxf(absf(box.get_center().x), absf(box.get_center().z)) > box.size.y * 0.2:
		bad.append("it stands beside its origin (%s m): it will turn around a point outside of itself" % out.facts.middle_m)
	if bare > 0:
		bad.append("%d of %d surfaces have no material and will be white" % [bare, surfaces])
	if clear > 0:
		bad.append("%d surfaces are see-through: sorting faults and slow on phones. Meant? Else set alpha to opaque" % clear)
	if surfaces > 8:
		bad.append("%d surfaces = %d draw calls for one figure: join meshes with the same material" % [surfaces, surfaces])
	if counted > triangles:
		bad.append("%d triangles, the budget is %d" % [counted, triangles])
	if bones > 0 and clips.is_empty():
		bad.append("it has bones but no clips: in Blender push every action down to an own NLA track before the export")
	if player != null:
		for clip: String in clips:
			if player.get_animation(clip).loop_mode != Animation.LOOP_NONE:
				var speed := _ground_speed(node, player, clip)
				if speed > 0.05:
					out.facts.ground_speed[clip] = snappedf(speed, 0.01)
	return out


## "walk-loop" from Blender is "walk" and goes round: the editor's import does the same, so code is alike for both ways.
static func _names(player: AnimationPlayer) -> void:
	for shelf: StringName in player.get_animation_library_list():
		var clips: AnimationLibrary = player.get_animation_library(shelf)
		for clip: StringName in clips.get_animation_list():
			var short := String(clip).trim_suffix("-loop").trim_suffix("_loop")
			if short == String(clip) or short == "": continue
			clips.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
			if not clips.has_animation(short): clips.rename_animation(clip, short)


## Started without a project Godot counts as an editor and gives import meshes, which nothing draws. Here they become real ones.
static func _real_meshes(node: Node3D) -> void:
	for old: Node3D in node.find_children("*", "ImporterMeshInstance3D", true, false):
		var new := MeshInstance3D.new()
		new.transform = old.transform
		new.mesh = old.mesh.get_mesh()
		new.skin = old.skin
		old.replace_by(new)
		new.name = old.name
		new.skeleton = old.skeleton_path
		old.free()


static func _place_in(n: Node3D, top: Node3D) -> Transform3D:
	var t := Transform3D.IDENTITY
	while n != top:
		t = n.transform * t
		n = n.get_parent_node_3d()
	return t


## How fast a foot runs back over the ground in this clip. Move the figure at exactly this speed and the feet do not slide.
static func _ground_speed(node: Node3D, player: AnimationPlayer, clip: String) -> float:
	var k := node.find_children("*", "Skeleton3D", true, false)
	if k.is_empty():
		return 0.0
	var skeleton: Skeleton3D = k[0]
	var foot := -1
	var moved := {}                                          # a root bone on the floor is lower than any foot, but it does not step
	var feet := false
	for t: int in player.get_animation(clip).get_track_count():
		var b := skeleton.find_bone(player.get_animation(clip).track_get_path(t).get_concatenated_subnames())
		if b >= 0 and player.get_animation(clip).track_get_type(t) == Animation.TYPE_ROTATION_3D: moved[b] = true
	for b: int in skeleton.get_bone_count():
		feet = feet or "foot" in skeleton.get_bone_name(b).to_lower()
	for b: int in skeleton.get_bone_count():                 # the lowest bone in rest: a foot by name, else one that hangs on a bone that turns
		if feet and not "foot" in skeleton.get_bone_name(b).to_lower(): continue
		if not feet and not moved.has(skeleton.get_bone_parent(b)): continue
		if foot < 0 or skeleton.get_bone_global_rest(b).origin.y < skeleton.get_bone_global_rest(foot).origin.y:
			foot = b
	if foot < 0: return 0.0
	var anim := player.get_animation(clip)
	var at: Array[Vector3] = []
	for i: int in 41:
		var time := anim.length * i / 40.0
		for t: int in anim.get_track_count():                # sets the pose by hand: works before the figure is in the scene
			var bone := skeleton.find_bone(anim.track_get_path(t).get_concatenated_subnames())
			if bone >= 0 and anim.track_get_type(t) == Animation.TYPE_ROTATION_3D:
				skeleton.set_bone_pose_rotation(bone, anim.rotation_track_interpolate(t, time))
			elif bone >= 0 and anim.track_get_type(t) == Animation.TYPE_POSITION_3D:
				skeleton.set_bone_pose_position(bone, anim.position_track_interpolate(t, time))
		var here := Transform3D.IDENTITY                      # get_bone_global_pose() does not move outside of the scene tree
		var b := foot
		while b >= 0:
			here = skeleton.get_bone_pose(b) * here
			b = skeleton.get_bone_parent(b)
		at.append(here.origin)
	skeleton.reset_bone_poses()
	var low: float = at.map(func(v: Vector3) -> float: return v.y).min()
	var high: float = at.map(func(v: Vector3) -> float: return v.y).max()
	var speeds: Array[float] = []
	for i: int in 40:
		if maxf(at[i].y, at[i + 1].y) < low + (high - low) * 0.08:
			speeds.append(Vector2(at[i + 1].x - at[i].x, at[i + 1].z - at[i].z).length() / (anim.length / 40.0))
	speeds.sort()
	return speeds[speeds.size() / 2] if not speeds.is_empty() else 0.0


## A walking body: a capsule as tall as the figure, a bit slimmer than it, standing on y = 0. The figure becomes its child.
static func as_character(node: Node3D, facts: Dictionary, slim: float = 0.22) -> CharacterBody3D:
	var body := CharacterBody3D.new()
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.height = facts.height_m
	capsule.radius = facts.height_m * slim
	shape.shape = capsule
	shape.position.y = facts.height_m * 0.5
	body.add_child(shape)
	body.add_child(node)
	return body


## Things that stand still: walls and floors keep every triangle, small props get a simple hull.
static func as_static(node: Node3D, exact: bool) -> void:
	for m: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		if exact:
			m.create_trimesh_collision()
		else:
			m.create_convex_collision()
