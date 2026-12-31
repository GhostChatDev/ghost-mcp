extends Node2D
## A 3D figure inside a 2D game: drawn into a SubViewport and shown as a picture. This node's position is the point between the feet.
##   const Figure := preload("res://figure_2d.gd")
##   var hero := Figure.new(); add_child(hero)
##   print(hero.open("res://hero.glb", 110.0))     # px he is tall on the screen; says what is wrong with the file
##   hero.play("run"); hero.face(-1.0)             # he turns round in 3D, no mirrored picture
##   hero.look_from(-35.0, 18.0, 0.25)             # for one moment show that he is 3D: during a dodge or a big blow
## One figure costs one extra small picture a frame. Up to about 5 is fine on a phone by our rule of thumb; many foes: bake sprites.

const Model := preload("model_check.gd")

@export var side: float = 62.0                  # degrees from the front: 90 = pure profile, less shows more of the face
@export var line: float = 0.011                 # m, thickness of the dark outline. 0 = none
@export var toon: bool = true
@export var pixel: int = 1                      # 3 = drawn 3 times smaller and shown with hard pixels

var model: Node3D
var player: AnimationPlayer
var facts: Dictionary = {}
var view := SubViewport.new()
var camera := Camera3D.new()
var arm := Node3D.new()                         # the camera hangs on it: turning it looks at the figure from elsewhere
var show := Sprite2D.new()
var px_per_m: float = 100.0
var _way: float = 1.0
var _turn: Tween
var _swing: Tween


func open(path: String, tall_px: float) -> PackedStringArray:
	var got := Model.load_glb(path)
	if got.node == null:
		return got.faults
	model = got.node
	facts = got.facts
	px_per_m = tall_px / facts.height_m
	var room: float = facts.height_m * 1.9                       # m the picture covers: arms, jumps and hair must fit
	var px := ceili(room * px_per_m / pixel)
	view.size = Vector2i(px, px)
	view.transparent_bg = true
	view.own_world_3d = true                                     # its light does not mix with other figures
	view.msaa_3d = Viewport.MSAA_4X if pixel == 1 else Viewport.MSAA_DISABLED
	view.render_target_update_mode = SubViewport.UPDATE_WHEN_PARENT_VISIBLE
	add_child(view)
	arm.position.y = facts.height_m * 0.5
	view.add_child(arm)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL           # no perspective: he is as tall at the edge as in the middle
	camera.size = room
	camera.position.z = 8.0
	arm.add_child(camera)
	_light()
	view.add_child(model)
	model.rotation_degrees.y = side
	if toon or line > 0.0:
		_dress()
	show.texture = view.get_texture()
	show.scale = Vector2.ONE * pixel
	show.position.y = -facts.height_m * 0.5 * px_per_m           # the middle of the picture is the middle of the body
	show.texture_filter = TEXTURE_FILTER_NEAREST if pixel > 1 else TEXTURE_FILTER_LINEAR
	show.material = CanvasItemMaterial.new()
	show.material.blend_mode = CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA      # else a dark seam around him
	add_child(show)
	player = model.find_child("AnimationPlayer", true, false)
	if player != null:
		player.playback_default_blend_time = 0.12
	return got.faults


## Goes over from the clip before in blend seconds: 0.1 to 0.2 for idle and run, 0.05 for a blow, 0 for a hit taken.
func play(clip: StringName, blend: float = -1.0) -> void:
	if player != null and player.current_animation != clip:
		player.play(clip, blend)


## Speed in px a second at which the feet of this clip stand still on the ground.
func ground_speed(clip: String) -> float:
	return facts.ground_speed.get(clip, 0.0) * px_per_m


func face(way: float, seconds: float = 0.14) -> void:
	if way == 0.0 or signf(way) == _way:
		return
	_way = signf(way)
	if _turn != null:
		_turn.kill()
	_turn = create_tween()                                       # turns past the camera, so that we see his face
	_turn.tween_property(model, "rotation_degrees:y", side * _way, seconds).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)


## Swings the camera round him by yaw and pitch degrees and back again, seconds in all.
func look_from(yaw: float, pitch: float, seconds: float) -> void:
	if _swing != null:
		_swing.kill()
	_swing = create_tween()
	_swing.tween_property(arm, "rotation_degrees", Vector3(-pitch, yaw * _way, 0), seconds * 0.35).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_swing.tween_property(arm, "rotation_degrees", Vector3.ZERO, seconds * 0.65).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)


## The colours of the 2D room: main light, the light from behind, and the shade.
func set_light(sun: Color, rim: Color, shade: Color) -> void:
	(view.get_node("Sun") as Light3D).light_color = sun
	(view.get_node("Rim") as Light3D).light_color = rim
	(view.get_node("Air") as WorldEnvironment).environment.ambient_light_color = shade


func _light() -> void:
	for l: Array in [["Sun", Vector3(-38, -40, 0), 1.1], ["Rim", Vector3(-20, 155, 0), 0.9]]:      # from the front left above; from behind right
		var d := DirectionalLight3D.new()
		d.name = l[0]
		d.rotation_degrees = l[1]
		d.light_energy = l[2]
		view.add_child(d)
	var air := WorldEnvironment.new()
	air.name = "Air"
	air.environment = Environment.new()
	air.environment.background_mode = Environment.BG_CLEAR_COLOR
	air.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.environment.ambient_light_color = Color("8f9ccf")
	air.environment.ambient_light_energy = 0.55
	view.add_child(air)


func _dress() -> void:                                           # own copies: the file's materials stay as they are
	var ink := StandardMaterial3D.new()
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ink.albedo_color = Color("1c1a2b")
	ink.cull_mode = BaseMaterial3D.CULL_FRONT                    # a slightly fatter copy, of which we see only the inside
	ink.grow = true
	ink.grow_amount = line
	for m: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for s: int in m.mesh.get_surface_count():
			var own := m.get_active_material(s)
			own = own.duplicate() if own is StandardMaterial3D else StandardMaterial3D.new()
			if toon:
				own.diffuse_mode = BaseMaterial3D.DIFFUSE_TOON       # two clear steps of light, reads better when small
				own.specular_mode = BaseMaterial3D.SPECULAR_TOON
				own.metallic = 0.0                                    # metal needs something to mirror; here is only empty air
				own.roughness = maxf(own.roughness, 0.45)
			if line > 0.0:
				own.next_pass = ink
			m.set_surface_override_material(s, own)
