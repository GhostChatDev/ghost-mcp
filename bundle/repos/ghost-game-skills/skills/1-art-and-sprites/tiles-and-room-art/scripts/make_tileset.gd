extends SceneTree
## Turns tiles.png and layout.json into a Godot TileSet with collision, terrain bits and variations, so you paint "ground"
## and Godot picks the tile. In your project, after the picture was imported once (godot --headless --import):
##   godot --headless -s res://tools/make_tileset.gd -- make res://art/tiles.png res://art/layout.json res://art/ground.tres
## Test without a project, with the folder that make_tiles.py wrote:
##   godot --headless -s /full/path/make_tileset.gd -- demo /full/path/of/folder

const BITS: Array[int] = [TileSet.CELL_NEIGHBOR_TOP_SIDE, TileSet.CELL_NEIGHBOR_TOP_RIGHT_CORNER, TileSet.CELL_NEIGHBOR_RIGHT_SIDE,
	TileSet.CELL_NEIGHBOR_BOTTOM_RIGHT_CORNER, TileSet.CELL_NEIGHBOR_BOTTOM_SIDE, TileSet.CELL_NEIGHBOR_BOTTOM_LEFT_CORNER,
	TileSet.CELL_NEIGHBOR_LEFT_SIDE, TileSet.CELL_NEIGHBOR_TOP_LEFT_CORNER]
const AROUND: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, -1), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1), Vector2i(-1, 1), Vector2i(-1, 0), Vector2i(-1, -1)]


func _initialize() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() == 4 and a[0] == "make":
		if not ResourceLoader.exists(a[1]) or read(a[2]).is_empty():
			print("FAIL: need an imported picture %s (once: godot --headless --import) and a layout %s" % [a[1], a[2]])
			quit(1)
			return
		var made := build(load(a[1]) as Texture2D, read(a[2]))
		var err := ResourceSaver.save(made, a[3])
		print("saved %s: %s" % [a[3], error_string(err)])
		quit(0 if err == OK else 1)
	elif a.size() == 2 and a[0] == "demo":
		quit(0 if demo(a[1]) else 1)
	else:
		print("make TILES.png LAYOUT.json OUT.tres   or   demo FOLDER")
		quit(1)


func read(path: String) -> Dictionary:
	var found: Variant = JSON.parse_string(FileAccess.get_file_as_string(path)) if FileAccess.file_exists(path) else null
	return found if found is Dictionary else {}


func build(picture: Texture2D, layout: Dictionary) -> TileSet:
	var size := int(layout.tile)
	var made := TileSet.new()
	made.tile_size = Vector2i(size, size)
	made.add_physics_layer()
	made.add_terrain_set()
	made.set_terrain_set_mode(0, TileSet.TERRAIN_MODE_MATCH_CORNERS_AND_SIDES if layout.get("corners", true) else TileSet.TERRAIN_MODE_MATCH_SIDES)
	made.add_terrain(0)
	made.set_terrain_name(0, 0, "ground")
	var atlas := TileSetAtlasSource.new()
	atlas.texture = picture
	atlas.texture_region_size = Vector2i(size, size)
	made.add_source(atlas, 0)
	var h := size / 2.0
	for t: Dictionary in layout.tiles:
		var at := Vector2i(int(t.at[0]), int(t.at[1]))
		atlas.create_tile(at)
		var data := atlas.get_tile_data(at, 0)
		data.terrain_set = 0
		data.terrain = 0
		for i in 8:
			if int(t.neighbours) >> i & 1 and data.is_valid_terrain_peering_bit(BITS[i]):
				data.set_terrain_peering_bit(BITS[i], 0)
		data.probability = 0.06 if int(t.neighbours) == 255 and int(t.variation) > 0 else 1.0   # marks deep in the ground stay rare
		if int(t.neighbours) != 255:                                                             # nobody touches the inside: no shape there
			data.add_collision_polygon(0)
			data.set_collision_polygon_points(0, 0, PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, h), Vector2(-h, h)]))
	return made


func demo(folder: String) -> bool:
	var layout := read(folder.path_join("layout.json"))
	var made := build(ImageTexture.create_from_image(Image.load_from_file(folder.path_join("tiles.png"))), layout)
	var layer := TileMapLayer.new()
	layer.tile_set = made
	root.add_child(layer)
	var cells: Array[Vector2i] = []
	var rows := ["#######..####", "###......####", "#.........###", "..........#..", "...##........", "...##...#....", "####...###..#", "#############"]
	for y in rows.size():
		for x in rows[y].length():
			if rows[y][x] == "#":
				cells.append(Vector2i(x, y))
	layer.set_cells_terrain_connect(cells, 0, 0)
	var by_place := {}
	for t: Dictionary in layout.tiles:
		by_place[Vector2i(int(t.at[0]), int(t.at[1]))] = int(t.neighbours)
	var wrong := 0
	for c in cells:
		var want := 0
		for i in 8:
			if cells.has(c + AROUND[i]):
				want |= 1 << i
		for i in [1, 3, 5, 7]:                                    # a corner counts only between two sides
			if not (want >> (i - 1) & 1 and want >> ((i + 1) % 8) & 1):
				want &= ~(1 << i)
		if by_place.get(layer.get_cell_atlas_coords(c), -1) != want:
			wrong += 1
	print("%s: %d tiles in the set, %d of %d cells got the wrong tile" % ["PASS" if wrong == 0 else "FAIL", atlas_count(made), wrong, cells.size()])
	return wrong == 0


func atlas_count(made: TileSet) -> int:
	return (made.get_source(0) as TileSetAtlasSource).get_tiles_count()
