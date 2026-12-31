#!/usr/bin/env python3
"""One look card for a whole project: as a picture, and as words that go into every prompt.

  python3 scripts/look_card.py demo OUT_FOLDER             an invented example, with its look.json to change
  python3 scripts/look_card.py make look.json OUT_FOLDER   your own card

Writes look-card.png (to look at and to give along as a reference picture), look-card.txt (words for pictures,
video, music, voice and pages) and look.css. Exit code 1 if text can't be read on the colours, two colours are
too close, shares are not 100, or words say nothing. Python 3.10+, numpy, Pillow.
"""
import json, re, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

EMPTY = "amazing beautiful epic stunning nice cool modern awesome premium professional high-quality cinematic".split()
DEMO = {
    "project": "Morrow Ferry",
    "what": "A small night ferry gets a new website, three films and posters on the pier.",
    "feels": "awake before everyone else",
    "colours": [
        {"name": "harbour green", "hex": "#0F3B3D", "job": "text", "share": 25},
        {"name": "wet fog", "hex": "#D5E0DB", "job": "background", "share": 45},
        {"name": "old zinc", "hex": "#7FA09C", "job": "second", "share": 18},
        {"name": "buoy orange", "hex": "#AD3511", "job": "accent", "share": 7},
        {"name": "wheelhouse lamp yellow", "hex": "#F6C65B", "job": "light", "share": 5}],
    "light": {"from": "left", "height": 25, "soft": 0.5,
              "words": "one low sun from the left just after rain, long soft shadows to the right, wet ground that mirrors a little"},
    "letters": {"title": "Inter Display", "text": "Inter",
                "words": "heavy and wide, set tight from the left edge like a name on a hull, never slanted"},
    "shapes": {"round": 0.35, "words": "long flat blocks with softly worn corners, round portholes, one empty third"},
    "surface": "chalky paint, small scratches, fine film grain",
    "camera": "eye height of a person who stands, 35 mm, level horizon",
    "motion": {"seconds": 0.8, "curve": [0.22, 0.7, 0.2, 1.0],
               "words": "things glide in from the left and settle like a boat at a pier, no bounce, one move at a time"},
    "music": {"bpm": 84, "words": "warm double bass, soft felt piano, brushed snare, one far foghorn note in D, much air"},
    "voice": "a dry, friendly woman in her fifties, close to the microphone, unhurried",
    "never": ["neon", "purple gradients", "lens flares", "bouncing letters", "stock smiles"]}

rgb = lambda h: np.array([int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], float)


def linear(h):
    c = rgb(h) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def contrast(a, b):
    return (max(v := [float(linear(h) @ (0.2126, 0.7152, 0.0722)) for h in (a, b)]) + 0.05) / (min(v) + 0.05)


def apart(a, b):
    """How different two colours look (distance in the Lab space): under 15 they are taken for each other."""
    def lab(h):
        x, y, z = np.cbrt(np.array([[0.434, 0.376, 0.19], [0.2126, 0.7152, 0.0722], [0.0177, 0.1095, 0.8728]]) @ linear(h) + 1e-3)
        return np.array([116 * y - 16, 500 * (x - y), 200 * (y - z)])
    return float(np.linalg.norm(lab(a) - lab(b)))


def check(k):
    c, wrong = {x["job"]: x["hex"] for x in k["colours"]}, []
    if odd := [h for h in c.values() if not re.fullmatch("#[0-9a-fA-F]{6}", h)]:
        sys.exit(f"Stopped: a colour looks like #0F3B3D, not like {odd[0]}")
    if set(c) != {"text", "background", "second", "accent", "light"}: sys.exit("Five colours are needed, with the jobs text, background, second, accent and light.")
    wrong += [f"{a} on background: contrast {contrast(c[a], c['background']):.1f}, at least {least}."
              for a, least in (("text", 4.5), ("accent", 3)) if contrast(c[a], c["background"]) < least]
    if max(contrast(c["accent"], c["background"]), contrast(c["accent"], c["text"])) < 4.5:
        wrong.append("No colour can be read on the accent: make it lighter or darker.")
    wrong += [f"{a['name']} and {b['name']} are too close." for i, a in enumerate(k["colours"])
              for b in k["colours"][i + 1:] if apart(a["hex"], b["hex"]) < 15]
    wrong += ["The shares of the colours are not 100 together."] * (sum(x["share"] for x in k["colours"]) != 100)
    side = {"left": "right", "right": "left"}.get(k["light"]["from"], "?")
    wrong += [f"light: 'from' says {k['light']['from']}, the words say from the {side}."] * (f"from the {side}" in k["light"]["words"])
    said = json.dumps(k).lower()
    wrong += [f"'{w}' says nothing: write what one can see or hear." for w in EMPTY if re.search(rf"\b{w}\b", said)]
    wrong += ["Name 3 to 6 things under 'never'."] * (not 3 <= len(k["never"]) <= 6)
    return wrong + ["Over 900 letters for a picture: the end may be ignored. Shorten."] * (len(words(k)["PICTURE"]) > 900)


