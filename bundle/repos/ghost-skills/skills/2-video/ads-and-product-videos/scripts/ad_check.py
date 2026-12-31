#!/usr/bin/env python3
"""Check the plan of a short advert and turn it into rough films, upright, square and wide, before any money is spent.

  python3 ad_check.py demo OUT              a made-up bike shop, 15 seconds, three shapes, checks itself
  python3 ad_check.py check plan.json       words, time to read, claims, first and last shot
  python3 ad_check.py rough plan.json OUT   the same, then rough films from your own photos

plan.json:
{"name": "bike-15", "seconds": 15, "paper": "#F8F0DE", "ink": "#182628",
 "shots": [{"seconds": 3, "job": "problem", "words": "Does your bike scream?", "picture": "brake.jpg", "focus": [0.5, 0.4]},
           {"seconds": 4, "job": "proof", "words": "Wet road.|Stops at the line.", "picture": "line.jpg", "true_because": "filmed in one take on 3 May"}]}
| in the words starts a new line. job: problem, product, proof or now (what to do now, always last). focus: the point of the photo that must stay in view.
Needs Python 3.10, numpy, Pillow; ffmpeg for the films.
"""
import json, re, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

FPS = 12
# free = part of the picture no app covers with its own buttons and words (left, top, right, bottom); words = box for the words;
# art = where the thing itself is best placed
SHAPES = {"upright": dict(size=(540, 960), free=(.07, .14, .86, .70), words=(.08, .145, .84, .36), art=(0, .30, 1, .84)),
          "square": dict(size=(640, 640), free=(.05, .05, .95, .92), words=(.06, .06, .94, .36), art=(0, .31, 1, 1)),
          "wide": dict(size=(960, 540), free=(.05, .07, .95, .90), words=(.06, .20, .43, .78), art=(.43, 0, 1, 1))}
CLAIMS = {r"\b(best|cheapest|fastest|strongest|leading|favou?rite)\b|\b(no\.?|number) ?1\b": "says you beat everyone: show who measured it, or say what you do instead",
          r"\b(guarantee\w*|always|never|forever|everyone|risk[- ]free)\b": "a promise without end: write what happens if it goes wrong, or drop it",
          r"\d+ ?(%|percent)|\btwice\b|\b\d+ ?x\b": "a number: write down how it was measured and compared with what",
          r"\b(cure|heal|treat|detox|clinical\w*|doctor)\w*\b": "a health claim: needs real medical proof, in many places it is not allowed at all",
          r"\b(eco|green|sustainable|natural|climate[- ]neutral)\b": "too wide: say the one thing that is true, for example 'refill, no new bottle'",
          r"\b(free|only today|last chance|almost gone|only \d+ left)\b": "true today and still true when the advert runs? Say the condition on screen"}
FONTS = ["/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]

def font(size, plan):
    for f in [plan.get("font")] + FONTS:
        if f and Path(f).is_file(): return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)

def colour(h):
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", h): sys.exit(f"Colour must look like #F8F0DE, not {h}")
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

def contrast(a, b):
    def light(c): v = np.array(c) / 255; return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4) @ [.2126, .7152, .0722]
    x, y = sorted((light(a), light(b))); return (y + .05) / (x + .05)

def check(plan):
    """Returns the faults. A note is not a fault."""
    bad = []; shots = plan.get("shots") or sys.exit("The plan has no shots")
    def fault(s): bad.append(s); print("WRONG " + s)
    for i, s in enumerate(shots, 1):
        if not isinstance(s.get("seconds"), (int, float)) or s["seconds"] <= 0: sys.exit(f"shot {i} needs \"seconds\": a number above 0")
    total = sum(s["seconds"] for s in shots); t = 0
    if abs(total - plan["seconds"]) > .05: fault(f"shots add up to {total:g} s, the advert is {plan['seconds']} s")
    for i, s in enumerate(shots, 1):
        w = s.get("words", ""); n = len(re.findall(r"[\w'’.:-]*\w", w)); need = .8 + .35 * n              # 0.8 s to find it, then 0.35 s for each word
        if n and need > s["seconds"]: fault(f"shot {i}: '{w}' needs {need:.1f} s to read and has {s['seconds']:g} s")
        if n > 9: fault(f"shot {i}: {n} words at once, 9 is the most")
        if s.get("job") not in ("problem", "product", "proof", "now"): fault(f"shot {i}: job must be problem, product, proof or now")
        for pattern, why in CLAIMS.items():
            m = re.search(pattern, w, re.I)
            if m and not s.get("true_because"): fault(f"shot {i}: '{m[0]}' {why}. Then write it in true_because")
            elif m: print(f"claim shot {i}: '{m[0]}' - you say it is true because: {s['true_because']}")
        if s.get("job") == "proof" and not s.get("true_because"): fault(f"shot {i}: proof without true_because")
        if s.get("job") in ("product", "proof") and "seen" not in plan: plan["seen"] = t
        t += s["seconds"]
    if shots[-1].get("job") != "now": fault("the last shot must say what to do now")
    if sum(s.get("job") == "now" for s in shots) > 1: fault("more than one thing to do: keep one")
    if shots[-1]["seconds"] < min(2, plan["seconds"] / 3): fault("the last shot is too short to act on")
    if plan.get("seen", 99) > max(1, plan["seconds"] * .34): fault(f"the thing itself comes at {plan.get('seen', 99):g} s: too late")
    if not shots[0].get("words"): fault("no words in the first shot: people without sound do not know what this is about")
    c = contrast(colour(plan.get("ink", "#182628")), colour(plan.get("paper", "#F8F0DE")))
    if c < 7: fault(f"words and paper differ too little ({c:.1f}, wanted 7 for a phone in the sun)")
    if not bad: print(f"ok    plan: {len(shots)} shots, {total:g} s, all words can be read in time, claims have a reason")
    return bad

