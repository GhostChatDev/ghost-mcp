extends SceneTree
## Renders the test picture and MEASURES it. Needs a display (on a server: xvfb-run -a, --rendering-driver opengl3).
##   godot --path . -s scripts/picture.gd -- OUT_FOLDER [same]     "same" = break it on purpose: one shape, six colours.
##   one=weapon (or trail, bits, status) gives every row the first row's; no=trail leaves a layer out. All must FAIL.
const Panel_ = preload("res://scripts/panel.gd")
const PLACES := ["light", "middle", "dark"]
const W := 300
const H := 280
const EFFECT := ["trail", "weapon", "bits", "status"]

# The limits. A shape that fails is mended; a limit is not lowered to let it in.
const MIN_STEP := 0.20        # mean brightness step between effect pixels and the place around them
const MIN_EDGE := 0.60        # share of the outline pixels that step at least EDGE_STEP from the ring
const EDGE_STEP := 0.15
const MAX_WHITE := 0.020      # share of the panel that may be burnt white
const MAX_FOE := 0.45         # share of the foe the trail, weapon and bits may cover
const MAX_HERO := 0.34        # the same for the hero
const MAX_SAME := 0.45        # overlap (shared / joined area) of two black shapes
const MIN_LAYER := {"trail": 2000, "weapon": 500, "bits": 150, "status": 300}   # pixels of a layer rendered alone
const MAX_LAYER_SAME := {"trail": 0.6, "weapon": 0.8, "bits": 0.75, "status": 0.45}

var vp: SubViewport
var panel: Panel_
var bad: Array = []


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out: String = args[0] if args.size() > 0 else "user://picture"
	DirAccess.make_dir_recursive_absolute(out)
	var rows := Panel_.rows()
	if "same" in args:
		for r in rows:
			for key in ["trail", "weapon", "bits", "status"]:
				r[key] = rows[0][key]
			r.fall = rows[0].fall
			r.big = rows[0].big
	var gone := ""                      # no=trail: break it on purpose, a layer is not drawn
	for a: String in args:
		if a.begins_with("one="):       # one=weapon: every row takes the first row's weapon
			for r in rows:
				r[a.substr(4)] = rows[0][a.substr(4)]
		if a.begins_with("no="):
			gone = a.substr(3)
	vp = SubViewport.new()
	vp.size = Vector2i(W * 2, H * 2)     # drawn double and scaled down: smooth edges
	vp.transparent_bg = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(vp)
	panel = Panel_.new()
	panel.scale = Vector2(2, 2)
	vp.add_child(panel)

	var sheet := _sheet(rows.size(), 4)
	var grey := _sheet(rows.size(), 3)
	var bigs := _sheet(rows.size() / 2, 4)
	var shapes: Array = []
	var big_shapes: Array = []
	var hero := await _mask(rows[0], ["hero"])
	var foe := await _mask(rows[0], ["foe"])
	print("element  place   step  edge  white  covers: foe hero")
	for i in rows.size():
		var solid := await _mask(rows[i], EFFECT)
		var moving := await _mask(rows[i], ["trail", "weapon", "bits"])
		var cover_foe := _share(moving, foe)
		var cover_hero := _share(moving, hero)
		var black := await _render(rows[i], "light", EFFECT, true)
		shapes.append(_alpha(black))
		sheet.blit_rect(_on_white(black), Rect2i(0, 0, W, H), Vector2i(i * W, 3 * H))
		for j in PLACES.size():
			var bg := await _render(rows[i], PLACES[j], ["place", "foe", "hero"], false)
			var full := await _render(rows[i], PLACES[j], Panel_.new().layers, false)
			var m := _measure(full, bg, solid)
			sheet.blit_rect(full, Rect2i(0, 0, W, H), Vector2i(i * W, j * H))
			var g := full.duplicate() as Image
			g.convert(Image.FORMAT_L8)
			g.convert(Image.FORMAT_RGBA8)
			grey.blit_rect(g, Rect2i(0, 0, W, H), Vector2i(i * W, j * H))
			print("%-8s %-7s %.2f  %.2f  %.3f        %.2f %.2f" % [rows[i].name, PLACES[j], m[0], m[1], m[2], cover_foe, cover_hero])
			var who := "%s on the %s place" % [rows[i].name, PLACES[j]]
			_need(m[0] >= MIN_STEP, "%s: brightness step %.2f" % [who, m[0]])
			_need(m[1] >= MIN_EDGE, "%s: only %.2f of the outline stands out" % [who, m[1]])
			_need(m[2] <= MAX_WHITE, "%s: burnt white %.3f" % [who, m[2]])
		_need(cover_foe <= MAX_FOE, "%s covers %.2f of the foe" % [rows[i].name, cover_foe])
		_need(cover_hero <= MAX_HERO, "%s covers %.2f of the hero" % [rows[i].name, cover_hero])
		# the big form, on the middle and the dark place, and as a black shape
		var at := Vector2i((i % 3) * W, (i / 3) * H)
		for j in 2:
			var img := await _render(rows[i], ["middle", "dark"][j], ["place", "big"], false, 26.0)
			bigs.blit_rect(img, Rect2i(0, 0, W, H), at + Vector2i(0, j * 2 * H))
		big_shapes.append(_alpha(await _render(rows[i], "light", ["big_only", "big"], true, 26.0)))
	# each layer on its own: it must be there, and it must be six different shapes
	print("\neach layer alone: fewest pixels, and the two most alike")
	for layer: String in EFFECT:
		var alone: Array = []
		var fewest := W * H
		for r in rows:
			var a := _alpha(await _render(r, "light", [] if layer == gone else [layer], true))
			alone.append(a)
			fewest = mini(fewest, a.count(1))
		var most := 0.0
		for a in rows.size():
			for b in range(a + 1, rows.size()):
				most = maxf(most, _overlap(alone[a], alone[b]))
		print("  %-7s %5d px  most alike %.2f" % [layer, fewest, most])
		_need(fewest >= MIN_LAYER[layer], "%s: missing or nearly missing (%d px)" % [layer, fewest])
		_need(most <= MAX_LAYER_SAME[layer], "%s: two rows draw nearly the same shape, %.2f" % [layer, most])
	print("\nblack shapes, shared / joined area (small = different)")
	for pair in [["swing", shapes], ["big form", big_shapes]]:
		var worst := 0.0
		var which := ""
		for a in rows.size():
			for b in range(a + 1, rows.size()):
				var v := _overlap(pair[1][a], pair[1][b])
				if v > worst:
					worst = v
					which = "%s and %s" % [rows[a].name, rows[b].name]
		print("  %-9s most alike: %s %.2f (limit %.2f)" % [pair[0], which, worst, MAX_SAME])
		_need(worst <= MAX_SAME, "%s: %s look alike %.2f" % [pair[0], which, worst])
	sheet.save_png(out.path_join("test-picture.png"))
	grey.save_png(out.path_join("test-grey.png"))
	bigs.save_png(out.path_join("big-forms.png"))
	print("\n" + ("PASS" if bad.is_empty() else "FAIL (%d):\n  %s" % [bad.size(), "\n  ".join(bad)]))
	quit(0 if bad.is_empty() else 1)


