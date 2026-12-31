#!/usr/bin/env python3
"""Draw a storyboard sheet from a plan in JSON, check the plan, add up the price, write the shot words.

  python3 storyboard.py demo OUT_FOLDER          a whole example film: board.json, board.png, shots.txt
  python3 storyboard.py board.json OUT_FOLDER    your own plan
How the JSON looks: run demo and open board.json, or read the table in SKILL.md.
Needs Python 3.10+ and Pillow. No network. Writes only in OUT_FOLDER.
"""
import json
import math
import random
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sketch import INK, PAPER, draw_shot, font  # noqa: E402

SIZES = ("very wide", "wide", "medium", "close", "very close")
JOINS = ("cut", "match", "through", "sound first", "fade", "end")
MADE = ("model", "picture", "code", "phone")

DEMO = {
    "title": "Second Rain", "for": "an invented umbrella repair shop", "shape": "16:9", "target_seconds": 25,
    "accent": "#e8b21e", "price_per_second": 2, "price_unit": "credits", "tries": 2, "shortest_clip": 4, "longest_clip": 8,
    "cast": {
        "umbrella": "a mustard yellow umbrella with a dark wooden handle and one rib bent outward",
        "woman": "a woman in a long grey coat with short silver hair",
        "mender": "a broad man in his sixties with round glasses and a rust brown apron",
        "shop": "a narrow shop with one hanging lamp and umbrellas along the ceiling"},
    "look": "soft grey daylight, one warm lamp indoors, wet stone greys, mustard yellow is the only strong colour, light film grain",
    "shots": [
        {"size": "wide", "seconds": 3, "cast": ["umbrella"], "action": "the umbrella lies inside out in a street bin, wind turns it once",
         "camera": "still", "sound": "gust, rain on tin", "words": "", "join": "cut", "make": "model",
         "draw": ["street", "rain", {"bin": [0.5, 0.86, 0.34]}, {"umbrella": [0.56, 0.42, 0.42], "turn": 150, "broken": True}], "arrow": [0.72, 0.2, 0.88, 0.32]},
        {"size": "medium", "seconds": 3, "cast": ["woman", "umbrella"], "action": "seen from behind, the woman stops, bends and lifts it out",
         "camera": "still", "sound": "steps stop", "words": "", "join": "sound first", "make": "model",
         "draw": ["street", "rain", {"person": [0.38, 1.12, 1.0], "back": True}, {"umbrella": [0.66, 0.5, 0.3], "turn": 160, "broken": True}], "arrow": [0.66, 0.78, 0.66, 0.6]},
        {"size": "close", "seconds": 4, "cast": ["mender", "umbrella", "shop"], "action": "the mender holds the cloth against the lamp, light falls through the tear onto his cheek",
         "camera": "push-in", "sound": "shop bell, then a low hum", "words": "", "join": "cut", "make": "model",
         "draw": ["room", {"lamp": [0.68, 0.26, 0.4]}, {"umbrella": [0.68, 0.72, 0.5], "turn": 24, "broken": True}, {"person": [0.3, 1.86, 1.95], "look": "right", "glasses": True, "hold": [0.6, 0.86]}]},
        {"size": "very close", "seconds": 3, "cast": ["umbrella"], "action": "a needle comes up through the yellow cloth and the thread pulls tight",
         "camera": "still", "sound": "thread through cloth", "words": "", "join": "match", "make": "model",
         "draw": ["cloth", "needle"], "arrow": [0.6, 0.66, 0.78, 0.3]},
        {"size": "close", "seconds": 2, "cast": ["umbrella"], "action": "the umbrella opens towards us until yellow fills the picture",
         "camera": "still", "sound": "one soft whump", "words": "", "join": "through", "make": "model",
         "draw": ["room", {"umbrella": [0.5, 0.52, 1.36], "front": True}], "arrow": [0.62, 0.42, 0.84, 0.2]},
        {"size": "very wide", "seconds": 5, "cast": ["umbrella", "woman"], "action": "from high above, the yellow umbrella crosses a square between grey ones",
         "camera": "follow", "sound": "rain, music opens", "words": "", "join": "cut", "make": "model",
         "draw": ["from above"], "arrow": [0.48, 0.52, 0.72, 0.4]},
        {"size": "close", "seconds": 5, "cast": ["umbrella", "shop"], "action": "the mended umbrella hangs at the shop door, one drop falls from its tip",
         "camera": "still", "sound": "drop, bell, quiet", "words": "Broken is not finished.", "join": "end", "make": "picture",
         "draw": ["room", {"door": [0.85, 0.95, 0.8]}, {"umbrella": [0.18, 0.46, 0.62], "turn": 180, "closed": True}, {"text": [0.5, 0.4, "Broken is\nnot finished."]}]},
    ],
}