def fit(words, box, plan, top):
    """Biggest letters that fit in the box, at most 4 lines. | in the words is a wished new line, kept if the letters stay big enough."""
    x0, y0, x1, y1 = box; d = ImageDraw.Draw(Image.new("L", (8, 8)))
    for least, wished, lonely in ((.6, True, True), (.6, False, False), (0, False, True)):
        for size in range(int(top), max(9, int(top * least)), -1):
            f = font(size, plan); long = lambda t: d.textlength(t, font=f)
            if wished: lines = [v.strip() for v in words.split("|") if v.strip()]
            else:
                lines = [""]
                for w in words.replace("|", " ").split():
                    t = (lines[-1] + " " + w).strip()
                    if long(t) <= x1 - x0 or not lines[-1]: lines[-1] = t
                    else: lines.append(w)
                if not lonely and len(lines) > 1 and len(lines[-1].split()) == 1: continue
            if len(lines) <= 4 and max(map(long, lines)) <= x1 - x0 and size * 1.12 * len(lines) <= y1 - y0: return f, lines, size
    sys.exit(f"'{words}' does not fit")

def lay(img, W, H, focus, aim, zoom):
    """The photo fills W x H; its focus point goes as near to aim as the photo allows. Also says where the point landed."""
    k = max(W / img.width, H / img.height) * zoom; at = []
    for size, full, f, a in ((img.width, W, focus[0], aim[0]), (img.height, H, focus[1], aim[1])): at.append(min(max(f * size - a * full / k, 0), size - full / k))
    im = img.resize((W, H), Image.LANCZOS, box=(at[0], at[1], at[0] + W / k, at[1] + H / k))
    return im, [(f * size - o) * k for f, size, o in zip(focus, img.size, at)]

def frame(plan, shot, shape, t, art):
    """One picture. Words stand on paper, so they can be read on any photo."""
    s = SHAPES[shape]; W, H = s["size"]; paper, ink = colour(plan.get("paper", "#F8F0DE")), colour(plan.get("ink", "#182628"))
    if art: im = art(shot["art"], W, H, [v * k for v, k in zip(s["art"], (W, H, W, H))], t)
    else:
        p, zoom, focus = shot["_image"], 1 + .04 * t / shot["seconds"], shot.get("focus", (.5, .5)); x0, y0, x1, y1 = s["art"]    # photo creeps closer
        if shape == "wide" and p.width < p.height * 1.3 and shot.get("words"):                                              # upright photo: words on paper, photo beside
            im = Image.new("RGB", (W, H), paper); left = int(W * x0); q, point = lay(p, W - left, H, focus, (.5, .5), zoom); im.paste(q, (left, 0)); point[0] += left
        else: im, point = lay(p, W, H, focus, ((x0 + x1) / 2, (y0 + y1) / 2) if shot.get("words") else (.5, .5), zoom)
        shot.setdefault("_point", {})[shape] = point
    box = None
    if shot.get("words"):
        x0, y0, x1, y1 = [v * k for v, k in zip(s["words"], (W, H, W, H))]; pad = min(W, H) * .028
        store = shot.setdefault("_fit", {})
        if shape not in store: store[shape] = fit(shot["words"], (x0 + pad, y0 + pad, x1 - pad, y1 - pad), plan, min(W, H) * .105)
        f, lines, size = store[shape]; d = ImageDraw.Draw(im)
        wide = max(d.textlength(v, font=f) for v in lines); high = len(lines) * size * 1.12; y = y0 if shape != "wide" else (y0 + y1 - high) / 2 - pad
        slide = (1 - min(1, t / .22)) ** 3 * min(W, H) * .05 if shot.get("_move", True) else 0
        box = (x0, y, x0 + wide + 2 * pad, y + high + 2 * pad); d.rounded_rectangle([box[0], box[1] + slide, box[2], box[3] + slide], pad * .5, fill=paper)
        for i, v in enumerate(lines): d.text((x0 + pad, y + pad + i * size * 1.12 + slide), v, font=f, fill=ink)
        box = (*box, size)
    return im, box

