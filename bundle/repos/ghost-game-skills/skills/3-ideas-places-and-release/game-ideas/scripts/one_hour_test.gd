extends SceneTree
## Tests one idea in gray boxes: the same room twice, once without the idea and once with it. If both films look alike, it is no idea.
## Start it in a folder with a project.godot (an empty file with that name is enough), else Godot opens its project list.
##
##   godot --path . -s one_hour_test.gd                 play it: arrows walk, Space hops, T idea on or off, R again
##   godot --headless --path . -s one_hour_test.gd -- demo OUT   a bot plays both ways, writes result.txt, says PASS or FAIL
##   xvfb-run -a godot --path . --rendering-driver opengl3 -s one_hour_test.gd -- demo OUT   the same with a picture: test.png
##
## The idea tested here: "Blind hunters follow your warm footprints step for step, so you write their road with your feet."
## For your own idea change the numbers, hunter_goal() and what counts as won. Leave the rest.

const VIEW := Vector2(480, 270)
const WELLS: Array[Vector2] = [Vector2(170, 90), Vector2(260, 190), Vector2(350, 90)]
const WELL_R := 17.0        # px, a hero is 16 px tall
const HERO_SPEED := 1.35    # px a step, 5 body heights a second
const HUNTER_SPEED := 1.0   # px a step
const HOP := 34             # steps in the air: 46 px far
const PRINT_EVERY := 9      # steps between two footprints
const WARM := 420           # steps until a footprint is cold
const SMELL := 70.0         # px in which a hunter finds a trail
const FILM_AT: Array[int] = [90, 420, 780, 1140]   # steps in which the bot's film gets a picture

var idea := true
var step := 0
var hero := Vector2(60, 230)
var hop := 0                # steps left in the air
var hop_way := Vector2.ZERO
var hearts := 5
var safe := 0
var prints: Array[Dictionary] = []     # {at, born, id}
var next_id := 0
var hunters: Array[Dictionary] = []    # {at, id: last print stepped on, gone, push}
var bot_goal := 0
var board: Board
var playing := false
var t_down := false


class Board extends Node2D:
	var world: SceneTree
	func _draw() -> void:
		world.call("paint", self)


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	root.content_scale_size = Vector2i(VIEW)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.size = Vector2i(VIEW * 2)
	board = Board.new()
	board.world = self
	root.add_child(board)
	restart()
	if args.size() >= 2 and args[0] == "demo":
		demo(args[1])
	else:
		playing = true


func restart() -> void:
	step = 0; hero = Vector2(60, 230); hop = 0; hearts = 5; safe = 0; next_id = 0; bot_goal = 0
	prints.clear(); hunters.clear()
	for i in 6:
		hunters.append({"at": Vector2(425 + 18 * (i % 2), 50 + 34 * i), "id": -1, "gone": false, "push": Vector2.ZERO})


func _physics_process(_delta: float) -> bool:
	if playing:
		var way := Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
		if hearts > 0 and left() > 0:
			one_step(way, Input.is_action_just_pressed("ui_accept"))
		board.queue_redraw()
	return false


func _process(_delta: float) -> bool:
	if playing and Input.is_key_pressed(KEY_R):
		restart()
	var t_now := playing and Input.is_key_pressed(KEY_T)
	if t_now and not t_down:
		idea = not idea
		restart()
	t_down = t_now
	return false


func left() -> int:
	return hunters.filter(func(h: Dictionary) -> bool: return not h["gone"]).size()


## Everything that happens in 1/60 second. The picture is never asked, so the same buttons give the same game.
func one_step(way: Vector2, press_hop: bool) -> void:
	step += 1
	safe = maxi(0, safe - 1)
	if hop == 0 and press_hop and way != Vector2.ZERO:
		hop = HOP
		hop_way = way.normalized()
	var move := hop_way if hop > 0 else way.normalized()
	hero = (hero + move * HERO_SPEED).clamp(Vector2(12, 24), VIEW - Vector2(12, 12))
	if hop > 0:
		hop -= 1
	elif in_well(hero, 0.7):                                    # fell in: one heart, back beside the well
		hurt()
		hero += (hero - nearest_well(hero)).normalized() * (WELL_R + 8)
	if hop == 0 and step % PRINT_EVERY == 0:
		prints.append({"at": hero, "born": step, "id": next_id})
		next_id += 1
	prints = prints.filter(func(p: Dictionary) -> bool: return step - int(p["born"]) < WARM)
	for h in hunters:
		if h["gone"]: continue
		var goal := hunter_goal(h)
		if h["push"].length() > 0.1:
			h["at"] += h["push"]; h["push"] *= 0.85
		elif goal.distance_to(h["at"]) > 1.0:
			h["at"] += (goal - h["at"]).normalized() * HUNTER_SPEED
		for o in hunters:                                         # they don't stand inside each other
			var gap: Vector2 = h["at"] - o["at"]
			if o != h and not o["gone"] and gap.length() < 9.0 and gap != Vector2.ZERO: h["at"] += gap.normalized() * 0.4
		h["at"] = (h["at"] as Vector2).clamp(Vector2(10, 32), VIEW - Vector2(10, 10))
		if in_well(h["at"], 0.6): h["gone"] = true
		elif hop == 0 and safe == 0 and hero.distance_to(h["at"]) < 11.0:
			hurt()
			h["push"] = (h["at"] - hero).normalized() * 6.0