def words(k):
    by = sorted(k["colours"], key=lambda x: -x["share"])
    colours = "; ".join(f"{x['name']} ({x['hex']}) {('most of the picture', 'large', 'some', 'little', 'a touch')[min(i, 4)]}"
                        for i, x in enumerate(by))
    look = f"Light: {k['light']['words']}. Colours: {colours}. Shapes: {k['shapes']['words']}. Surface: {k['surface']}."
    never = f"Leave out: {', '.join(k['never'])}."
    m = k["motion"]
    return {"PICTURE": f"[who or what, doing what, where]. {look} Camera: {k['camera']}. {never}",
            "VIDEO": f"[one action in one shot]. {look} Camera: {k['camera']}. Movement: {m['words']}. {never}",
            "TITLES AND MOTION": f"{k['letters']['title']}, {k['letters']['words']}. Each move {m['seconds']:g} s, "
                                 f"curve cubic-bezier({', '.join(f'{v:g}' for v in m['curve'])}): {m['words']}.",
            "MUSIC": f"Instrumental, {k['music']['bpm']} beats a minute, {k['music']['words']}. Feeling: {k['feels']}.",
            "VOICE": k["voice"][0].upper() + k["voice"][1:] + "."}


def css(k):
    m, curve = k["motion"], ", ".join(f"{v:g}" for v in k["motion"]["curve"])
    out = [f"  --{x['job']}: {x['hex']}; /* {x['name']}, about {x['share']} % */" for x in k["colours"]]
    out += [f"  --{x}-font: \"{k['letters'][x]}\", system-ui, sans-serif;" for x in ("title", "text")]
    out += [f"  --corner: {round(k['shapes']['round'] * 28)}px;", f"  --move: {m['seconds']:g}s cubic-bezier({curve});"]
    return "\n".join([":root {", *out, "}", "@media (prefers-reduced-motion: reduce) { :root { --move: 0.01s linear; } }", ""])


def still(k, W, H, zoom=1.0, shift=0.0):
    """A still life of three things in the colours, the light and the shapes of the card."""
    c, S = {x["job"]: rgb(x["hex"]) for x in k["colours"]}, 2
    shade = min(c["text"], c["background"], key=sum)
    w, h, flip = W * S, H * S, -1 if k["light"]["from"] == "right" else 1
    y, x = np.mgrid[0:h, 0:w] / (h * 1.0)
    x, y = ((x - w / h / 2) * flip - shift) / zoom, (y - 0.72) / zoom + 0.72
    tilt, soft = np.radians(k["light"]["height"]), k["light"]["soft"]
    sun = np.array([-np.cos(tilt) * 0.86, -np.sin(tilt), 0.5]) / np.linalg.norm([np.cos(tilt) * 0.86, np.sin(tilt), 0.5])
    glow = np.exp(-((x + 0.75) ** 2 * 1.6 + (y - 0.35) ** 2 * 5))[..., None]
    img = c["background"] * (1 - 0.55 * glow) + (0.5 * c["light"] + 127) * 0.55 * glow
    floor = np.clip((y - 0.62) / 0.004, 0, 1)[..., None]
    near = np.clip((y - 0.62) / 0.38, 0, 1)[..., None]
    img = img * (1 - floor) + floor * (c["second"] * (0.95 - 0.25 * near) + 0.25 * (1 - near) * c["background"])
    p = 2 + 9 * (1 - k["shapes"]["round"]) ** 1.5
    things = [(-0.30, 0.43, 0.21, 0.29, p, "text"), (0.22, 0.60, 0.33, 0.13, p, "background"), (0.13, 0.375, 0.095, 0.095, 2, "accent")]
    for a, b, rx, ry, q, job in things[:2]:                          # shadows first, away from the light
        foot, reach = b + ry, 1.1 * rx + ry / np.tan(max(tilt, 0.2)) * 0.45
        far = 1 - (np.abs((x - a - reach * 0.8) / reach) ** 3 + ((y - foot + 0.005) / 0.05) ** 2)
        close = 1 - (np.abs((x - a) / rx) ** 4 + ((y - foot) / 0.016) ** 2)
        dark = np.maximum(np.clip(far / (0.25 + 1.2 * soft), 0, 0.6), np.clip(close, 0, 0.8))[..., None]
        img = img * (1 - dark) + shade * 0.5 * dark
    for a, b, rx, ry, q, job in things:
        u, v = (x - a) / rx, (y - b) / ry
        inside = 1 - np.abs(u) ** q - np.abs(v) ** q
        z = np.maximum(inside, 1e-4) ** (1 / q)
        n = np.stack([np.sign(u) * np.abs(u) ** (q - 1), np.sign(v) * np.abs(v) ** (q - 1), z ** (q - 1)], -1)
        lit = np.clip((n @ sun) / np.linalg.norm(n, axis=-1), -0.35, 1)[..., None]
        lit = np.clip((lit + 0.35 * soft) / (1 + 0.35 * soft), 0, 1)
        body = c[job] * (0.42 + 0.68 * lit) + c["light"] * 0.30 * lit ** 5
        edge = np.clip(inside * 60, 0, 1)[..., None]
        img = img * (1 - edge) + body * edge
    img += np.random.default_rng(2).normal(0, 5, (h, w, 1))
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)