def films(plan, folder, art=None, base=Path(".")):
    out = Path(folder); out.mkdir(parents=True, exist_ok=True); bad = []; rows = []
    title = re.sub(r"[^\w-]+", "-", str(plan.get("name", ""))).strip("-") or "advert"      # a plain file name, stays in the folder
    def need(ok, s): print(("ok    " if ok else "WRONG ") + s); ok or bad.append(s)
    for i, s in enumerate(plan["shots"]):
        if not art and not s.get("picture"): sys.exit(f"shot {i + 1} has no \"picture\"")
        s["_move"] = i > 0                                              # the first words stand there at once
        if not art: s["_image"] = ImageOps.exif_transpose(Image.open(base / s["picture"])).convert("RGB"); s["_image"].thumbnail((2400, 2400))
    for shape, g in SHAPES.items():
        W, H = g["size"]; stills = []; free = [v * k for v, k in zip(g["free"], (W, H, W, H))]; inside, small = True, 99
        for s in plan["shots"]:
            im, b = frame(plan, s, shape, s["seconds"] * .6, art); stills.append(im)
            q = s.get("_point", {}).get(shape)
            if b and q and b[0] <= q[0] <= b[2] and b[1] <= q[1] <= b[3]: need(False, f"{shape}: '{s['words']}' lies on the main point of {s['picture']}: a photo with more air, or another focus")
            if b: inside &= b[0] >= free[0] - 1 and b[1] >= free[1] - 1 and b[2] <= free[2] + 1 and b[3] <= free[3] + 1; small = min(small, 100 * b[4] / min(W, H))
        need(inside, f"{shape}: all words inside the part that apps leave free"); need(small >= 5.5, f"{shape}: smallest letters {small:.1f} % of the short side (at least 5.5)")
        rows.append(stills)
        if shutil.which("ffmpeg"):
            film = out / f"{title}-{shape}.mp4"
            p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(film)], stdin=subprocess.PIPE)
            for s in plan["shots"]:
                for f in range(round(s["seconds"] * FPS)): p.stdin.write(frame(plan, s, shape, f / FPS, art)[0].tobytes())
            p.stdin.close(); p.wait()
            v = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(film)], capture_output=True, text=True).stdout or '{"streams":[]}')["streams"]
            need(bool(v) and (v[0]["width"], v[0]["height"]) == (W, H) and abs(float(v[0]["duration"]) - plan["seconds"]) < .1, f"{film.name}: {W}x{H}, {plan['seconds']} s")
    high = 330; rows = [[im.resize((im.width * high // im.height, high), Image.LANCZOS) for im in r] for r in rows]; g = 8
    sheet = Image.new("RGB", (max(sum(i.width + g for i in r) for r in rows), (high + g) * len(rows)), (30, 30, 32))
    for j, r in enumerate(rows):
        x = 0
        for im in r: sheet.paste(im, (x, j * (high + g))); x += im.width + g
    sheet.save(out / "sheet.png"); print("Look at:", out / "sheet.png"); return bad

def main(a):
    if len(a) == 2 and a[0] == "demo":
        from bike_shop import PLAN, draw
        bad = check(PLAN) + films(PLAN, a[1], draw); print("-- a bad plan must be caught:")
        worse = dict(PLAN, shots=[dict(PLAN["shots"][0], _fit={}, seconds=1, words="We are the best bike shop and we guarantee everything 100 %"), *PLAN["shots"][1:3]])
        caught = len(check(worse)); print(f"{'ok   ' if caught >= 5 else 'WRONG'} {caught} faults caught"); return 1 if bad or caught < 5 else 0
    if len(a) == 2 and a[0] == "check": return 1 if check(json.loads(Path(a[1]).read_text(encoding="utf-8-sig"))) else 0
    if len(a) == 3 and a[0] == "rough":
        plan = json.loads(Path(a[1]).read_text(encoding="utf-8-sig")); bad = check(plan); return 1 if films(plan, a[2], None, Path(a[1]).parent) or bad else 0
    print(__doc__); return 2

def plain(kind, e, trace):
    """A wrong file, number or plan gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError, KeyError, EOFError, TypeError, AttributeError)): return sys.__excepthook__(kind, e, trace)
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan", "JSONDecodeError": f"the plan is not proper JSON: {e}"}
    if re.search("literal|could not convert", str(e)): text["ValueError"] = f"this should be a number: {str(e).split(': ')[-1]}"
    print("Stopped:", text.get(kind.__name__, e), file=sys.stderr)

if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]: sys.excepthook = plain
    sys.exit(main(sys.argv[1:]))
