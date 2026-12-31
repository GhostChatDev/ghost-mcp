extends RefCounted
## The lantern keeper: a slim anime figure of about 75 px as data for the Godot kit "draw". One long open coat, one light collar, one loud scarf.
##   copy into the game as game/keeper_body.gd, then from the project folder:
##   godot --headless -s kit/draw/tools/draw.gd -- body=res://game/keeper_body.gd look=shots/idle.png clips=idle from=0 to=1
##   godot --headless -s kit/draw/tools/draw.gd -- body=res://game/keeper_body.gd out=art/keeper          all moves -> art/keeper.png and .json
## Another face or hair: python3 scripts/figure.py body references/keeper_body.gd game/keeper_hurt.gd hair=bob look=hurt. Points are px, y down, see drw_body.gd.
const INK: Dictionary = {"0": "#231a42", "1": "#463c78", "2": "#776fae", "3": "#b0abd8", "4": "#dcd8f2", "5": "#ffffff", "F": "#ffdcbf", "S": "#eaa586", "W": "#e9e6f0", "b": "#ff9f8e", "c": "#ffffff", "e": "#321a36", "i": "#c4562c", "j": "#ffb84a", "m": "#b65a5c", "o": "#7c3b4c", "p": "#4a1830", "s": "#b8665f"}
const FACE: Array = [
	".......000000.......",
	".....0022332200.....",
	"...00223333333200...",
	"..0123334333333320..",
	".012334544333333320.",
	".0123454443444333210",
	"01233444333333433320",
	"01233332333233332320",
	"012332323FF2F3F23320",
	"0123323eeee2FFeee320",
	"0123223WcpFFFFcpe20.",
	"01132F2WpiFFFFpiF0..",
	"0113232WjjFFFFjjFo..",
	"01132s2bFFFFFFFFFo..",
	"0113212FFFFmmFFSo...",
	".0122320SFFFFFSo....",
	".0112320ooSSSo......",
	"..012210.sss........",
	"...0110............."]