## THE IDEA lives here and nowhere else.
func hunter_goal(h: Dictionary) -> Vector2:
	if not idea:                                                 # without it: they see you, come straight at you and walk round wells
		for w in WELLS:
			var from_well: Vector2 = h["at"] - w
			var ahead: Vector2 = (hero - h["at"]).normalized()
			if from_well.length() < WELL_R + 10 and ahead.dot(-from_well) > 0:
				var side := ahead.orthogonal() * (1.0 if ahead.orthogonal().dot(from_well) > 0 else -1.0)
				return h["at"] + (side + from_well.normalized() * 0.5) * 20.0
		return hero
	for p in prints:                                             # with it: the next footprint after the last one he stepped on
		if int(p["id"]) > int(h["id"]) and (int(h["id"]) >= 0 or p["at"].distance_to(h["at"]) < SMELL):
			if p["at"].distance_to(h["at"]) < 3.0:
				h["id"] = p["id"]
				continue
			return p["at"]
	h["id"] = -1 if prints.is_empty() else h["id"]
	return h["at"] + Vector2(cos(step * 0.02 + h["at"].y), sin(step * 0.03)) * 4.0   # no trail: he sniffs about


func hurt() -> void:
	if safe == 0:
		hearts -= 1
		safe = 60


func nearest_well(at: Vector2) -> Vector2:
	var best := WELLS[0]
	for w in WELLS:
		if at.distance_to(w) < at.distance_to(best): best = w
	return best


func in_well(at: Vector2, part: float) -> bool:
	return at.distance_to(nearest_well(at)) < WELL_R * part


## A plain bot: walks the same round every time and hops over each well that lies in its way.
func bot() -> void:
	var road: Array[Vector2] = [Vector2(330, 236), Vector2(404, 150), Vector2(350, 90), Vector2(300, 90), Vector2(170, 90), Vector2(100, 90), Vector2(160, 190), Vector2(260, 190)]
	var goal := road[bot_goal % road.size()]
	if hero.distance_to(goal) < 4.0 or (hop == HOP - 24 and goal in WELLS): bot_goal += 1
	var way := (road[bot_goal % road.size()] - hero).normalized()
	one_step(way, in_well(hero + way * 14.0, 1.0))


func demo(out: String) -> void:
	DirAccess.make_dir_recursive_absolute(out)
	var seen := DisplayServer.get_name() != "headless"
	var film := Image.create(480 * 4, 270 * 2, false, Image.FORMAT_RGB8)
	var told: Array[String] = []
	var result := {}
	for turn in 2:
		idea = turn == 1
		restart()
		for i in FILM_AT[-1]:
			if hearts > 0 and left() > 0: bot()
			else: step += 1
			var k := FILM_AT.find(i + 1)
			if k >= 0 and seen:
				board.queue_redraw()
				await RenderingServer.frame_post_draw
				await RenderingServer.frame_post_draw
				var shot := root.get_texture().get_image()
				shot.convert(Image.FORMAT_RGB8)
				shot.resize(480, 270, Image.INTERPOLATE_LANCZOS)
				film.blit_rect(shot, Rect2i(0, 0, 480, 270), Vector2i(480 * k, 270 * turn))
		result[idea] = {"wells": 6 - left(), "hearts": hearts}
		told.append("%s: %d of 6 hunters in the wells, %d of 5 hearts left" % ["with the idea" if idea else "without it", 6 - left(), hearts])
	var differs: bool = result[true]["wells"] >= result[false]["wells"] + 2 or result[true]["hearts"] >= result[false]["hearts"] + 2
	told.append("PASS: the idea changes the game" if differs else "FAIL: both ways end alike, the idea does nothing yet")
	if seen: film.save_png(out.path_join("test.png"))
	var f := FileAccess.open(out.path_join("result.txt"), FileAccess.WRITE)
	f.store_string("\n".join(told) + "\n")
	f.close()
	print("\n".join(told))
	quit(0 if differs else 1)


func paint(c: Node2D) -> void:
	var font := ThemeDB.fallback_font
	c.draw_rect(Rect2(Vector2.ZERO, VIEW), Color("dfe3ea"))
	c.draw_rect(Rect2(4, 18, VIEW.x - 8, VIEW.y - 22), Color("eef1f5"))
	for w in WELLS:
		c.draw_circle(w, WELL_R, Color("39414f"))
		c.draw_circle(w + Vector2(0, 3), WELL_R - 4, Color("1d222b"))
	for p in prints:
		var warm := 1.0 - float(step - int(p["born"])) / WARM
		c.draw_circle(p["at"], 2.6, Color(0.96, 0.45, 0.19, (0.25 + 0.75 * warm) if idea else 0.12))
	for h in hunters:
		if not h["gone"]: c.draw_rect(Rect2(h["at"] - Vector2(5, 12), Vector2(10, 16)), Color("dc3c3d"))
	var up := sin(PI * (1.0 - float(hop) / HOP)) * 16.0 if hop > 0 else 0.0
	c.draw_circle(hero + Vector2(0, 4), 5, Color(0, 0, 0, 0.2))
	c.draw_rect(Rect2(hero - Vector2(5, 12 + up), Vector2(10, 16)), Color("257de0") if safe % 10 < 5 else Color("9dc8f7"))
	var head := "WITH the idea" if idea else "WITHOUT the idea"
	c.draw_string(font, Vector2(8, 14), "%s   %.0f s   in the wells: %d of 6   hearts: %d of 5" % [head, step / 60.0, 6 - left(), hearts], HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("191919"))
	if hearts <= 0: c.draw_string(font, Vector2(190, 140), "caught", HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Color("b42324"))
	elif left() == 0: c.draw_string(font, Vector2(180, 140), "all gone", HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Color("0a7a18"))
