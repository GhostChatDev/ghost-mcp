"""The recipe file: one thing per line, `word: value, value, name number`. A wrong word gets a plain sentence
and the closest known word, never a crash."""
import difflib, os, re, sys

# word -> usual colour, the styles it knows, the numbers it knows as name: (usual, least, most)
WORDS = {
    "name": (None, (), {}), "seed": (None, (), {"seed": (1, 0, 99999)}),
    "body": (None, (), {"stout": (1.0, .8, 1.5), "tall": (1.0, .85, 1.1), "age": (30, 16, 90)}),
    "skin": ("#d59a78", (), {}), "eyes": ("#3f5a6e", (), {}),
    "hair": ("#6b4326", ("short", "bun", "none"), {}),
    "beard": (None, ("full",), {}),
    "hat": (None, ("brim", "scarf"), {}),
    "coat": (None, ("long", "short"), {"low": (.24, .12, .45)}),
    "shirt": ("#d8ccb0", (), {}),
    "skirt": (None, (), {"low": (.10, .06, .40)}),
    "trousers": ("#5d6248", (), {}),
    "apron": (None, (), {}), "boots": ("#4a3228", (), {}), "belt": ("#5a3a26", (), {}),
    "scarf": (None, (), {}),
    "thing": (None, ("lantern", "peel", "paddle", "ladle", "staff"), {}),
}
FACES = ("calm", "glad", "keen", "effort", "surprised")
SECOND = ("trim", "lining", "patch", "band")          # named second colours


def read(path):
    out = {"poses": {}, "warnings": []}
    for word, (colour, styles, nums) in WORDS.items():
        out[word] = {"colour": colour, "style": None, "on": False, **{k: v[0] for k, v in nums.items()}}
    out["name"] = "figure"
    if not os.path.isfile(path):
        sys.exit(f"there is no recipe file {path}")

    def warn(n, text):
        out["warnings"].append(f"{path} line {n}: {text}")

    with open(path, encoding="utf-8") as fh:
        lines = fh.readlines()
    for n, line in enumerate(lines, 1):
        line = re.sub(r"(^|\s)#(?![0-9a-fA-F]{6}\b).*", "", line).strip()   # '# words' is a remark, '#a1b2c3' a colour
        if not line:
            continue
        if ":" not in line:
            warn(n, f"'{line}' has no 'word:' in front; skipped"); continue
        word, rest = (s.strip() for s in line.split(":", 1))
        if word.startswith("pose "):
            out["poses"][word[5:].strip()] = _pose(rest, lambda t, n=n: warn(n, t)); continue
        if word not in WORDS:
            near = difflib.get_close_matches(word, list(WORDS), 1)
            warn(n, f"unknown word '{word}'" + (f", did you mean '{near[0]}'?" if near else "") + " Skipped.")
            continue
        if word == "name":
            out["name"] = re.sub(r"[^a-z0-9_-]+", "_", rest.lower()); continue
        _, styles, nums = WORDS[word]
        item = out[word]; item["on"] = True
        for part in (p.strip() for p in rest.split(",") if p.strip()):
            bits = part.split()
            if re.fullmatch(r"#[0-9a-fA-F]{6}", part):
                item["colour"] = part
            elif len(bits) == 2 and bits[0] in SECOND and re.fullmatch(r"#[0-9a-fA-F]{6}", bits[1]):
                item[bits[0]] = bits[1]
            elif len(bits) == 2 and bits[0] in nums and _number(bits[1]) is not None:
                _, lo, hi = nums[bits[0]]; v = _number(bits[1]); item[bits[0]] = min(hi, max(lo, v))
                if item[bits[0]] != v:
                    warn(n, f"{bits[0]} {v:g} is outside {lo:g} to {hi:g}; took {item[bits[0]]:g}")
            elif word == "seed" and _number(part) is not None:
                item["seed"] = int(_number(part))
            elif word == "thing" and part == "loaf":
                item["loaf"] = True                        # a loaf on the peel, only if asked
            elif part in styles:
                item["style"] = part
            else:
                near = difflib.get_close_matches(part, list(styles) + list(nums) + list(SECOND), 1)
                warn(n, f"'{part}' is not known for '{word}'" + (f", did you mean '{near[0]}'?" if near else "") + " Skipped.")
    for w in out["warnings"]:
        print(w, file=sys.stderr)
    return out


def _number(s):
    try:
        v = float(s)
    except ValueError:
        return None
    return v if abs(v) < 1e9 else None


def _pose(text, warn):
    """`hand_r -.2 .55 .15, lean 8` -> {'hand_r': (..), 'lean': 8}"""
    points = ("hand_l", "hand_r", "foot_l", "foot_r", "aim")
    single = ("lean", "turn", "nod", "tilt", "crouch", "view", "breath", "sway", "flap")
    pose = {}
    for part in (p.split() for p in text.split(",") if p.strip()):
        k, v = part[0], [_number(x) for x in part[1:]]
        if k == "face" and len(part) == 2 and part[1] in FACES:
            pose[k] = part[1]
            continue
        if k in points and len(v) == 3 and None not in v:
            pose[k] = tuple(v)
        elif k in single and len(v) == 1 and None not in v:
            pose[k] = v[0]
        else:
            near = difflib.get_close_matches(k, points + single, 1)
            warn(f"pose part '{' '.join(part)}' not understood" + (f", did you mean '{near[0]}'?" if near else ""))
    return pose