const BODY: Dictionary = {
	"bones": {"thigh": 18.5, "shin": 18.0, "upper": 10.5, "lower": 10.5, "neck": [0.4, -18.5], "shoulder_n": [-2.6, -16.0], "shoulder_f": [2.6, -16.0],
		"head": 6.2, "head_size": 1.0, "reach": 40.0},
	"ramps": {                                                     # line, deep shadow, shadow, body, light; six cloths and not more
		"coat": ["#17203a", "#1f4450", "#2c6f66", "#46a07c", "#8fd39a"],
		"lining": ["#120f26", "#1d1b3a", "#2a2850", "#3b3a68", "#56558a"],
		"light": ["#5a4a64", "#9c8a98", "#d6c6bc", "#f6ecda", "#ffffff"],
		"dress": ["#241a38", "#3d2c54", "#5f4674", "#8a6a94", "#b898b4"],
		"scarf": ["#4a1830", "#8c3030", "#d8663a", "#ff9c40", "#ffd880"],
		"leather": ["#24101c", "#4a2028", "#7c3a30", "#b0603c", "#e09a58"],
		"skin": ["#7c3b4c", "#b8665f", "#eaa586", "#ffdcbf", "#fff0dc"],
		"steel": ["#1d2a5e", "#3f6fb8", "#86c4ec", "#dcf6ff", "#ffffff"]},
	"order": ["scarf2", "scarf", "coatfar", "coatback", "upper_f", "lower_f", "hand_f", "thigh_f", "foot_f", "shin_f", "thigh_n", "foot_n", "shin_n", "skirt", "trunk",
		"belt", "coatnear", "top", "head", "lamp", "upper_n", "weapon", "lower_n", "hand_n"],
	"cloth": {                                                     # chains of points: they hang, swing and fly by themselves
		"scarf": {"on": "trunk", "at": [-5.0, -17.0], "long": 34.0, "pieces": 6, "weight": 0.9, "out": [-1.0, 0.5], "stiff": 0.04},
		"scarf2": {"on": "trunk", "at": [-4.0, -16.0], "long": 25.0, "pieces": 5, "weight": 1.3, "out": [-0.8, 0.8], "stiff": 0.04},
		"coatback": {"on": "trunk", "at": [-3.4, -4.0], "long": 27.0, "pieces": 4, "weight": 1.6, "out": [-0.55, 1.0], "stiff": 0.16},
		"coatnear": {"on": "trunk", "at": [-1.6, -5.0], "long": 27.0, "pieces": 4, "weight": 1.6, "out": [-0.25, 1.0], "stiff": 0.18},
		"coatfar": {"on": "trunk", "at": [4.0, -4.0], "long": 25.0, "pieces": 4, "weight": 1.6, "out": [0.25, 1.0], "stiff": 0.18},
		"skirt": {"on": "trunk", "at": [1.0, -2.0], "long": 13.0, "pieces": 2, "weight": 1.8, "out": [0.05, 1.0], "stiff": 0.3}},
	"groups": {
		"scarf": {"on": "scarf", "parts": [{"ramp": "scarf", "ribbon": [1.4, 1.5, 1.8, 2.1, 2.5, 2.8, 0.8], "round": 1.8, "folds": [[0.4, -0.45]]}]},
		"scarf2": {"on": "scarf2", "parts": [{"ramp": "scarf", "ribbon": [1.4, 1.5, 1.8, 2.2, 2.6, 0.8], "round": 1.8, "lift": -0.35}]},
		"coatback": {"on": "coatback", "parts": [{"ramp": "lining", "ribbon": [4.0, 6.0, 7.6, 8.4, 8.0], "round": 2.4}]},
		"coatfar": {"on": "coatfar", "parts": [{"ramp": "coat", "ribbon": [2.6, 3.8, 4.8, 5.4, 5.0], "round": 2.6, "lift": -0.25}]},
		"coatnear": {"on": "coatnear", "parts": [{"ramp": "coat", "ribbon": [3.6, 5.2, 6.8, 8.0, 7.4], "round": 3.6, "folds": [[0.35, -0.4], [-0.3, -0.3]]}]},
		"skirt": {"on": "skirt", "parts": [{"ramp": "dress", "ribbon": [4.0, 5.2, 6.0], "round": 3.0, "folds": [[0.3, -0.35], [-0.35, -0.3]]}]},
		"lamp": {"on": "trunk", "parts": [
			{"ramp": "scarf", "round": 1.6, "lift": 0.35, "shape": [[-6.4, 0.4], [-1.6, 0.4], [-1.2, 6.2], [-6.8, 6.2]]},
			{"ramp": "leather", "round": 1.0, "shape": [[-6.8, -1.4], [-4.0, -3.0], [-1.2, -1.4], [-1.2, 0.8], [-6.8, 0.8]]},
			{"ramp": "leather", "round": 1.0, "shape": [[-7.0, 5.6], [-1.0, 5.6], [-1.0, 7.4], [-7.0, 7.4]]}]},
		"upper": {"on": "upper", "parts": [{"ramp": "coat", "limb": [3.6, 3.6, 0.4], "round": 3.0}]},
		"lower": {"on": "lower", "parts": [
			{"ramp": "coat", "round": 3.2, "shape": [[-2.0, -3.4], [4.0, -4.0], [8.0, -4.4], [8.0, 4.2], [4.0, 3.8], [-2.0, 3.4]]},
			{"ramp": "light", "round": 1.8, "shape": [[7.2, -3.8], [10.0, -3.4], [10.0, 3.2], [7.2, 3.6]]}]},
		"hand": {"on": "hand", "parts": [{"ramp": "skin", "shape": [[-1.4, -1.9], [2.2, -1.8], [2.8, 1.5], [-1.4, 1.9]], "round": 1.6, "lift": 0.2}]},
		"thigh": {"on": "thigh", "parts": [{"ramp": "lining", "limb": [3.8, 3.0, 0.5], "round": 3.0, "lift": 0.1}]},
		"foot": {"on": "foot", "parts": [{"ramp": "leather", "round": 2.2, "lift": 0.05, "shape": [[-3.0, -3.0], [1.6, -3.0], [4.8, -1.2], [7.6, 0.2], [8.0, 2.8], [-3.2, 2.8], [-3.6, 0.2]]}]},
		"shin": {"on": "shin", "parts": [
			{"ramp": "lining", "limb": [3.0, 2.4, 0.5], "round": 2.6, "lift": 0.1},
			{"ramp": "leather", "round": 2.4, "shape": [[8.0, -2.9], [1, 1, -2.2], [1, 1, 2.2], [8.0, 2.7]]},
			{"ramp": "leather", "round": 1.6, "lift": 0.35, "shape": [[6.6, -3.2], [9.4, -3.2], [9.4, 3.0], [6.6, 3.0]]}]},
		"trunk": {"on": "trunk", "parts": [{"ramp": "dress", "round": 3.6, "folds": [[[[1.6, -15], [1.8, -4]], 0.55, -0.4]],
			"shape": [[-3.6, -17.0], [0.0, -18.0], [3.8, -16.8], [5.0, -13.0], [3.6, -7.0], [4.4, -1.0], [3.8, 2.0], [-4.0, 2.0], [-3.6, -7.0]]}]},
		"belt": {"on": "trunk", "parts": [
			{"ramp": "leather", "round": 1.8, "shape": [[-4.0, -8.0], [4.0, -8.4], [4.2, -5.4], [-4.0, -5.0]]},
			{"ramp": "scarf", "round": 1.2, "lift": 0.2, "shapes": [{"circle": [2.2, -6.8, 1.4]}]}]},
		"top": {"on": "trunk", "parts": [
			{"ramp": "coat", "round": 3.6, "folds": [[[[-2.6, -15], [-2.4, -5]], 0.5, -0.4]],
				"shape": [[-5.6, -18.0], [-1.6, -18.4], [0.2, -13.0], [-0.6, -4.4], [-5.8, -4.0], [-5.6, -11.0], [-6.4, -15.0]]},
			{"ramp": "light", "round": 2.4, "lift": 0.1, "shape": [[-8.6, -20.4], [-4.4, -22.0], [0.6, -20.6], [5.4, -21.0], [9.0, -18.6], [8.8, -14.6], [5.0, -12.2], [1.4, -13.8], [-2.4, -12.2], [-7.8, -13.4], [-10.2, -16.8]]}]},
		"head": {"on": "head", "parts": [
			{"ramp": "skin", "round": 1.6, "lift": -0.25, "shape": [[-1.6, 3.0], [2.6, 3.0], [2.4, 8.6], [-2.2, 8.6]]},
			{"stamp": FACE, "at": [-11, -12], "colours": INK}]},
		"weapon": {"on": "weapon", "parts": [
			{"ramp": "leather", "round": 1.8, "shape": [[-7.0, -1.4], [3, -1.4], [3, 1.4], [-7.0, 1.4]]},
			{"ramp": "steel", "round": 2.4, "lift": 0.2, "shape": [[3, -1.8], [14, -2.4], [26, -4.4], [35, -7.0], [41.0, -7.4], [34, -1.4], [24, 1.6], [14, 2.2], [3, 1.8]]},
			{"ramp": "scarf", "round": 1.6, "shape": [[1.6, -3.2], [3.8, -3.2], [3.8, 3.2], [1.6, 3.2]]}]}}}