func _need(ok: bool, words: String) -> void:
	if not ok:
		bad.append(words)


func _sheet(cols: int, lines: int) -> Image:
	var img := Image.create(cols * W, lines * H, false, Image.FORMAT_RGBA8)
	img.fill(Color.WHITE)
	return img


func _render(row: Dictionary, place: String, layers: Array, black: bool, t := 4.0) -> Image:
	panel.row = row
	panel.place = place
	panel.layers = layers
	panel.black = black
	panel.t = t
	if "big_only" in layers:   # the big form without the small hero beside it
		panel.layers = ["big"]
	panel.queue_redraw()
	await process_frame
	await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	img.convert(Image.FORMAT_RGBA8)
	img.resize(W, H, Image.INTERPOLATE_BILINEAR)
	if "big_only" in layers:
		img.fill_rect(Rect2i(0, 0, 66, H), Color(0, 0, 0, 0))
	return img


func _alpha(img: Image) -> PackedByteArray:
	var data := img.get_data()
	var out := PackedByteArray()
	out.resize(W * H)
	for i in W * H:
		out[i] = 1 if data[i * 4 + 3] > 127 else 0
	return out


func _mask(row: Dictionary, layers: Array) -> PackedByteArray:
	return _alpha(await _render(row, "light", layers, false))


func _on_white(img: Image) -> Image:
	var out := _sheet(1, 1)
	out.blend_rect(img, Rect2i(0, 0, W, H), Vector2i.ZERO)
	return out


func _share(effect: PackedByteArray, thing: PackedByteArray) -> float:
	var all := 0
	var covered := 0
	for i in W * H:
		if thing[i]:
			all += 1
			covered += effect[i]
	return float(covered) / maxi(all, 1)


func _overlap(a: PackedByteArray, b: PackedByteArray) -> float:
	var both := 0
	var one := 0
	for i in W * H:
		both += a[i] & b[i]
		one += a[i] | b[i]
	return float(both) / maxi(one, 1)


func _luma(img: Image) -> PackedFloat32Array:
	var d := img.get_data()
	var out := PackedFloat32Array()
	out.resize(W * H)
	for i in W * H:
		out[i] = (0.30 * d[i * 4] + 0.59 * d[i * 4 + 1] + 0.11 * d[i * 4 + 2]) / 255.0
	return out


## [mean step, share of outline that stands out, share of the panel burnt white]
func _measure(full: Image, bg: Image, mask: PackedByteArray) -> Array:
	var seen := _luma(full)
	var back := _luma(bg)
	var data := full.get_data()
	var sum := 0.0
	var n := 0
	var edge := 0
	var edge_ok := 0
	var white := 0
	for y in H:
		for x in W:
			var i := y * W + x
			if not mask[i]:
				continue
			# the ring: pixels of the bare place within 6 px, outside the effect
			var ring := 0.0
			var rn := 0
			var at_edge := false
			for o in [Vector2i(3, 0), Vector2i(-3, 0), Vector2i(0, 3), Vector2i(0, -3), Vector2i(6, 6), Vector2i(-6, 6), Vector2i(6, -6), Vector2i(-6, -6)]:
				var xx := clampi(x + o.x, 0, W - 1)
				var yy := clampi(y + o.y, 0, H - 1)
				var k := yy * W + xx
				if not mask[k]:
					ring += back[k]
					rn += 1
					if absi(o.x) + absi(o.y) == 3:
						at_edge = true
			var around := ring / rn if rn > 0 else back[i]
			sum += absf(seen[i] - around)
			n += 1
			if at_edge:
				edge += 1
				if absf(seen[i] - around) >= EDGE_STEP:
					edge_ok += 1
			if mini(mini(data[i * 4], data[i * 4 + 1]), data[i * 4 + 2]) >= 248:
				white += 1
	return [sum / maxi(n, 1), float(edge_ok) / maxi(edge, 1), float(white) / (W * H)]