def box(img, x0, y0, x1, y1, r, fill, line=None):
    """A box with smooth round corners. With r of half its height it is a circle or a pill."""
    line and box(img, x0 - 3, y0 - 3, x1 + 3, y1 + 3, r + 3, line)
    mask = Image.new("L", (int(x1 - x0) * 4, int(y1 - y0) * 4))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width - 1, mask.height - 1), r * 4, fill=255)
    img.paste(fill, (int(x0), int(y0)), mask.resize((mask.width // 4, mask.height // 4), Image.LANCZOS))


def font(name, size, bold=False):
    """The font of the card if this machine has it, else the one that comes with Pillow."""
    base = name.replace(" ", "")
    for file in [f"{base}{x}{end}" for x in (["-Bold"] if bold else []) + ["-Regular", ""] for end in (".ttf", ".otf")]:
        try:
            return ImageFont.truetype(file, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def wrap(d, at, text, f, width, fill, lines=9, gap=1.4):
    """Writes text in a column. Returns the height below it."""
    rows = [""]
    for w in text.split():
        longer = f"{rows[-1]} {w}".strip()
        rows = rows + [w] if rows[-1] and d.textlength(longer, f) > width else rows[:-1] + [longer]
    [d.text((at[0], at[1] + i * f.size * gap), line, font=f, fill=fill) for i, line in enumerate(rows[:lines])]
    return at[1] + min(len(rows), lines) * f.size * gap


def card(k, path):
    c = {x["job"]: x["hex"] for x in k["colours"]}
    ink, paper, curve = c["text"], c["background"], k["motion"]["curve"]
    on = max(paper, ink, key=lambda v: contrast(c["accent"], v))
    img = Image.new("RGB", (1600, 1130), paper)
    d, title, text = ImageDraw.Draw(img), k["letters"]["title"], k["letters"]["text"]
    head, body, small, round_ = font(title, 23, True), font(text, 20), font(text, 17), k["shapes"]["round"] * 28
    d.text((50, 34), k["project"], font=font(title, 74, True), fill=ink)
    wrap(d, (1010, 52), f"{k['what']} Feeling: {k['feels']}.", body, 540, ink, 3)
    # the same look three times: a picture, a frame of a film with its title, a page on a phone
    img.paste(still(k, 700, 470), (50, 150))
    img.paste(still(k, 540, 304, 1.3, -0.47), (770, 150))
    wrap(d, (800 if k["light"]["from"] == "right" else 1052, 178), k["project"], font(title, 38, True), 235, ink, 2, 1.1)
    for at, name in (((770, 466), "Film frame and title"), ((50, 628), "Picture"), ((1330, 628), "Page")):
        d.text(at, name, font=small, fill=ink)
    box(img, 1333, 153, 1547, 617, 24, paper, ink)
    img.paste(still(k, 214, 200, 0.78), (1333, 180))
    page = wrap(d, (1349, 396), k["project"], font(title, 27, True), 190, ink, 2, 1.1)
    wrap(d, (1349, page + 8), k["what"], font(text, 14), 185, ink, 4)
    box(img, 1349, 550, 1531, 596, min(23, round_), c["accent"])
    d.text((1440, 573), "Go on", font=font(text, 18, True), fill=on, anchor="mm")
    # letters
    wrap(d, (770, 500), f"Titles: {title}. Text: {text}.", head, 540, ink, 1)
    wrap(d, (770, 534), k["letters"]["words"], body, 530, ink, 3)
    # colours, as wide as their share
    x = 50
    for i, col in enumerate(sorted(k["colours"], key=lambda v: -v["share"])):
        wide = 15 * col["share"]
        d.rectangle((x, 680, x + wide, 780), fill=col["hex"], outline=ink)
        d.rectangle((50 + i * 300, 803, 66 + i * 300, 819), fill=col["hex"], outline=ink)
        d.text((74 + i * 300, 798), f"{col['name']}\n{col['hex']}  {col['job']}, {col['share']} %", font=small, fill=ink)
        x += wide
    # four columns: light, shapes, motion, sound
    for i, (name, says) in enumerate((("Light", k["light"]["words"]), ("Shapes and surface", f"{k['shapes']['words']}; {k['surface']}"),
                                      ("Motion", k["motion"]["words"]), ("Music and voice", f"{k['music']['words']}. Voice: {k['voice']}"))):
        at = 50 + i * 382
        d.text((at, 868), name, font=head, fill=ink)
        if name == "Motion":                     # where a thing is after equal bits of time
            (x1, y1, x2, y2), s = curve, np.linspace(0, 1, 400)
            when, where = [3 * (1 - s) ** 2 * s * m + 3 * (1 - s) * s * s * n + s ** 3 for m, n in ((x1, x2), (y1, y2))]
            for q in np.linspace(0, 1, 9):
                cx = at + 11 + float(np.interp(q, when, where)) * 245
                box(img, cx - 9, 912, cx + 9, 930, 9, c["accent"] if q == 1 else paper, ink)
            d.text((at + 340, 921), f"{k['motion']['seconds']:g} s", font=small, fill=ink, anchor="rm")
        elif name == "Music and voice":          # one mark for each beat in 6 seconds
            for b in range(beats := int(k["music"]["bpm"] / 10)):
                bx = at + b * 235 / beats
                d.rectangle((bx, 906 if b % 4 == 0 else 914, bx + 7, 934), fill=c["accent"] if b % 4 == 0 else ink)
            d.text((at + 345, 921), f"{k['music']['bpm']} a minute", font=small, fill=ink, anchor="rm")
        elif name == "Light":
            for j, share in enumerate((1.0, 0.75, 0.5, 0.25, 0.0)):
                d.rectangle((at + j * 66, 908, at + j * 66 + 66, 934), fill=tuple((min(rgb(ink), rgb(paper), key=sum) * (1 - share) + rgb(c["light"]) * share).astype(int)))
        else:
            for j, wide in enumerate((150, 90, 28)):
                box(img, at + (0, 162, 264)[j], 906, at + (0, 162, 264)[j] + wide, 934, min(14, round_) if j < 2 else 14, (ink, c["second"], c["accent"])[j])
        wrap(d, (at, 950), says, small, 345, ink, 5)
    d.text((50, 1086), "Never: " + ", ".join(k["never"]), font=head, fill=ink)
    img.save(path)


def main():
    job, paths = sys.argv[1:2], [Path(x) for x in sys.argv[2:]]
    if (job, len(paths)) not in ((["demo"], 1), (["make"], 2)):
        sys.exit(__doc__)
    sys.excepthook = lambda kind, e, trace: print("Stopped:", {FileNotFoundError: f"not found: {getattr(e, 'filename', '')}", KeyError: f"{e} is missing in the look",
        json.JSONDecodeError: f"the look is not proper JSON: {e}"}.get(kind, f"a value in the look has the wrong form: {e}"), file=sys.stderr)
    k, out = (DEMO, paths[0]) if job == ["demo"] else (json.loads(paths[0].read_text(encoding="utf-8")), paths[1])
    wrong = check(k)
    print("\n".join(wrong) if wrong else "The card is clear.")
    out.mkdir(parents=True, exist_ok=True)
    if job == ["demo"]:
        (out / "look.json").write_text(json.dumps(k, indent=2), encoding="utf-8")
        if len(check(json.loads(json.dumps(k).replace("#0F3B3D", "#7E9E9B").replace("chalky", "beautiful")))) < 3:
            sys.exit("The check did not see a bad card.")
    card(k, out / "look-card.png")
    (out / "look-card.txt").write_text("\n\n".join(f"{n}\n{t}" for n, t in words(k).items()) + "\n", encoding="utf-8")
    (out / "look.css").write_text(css(k), encoding="utf-8")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