def seconds(board):
    return sum(float(s["seconds"]) for s in board["shots"])


def made_seconds(board, shot):
    """A model has a shortest clip: a shot of 2 s is made longer, paid longer, and cut."""
    return max(float(shot["seconds"]), board.get("shortest_clip", 0))


def price(board, shot):
    if shot.get("make", "model") != "model":
        return 0.0
    return made_seconds(board, shot) * board.get("price_per_second", 0) * board.get("tries", 2)


def check(board):
    """Two lists: mistakes (must be mended) and hints (look at them)."""
    bad, hints, shots = [], [], board.get("shots", [])
    if not shots:
        return ["no shots"], []
    if not 5 <= len(shots) <= 12:
        hints.append(f"{len(shots)} shots: 5 to 12 is what one short film can carry")
    for n, s in enumerate(shots, 1):
        missing = [k for k in ("size", "seconds", "action", "camera", "join") if not s.get(k)]
        if missing:
            bad.append(f"shot {n}: {', '.join(missing)} is missing")
            continue
        for key, allowed in (("size", SIZES), ("join", JOINS)):
            if s[key] not in allowed:
                bad.append(f"shot {n}: {key} '{s[key]}' is not one of {', '.join(allowed)}")
        if s.get("make", "model") not in MADE:
            bad.append(f"shot {n}: make must be one of {', '.join(MADE)}")
        for who in s.get("cast", []):
            if who not in board.get("cast", {}):
                bad.append(f"shot {n}: '{who}' has no line in cast, so it will look different every time")
        if s["seconds"] > board.get("longest_clip", 8):
            bad.append(f"shot {n}: {s['seconds']} s is longer than one clip can be ({board.get('longest_clip', 8)} s)")
        need = 0.8 + 0.35 * len(s.get("words", "").split())
        if s.get("words") and s["seconds"] < need:
            bad.append(f"shot {n}: the words need {need:.1f} s to be read, the shot has {s['seconds']} s")
        if len(s.get("say", "").split()) > 2.5 * s["seconds"]:
            bad.append(f"shot {n}: too many spoken words, {int(2.5 * s['seconds'])} fit")
        if s["action"].count(" then ") + s["action"].count(" and ") > 2:
            hints.append(f"shot {n}: many things happen, one movement is safer")
        if n > 1 and s["size"] == shots[n - 2].get("size") and set(s.get("cast", [])) & set(shots[n - 2].get("cast", [])):
            hints.append(f"shots {n - 1} and {n}: same size, same subject. The join will look like a mistake: change the size by two steps or the angle by 30 degrees")
    if not bad and board.get("target_seconds") and abs(seconds(board) - board["target_seconds"]) > 0.1 * board["target_seconds"]:
        hints.append(f"{seconds(board):g} s together, but {board['target_seconds']} s wanted")
    return bad, hints


