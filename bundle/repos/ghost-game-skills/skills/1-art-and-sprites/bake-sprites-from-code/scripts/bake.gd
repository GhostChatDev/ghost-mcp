extends SceneTree
## Bakes a figure SCENE (2D or 3D, built by code or not) into sprite frames: one camera, one scale, one canvas, transparent.
##   xvfb-run -a godot --rendering-driver opengl3 -s bake.gd -- figure_baker.tscn OUT [height=170] [only=idle,walk]
## Writes OUT/frames/<clip>_NN.png + clips.json, the same as bake.py: check them with check_bake.py, pack with sprite-sheet-packer.
##
## The scene's root script offers (foot point = the node's origin, the figure looks to the right, +x):
##   bake_height() -> float            its height in its own units (2D: pixels, y down; 3D: metres, y up)
##   bake_clips()  -> Dictionary       name: {frames: [pose Dictionaries of numbers], ticks: [60 = 1 s], loop: bool,
##                                     from: clip before, travel: forward per tick in figure heights, hit: [..], planted: [[..]]}
##   bake_apply(pose, move)            called EVERY tick: set the pose, simulate hair and cloth; move = the ground covered
##   bake_points() -> Dictionary       name: Vector2 or Vector3 from the foot, for hands, tools, feet (may be empty)

const K := 3                  # rendered this many times larger, made smaller once
const ROOM := Vector2(4.2, 2.7)   # the big render picture, in figure heights
const UNDER := 0.55
const PREROLL := 40
const WARM := 2


func _initialize() -> void:
	_bake.call_deferred()


static func mix_pose(a: Dictionary, b: Dictionary, k: float) -> Dictionary:
	var out := {}
	for n in b:
		out[n] = lerpf(a[n], b[n], k)
	return out


## Premultiplied picture -> straight colour, K times smaller: average first, divide by alpha afterwards. Returns
## [image of the used part, foot in that image].
static func shrink(big: Image, foot: Vector2i) -> Array:
	big.convert(Image.FORMAT_RGBA8)
	var r := big.get_used_rect()
	var x0 := r.position.x / K
	var y0 := r.position.y / K
	var w := (r.end.x + K - 1) / K - x0
	var h := (r.end.y + K - 1) / K - y0
	var src := big.get_data()
	var bw := big.get_width()
	var dst := PackedByteArray()
	dst.resize(w * h * 4)
	for y in h:
		for x in w:
			var cr := 0
			var cg := 0
			var cb := 0
			var ca := 0
			for j in K:
				var at := (((y0 + y) * K + j) * bw + (x0 + x) * K) * 4
				for i in K:
					cr += src[at]
					cg += src[at + 1]
					cb += src[at + 2]
					ca += src[at + 3]
					at += 4
			if ca < 6 * K * K:
				continue
			var o := (y * w + x) * 4
			dst[o] = mini(255, (cr * 255 + ca / 2) / ca)
			dst[o + 1] = mini(255, (cg * 255 + ca / 2) / ca)
			dst[o + 2] = mini(255, (cb * 255 + ca / 2) / ca)
			dst[o + 3] = (ca + K * K / 2) / (K * K)
	return [Image.create_from_data(w, h, false, Image.FORMAT_RGBA8, dst), foot / K - Vector2i(x0, y0)]


func _fail(text: String) -> void:
	printerr(text)
	quit(1)


