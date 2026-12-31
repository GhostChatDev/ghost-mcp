extends RefCounted
## The light of a day: at each hour everything together, never only darker. Between two rows it is mixed.
const HOURS: Array = [
	{"at": 0.0, "top": "0b1230", "low": "2c3f6b", "orb": "dfe8ff", "orb_x": 0.46, "orb_y": 0.17, "size": 0.036, "stars": 1.0, "room": "3a4672", "haze": "3a4f78", "tint": "151e3c", "lamp": 1.0, "mist": 0.5, "moon": 0.35},
	{"at": 5.0, "top": "26386b", "low": "8f86a4", "orb": "e8e6ff", "orb_x": 0.25, "orb_y": 0.45, "size": 0.036, "stars": 0.4, "room": "7b7fa8", "haze": "8d8fae", "tint": "333c60", "lamp": 0.8, "mist": 0.9, "moon": 0.3},
	{"at": 7.0, "top": "6f9ac0", "low": "ffd9b0", "orb": "fff0cc", "orb_x": 0.2, "orb_y": 0.55, "size": 0.05, "stars": 0.0, "room": "d8c8c4", "haze": "f2d6bd", "tint": "6f7f98", "lamp": 0.0, "mist": 1.0, "moon": 0.0},
	{"at": 12.0, "top": "4f9ad0", "low": "cfeaf0", "orb": "fffbe8", "orb_x": 0.5, "orb_y": 0.05, "size": 0.045, "stars": 0.0, "room": "fffaf0", "haze": "cfe4e8", "tint": "5f8296", "lamp": 0.0, "mist": 0.25, "moon": 0.0},
	{"at": 17.0, "top": "5f86b8", "low": "ffd49a", "orb": "fff0c0", "orb_x": 0.66, "orb_y": 0.38, "size": 0.05, "stars": 0.0, "room": "f0d2b4", "haze": "f6cfa0", "tint": "7a7a90", "lamp": 0.15, "mist": 0.35, "moon": 0.0},
	{"at": 19.0, "top": "3a3f78", "low": "ff9f74", "orb": "ffd08a", "orb_x": 0.72, "orb_y": 0.56, "size": 0.056, "stars": 0.1, "room": "a87c92", "haze": "e8907c", "tint": "4c4470", "lamp": 0.8, "mist": 0.55, "moon": 0.0},
	{"at": 20.5, "top": "151b46", "low": "7a5f8c", "orb": "ffd9c0", "orb_x": 0.78, "orb_y": 0.85, "size": 0.04, "stars": 0.6, "room": "5c5a8a", "haze": "66588a", "tint": "262752", "lamp": 1.0, "mist": 0.6, "moon": 0.2},
	{"at": 22.0, "top": "0d1536", "low": "35497a", "orb": "dfe8ff", "orb_x": 0.58, "orb_y": 0.24, "size": 0.036, "stars": 1.0, "room": "3a4672", "haze": "40557f", "tint": "17203f", "lamp": 1.0, "mist": 0.55, "moon": 0.35}]


## Everything at this hour, 0 to 24: colours as Color, the rest as numbers. The night goes on into the morning.
static func at(hour: float) -> Dictionary:
	hour = fposmod(hour, 24.0)
	var b := 0
	while b < HOURS.size() and HOURS[b].at <= hour:
		b += 1
	var one: Dictionary = HOURS[b - 1]
	var two: Dictionary = HOURS[b % HOURS.size()]
	var t: float = (hour - one.at) / ((two.at if b < HOURS.size() else 24.0) - one.at)
	var now := {}
	for word: String in one:
		now[word] = Color(one[word]).lerp(Color(two[word]), t) if one[word] is String else lerpf(one[word], two[word], t)
	return now