def shot_words(board, shot):
    """The text for a video model: the same cast lines come back word for word in each shot."""
    who = "; ".join(board["cast"][w] for w in shot.get("cast", []))
    who = f"Seen in it: {who}. " if who else ""
    camera = {"still": "Camera fixed, no movement", "push-in": "Camera: one slow push in", "pull-back": "Camera: one slow pull back",
              "follow": "Camera follows at the same speed", "pan": "Camera turns slowly to the right", "tilt": "Camera tilts slowly up",
              "orbit": "Camera moves a quarter circle around", "rise": "Camera rises slowly"}.get(shot["camera"], "Camera: " + shot["camera"])
    return (f"{shot['size'].capitalize()} shot. {shot['action'][0].upper() + shot['action'][1:]}. {who}{camera}. "
            f"Look: {board.get('look', '')}. Sound: {shot.get('sound') or 'only the place itself'}. {made_seconds(board, shot):g} seconds, one take, no written words.")


def arrow(d, x1, y1, x2, y2, colour, wide=5):
    a, n = math.atan2(y2 - y1, x2 - x1), wide * 3.4
    for c, extra in ((PAPER, 5), (colour, 0)):
        d.line((x1, y1, x2 - math.cos(a) * n * .7, y2 - math.sin(a) * n * .7), fill=c, width=wide + extra)
        m = n + extra
        tip = (x2 + math.cos(a) * extra * .8, y2 + math.sin(a) * extra * .8)
        d.polygon([tip] + [(tip[0] - m * math.cos(a + t), tip[1] - m * math.sin(a + t)) for t in (-.5, .5)], fill=c)


def camera_mark(img, shot, accent):
    """Black arrows: what the camera does. Red arrow: what moves in the picture."""
    d, w, h, c = ImageDraw.Draw(img), img.width, img.height, shot.get("camera", "still")
    if c in ("push-in", "pull-back"):
        for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            a = (w * (.07 if not sx else .93), h * (.24 if not sy else .93))
            b = (w * (.17 if not sx else .83), h * (.36 if not sy else .8))
            arrow(d, *(a + b if c == "push-in" else b + a), INK, 4)
    elif c in ("pan", "follow", "orbit"):
        arrow(d, w * .3, h * .92, w * .7, h * .92, INK)
    elif c in ("tilt", "rise"):
        arrow(d, w * .93, h * .75, w * .93, h * .3, INK)
    if shot.get("arrow"):
        x1, y1, x2, y2 = shot["arrow"]
        arrow(d, x1 * w, y1 * h, x2 * w, y2 * h, (201, 52, 38), 6)