func _bake() -> void:
	var args: Array = Array(OS.get_cmdline_user_args())
	if args.size() < 2 or DisplayServer.get_name() == "headless":
		return _fail("use: xvfb-run -a godot --rendering-driver opengl3 -s bake.gd -- figure.tscn OUT  (not --headless)")
	var height := 170
	var only: PackedStringArray = []
	for a in args.slice(2):
		if a.begins_with("height="):
			height = int(a.get_slice("=", 1))
		elif a.begins_with("only="):
			only = a.get_slice("=", 1).split(",")
	var path: String = args[0]
	if not (path.is_absolute_path() or path.begins_with("res://")):
		path = (get_script() as Script).resource_path.get_base_dir().path_join(path)
	var packed := load(path) as PackedScene
	if packed == null:
		return _fail("cannot load the scene " + path)
	var fig: Node = packed.instantiate()
	var view := SubViewport.new()
	view.size = Vector2i(int(ROOM.x * height), int(ROOM.y * height)) * K
	view.transparent_bg = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.msaa_3d = Viewport.MSAA_4X
	view.own_world_3d = true
	root.add_child(view)
	view.add_child(fig)
	var foot := Vector2i(view.size.x / 2, int((ROOM.y - UNDER) * height) * K)
	var tall: float = fig.bake_height()
	var cam: Camera3D = null
	if fig is Node3D:                                   # a side view that never moves
		cam = Camera3D.new()
		cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		cam.size = ROOM.y * tall
		cam.position = Vector3(0, (foot.y - view.size.y * 0.5) / (height * K) * tall, 10.0 * tall)
		cam.far = 40.0 * tall
		view.add_child(cam)
		cam.make_current()
		if fig.find_children("*", "Light3D", true, false).is_empty():
			var sun := DirectionalLight3D.new()
			sun.light_color = Color(1.0, 0.93, 0.82)
			sun.rotation_degrees = Vector3(-45, 30, 0)
			view.add_child(sun)
	else:
		fig.position = Vector2(foot)
		fig.scale = Vector2.ONE * height * K / tall
	var clips: Dictionary = fig.bake_clips()
	var names: Array = clips.keys() if only.is_empty() else Array(only)
	var baked := {}
	for name in names:
		var clip: Dictionary = clips[name]
		var frames: Array = clip.frames
		if frames.size() != clip.ticks.size():
			return _fail("%s: %d poses but %d tick numbers" % [name, frames.size(), clip.ticks.size()])
		var before: Dictionary = clips[clip.from] if clip.has("from") else clip
		var move := Vector2(clip.get("travel", 0.0) * tall, 0)
		var prev: Dictionary = before.frames[-1]
		for i in PREROLL:
			fig.bake_apply(prev, Vector2(before.get("travel", 0.0) * tall, 0))
		if clip.loop:
			prev = frames[-1]
		var rounds: int = WARM + 1 if clip.loop else 1
		baked[name] = []
		for r in rounds:
			for i in frames.size():
				var goal: Dictionary = frames[i]
				var n := int(clip.ticks[i])
				for s in range(1, n + 1):
					fig.bake_apply(mix_pose(prev, goal, float(s) / n), move)
				prev = goal
				if r < rounds - 1:
					continue
				await process_frame
				await RenderingServer.frame_post_draw
				var points := {}
				var got: Dictionary = fig.bake_points()
				for k in got:
					var p: Vector2 = (cam.unproject_position(got[k]) - Vector2(foot)) / K if cam else got[k] * (height / tall)
					points[k] = [snappedf(p.x, 0.01), snappedf(p.y, 0.01)]
				var big := view.get_texture().get_image()
				var used := big.get_used_rect()
				if used.size == Vector2i.ZERO:
					return _fail("%s frame %d: nothing was drawn" % [name, i])
				if used.position.x == 0 or used.position.y == 0 or used.end.x == big.get_width() or used.end.y == big.get_height():
					return _fail("%s frame %d: the figure leaves the render picture; make ROOM larger" % [name, i])
				baked[name].append(shrink(big, foot) + [points])
	# one canvas for every frame of every clip, mirrorable round the foot
	var half := 0
	var up := 0
	var down := 0
	for name in names:
		for f in baked[name]:
			var img: Image = f[0]
			var at: Vector2i = f[1]
			var u := img.get_used_rect()
			half = maxi(half, maxi(at.x - u.position.x, u.end.x - at.x))
			up = maxi(up, at.y - u.position.y)
			down = maxi(down, u.end.y - at.y)
	half += 2
	var size := Vector2i(half * 2, up + down + 4)
	var feet := Vector2i(half, up + 2)
	var out: String = args[1].path_join("frames")
	DirAccess.make_dir_recursive_absolute(out)
	var data := {"feet": [feet.x, feet.y], "height": height, "dark_line": true, "clips": {}}   # the shader draws a black line
	for name in names:
		var clip: Dictionary = clips[name]
		var points: Array = []
		for i in baked[name].size():
			var f: Array = baked[name][i]
			var canvas := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
			var u: Rect2i = f[0].get_used_rect()
			canvas.blit_rect(f[0], u, u.position + feet - f[1])
			canvas.fix_alpha_edges()                     # colour under the empty pixels, so filtering finds no black
			canvas.save_png(out.path_join("%s_%02d.png" % [name, i]))
			points.append(f[2])
		var rec := {"ticks": clip.ticks, "loop": clip.loop, "points": points}
		for k in ["hit", "planted", "air"]:
			if clip.has(k):
				rec[k] = clip[k]
		if clip.get("travel", 0.0) > 0:
			var total := 0.0
			for t in clip.ticks:
				total += t
			rec["travel"] = clip.travel * height
			rec["cycle"] = clip.travel * total * height
		data.clips[name] = rec
	var file := FileAccess.open(out.path_join("clips.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(data))
	file.close()
	print("%s: clips %s, canvas %s, feet at %s" % [out, ", ".join(PackedStringArray(names)), size, feet])
	quit(0)