def sheet(board):
    shots, w = board["shots"], 460
    shape = board.get("shape", "16:9")
    a, b = (float(v) for v in shape.split(":"))
    if a < b:
        w = 300
    h = round(w * b / a)
    cols = min(len(shots), (3 if len(shots) <= 6 else 4) if a > b else (6 if len(shots) <= 6 else math.ceil(len(shots) / 2)))
    rows, gap, note, top = math.ceil(len(shots) / cols), 34, 160, 176
    img = Image.new("RGB", (cols * (w + gap) + gap, top + rows * (h + note + gap) + 24), PAPER)
    d = ImageDraw.Draw(img)
    accent, unit, total = board.get("accent", "#d9482b"), board.get("price_unit", ""), sum(price(board, s) for s in shots)
    d.text((gap, 26), board["title"], font=font(44, "bold"), fill=INK)
    d.text((gap, 84), f"{board.get('for', '')}   |   {len(shots)} shots   |   {seconds(board):g} seconds   |   {shape}   |   "
           + (f"about {total:g} {unit}, {board.get('tries', 2)} tries each" if total else "no price given"), font=font(20), fill=(96, 90, 84))
    x, full = gap, img.width - 2 * gap                                   # the film as a bar: long and short shots
    for n, s in enumerate(shots, 1):
        x2 = x + full * s["seconds"] / seconds(board)
        d.rectangle((x, 126, x2 - 4, 150), fill=accent if n % 2 else (206, 199, 188))
        if x2 - x > 60:
            d.text((x + 8, 138), f"{n}  {s['seconds']:g} s", font=font(15, "bold"), fill=INK, anchor="lm")
        x = x2
    for n, s in enumerate(shots, 1):
        i = n - 1
        x, y = gap + i % cols * (w + gap), top + i // cols * (h + note + gap)
        pic = draw_shot(s, w, h, accent, random.Random(n))
        camera_mark(pic, s, accent)
        img.paste(pic, (x, y))
        d.rectangle((x, y, x + w - 1, y + h - 1), outline=INK, width=3)
        d.rectangle((x, y, x + 40, y + 34), fill=INK)
        d.text((x + 20, y + 17), str(n), font=font(20, "bold"), fill=PAPER, anchor="mm")
        ty, cost = y + h + 10, price(board, s)
        d.text((x, ty), f"{s['size']}, {s['camera']}", font=font(18, "bold"), fill=INK)
        right = f"{s['seconds']:g} s" + (f", {cost:g} {unit}" if cost else f", {s.get('make', 'model')}")
        if d.textlength(f"{s['size']}, {s['camera']}  {right}", font=font(18, "bold")) > w:
            right = f"{s['seconds']:g} s"
        d.text((x + w, ty), right, font=font(18, "bold"), fill=INK, anchor="ra")
        ty += 27
        letters = int(w / 8.9)
        for text, colour in ((s["action"], INK), ("Sound: " + s.get("sound", ""), (112, 104, 96)),
                             ("Words: " + s.get("words", "") if s.get("words") else "", INK), ("Say: " + s["say"] if s.get("say") else "", INK)):
            for line in textwrap.wrap(text, letters)[:3] if len(text) > 7 else []:
                d.text((x, ty), line, font=font(17), fill=colour)
                ty += 22
        if s["join"] != "end":
            d.text((x + w, y + h + note - 26), f"{s['join']}  >", font=font(16, "bold"), fill=(150, 92, 30), anchor="ra")
    return img


def make(board, out):
    out.mkdir(parents=True, exist_ok=True)
    bad, hints = check(board)
    for line in bad:
        print("MEND  " + line)
    for line in hints:
        print("LOOK  " + line)
    if bad:
        return 1
    sheet(board).save(out / "board.png")
    text = "\n\n".join(f"SHOT {n}\n{shot_words(board, s)}" for n, s in enumerate(board["shots"], 1))
    (out / "shots.txt").write_text(text + "\n", encoding="utf-8")
    print(f"{len(board['shots'])} shots, {seconds(board):g} s, about {sum(price(board, s) for s in board['shots']):g} {board.get('price_unit', '')}: board.png, shots.txt")
    return 0


def demo(out):
    code = make(DEMO, out)
    (out / "board.json").write_text(json.dumps(DEMO, indent=1), encoding="utf-8")
    broken = json.loads(json.dumps(DEMO))                                # the check must see mistakes that we put in
    broken["shots"][0]["cast"] = ["stranger"]
    broken["shots"][1]["seconds"] = 20
    broken["shots"][6]["words"] = " ".join(["word"] * 40)
    found = check(broken)[0]
    print(f"planted 3 mistakes, found {len(found)}")
    return code or (0 if len(found) == 3 and (out / "board.png").stat().st_size > 30000 else 1)


def plain(kind, e, trace):
    """A wrong file or a wrong plan gives one clear line, not a page of code."""
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan",
            "UnidentifiedImageError": f"this is no picture that can be read: {e}", "JSONDecodeError": f"the plan is not proper JSON: {e}",
            "CalledProcessError": "ffmpeg cannot read this file as a film. Is the name right?"}.get(kind.__name__)
    if not text and not issubclass(kind, (OSError, ValueError, TypeError, AttributeError, IndexError)):
        return sys.__excepthook__(kind, e, trace)
    print("Stopped:", text or f"this does not have the shape shown at the top of the script ({e})", file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]:
        sys.excepthook = plain
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    folder = Path(sys.argv[2])
    sys.exit(demo(folder) if sys.argv[1] == "demo" else make(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), folder))
