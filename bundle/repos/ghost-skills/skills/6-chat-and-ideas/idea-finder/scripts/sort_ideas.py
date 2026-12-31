#!/usr/bin/env python3
"""Checks a list of ideas, finds the ones that are secretly the same, and pins them to a picture.

  python3 sort_ideas.py demo OUT_FOLDER
  python3 sort_ideas.py sort OUT_FOLDER --ideas ideas.json

ideas.json is a list. Every idea has:
  name      up to 30 letters               works_by  how it works, up to 8 words
  first     what to do today               easy, new, useful   1 to 5
Writes board.png (1080 wide, up to 1920 high, numbered, three picks on top) and picks.txt.
Exit 1 when two ideas work the same way, or something is missing.
Needs Python 3.10 or newer and Pillow 10.1 or newer.
"""
import argparse
import itertools
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FONTS = {
    True: ["/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"],
    False: ["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "DejaVuSans.ttf", "Arial.ttf", "arial.ttf"],
}
# Fine things, but the first that everybody thinks of. They cannot also be "new".
ORDINARY = ["discount", "coupon", "loyalty", "stamp card", "newsletter", "happy hour", "giveaway", "raffle",
            "social media", "hashtag", "influencer", "leaderboard", "badges", "points for", "ai chatbot", "free sample"]
SMALL = set("a an the and or of to in on at for with by it is you your they their them who that this from into".split())

DEMO = [
    {"name": "Breakfast at four", "works_by": "a first meal at 16:00, for late shifts", "easy": 5, "new": 4, "useful": 4,
     "first": "Chalk it on the door and count who asks."},
    {"name": "Bread repair", "works_by": "dry loaf comes in, hot cheese toast goes out", "easy": 4, "new": 5, "useful": 4,
     "first": "Ask three guests to bring yesterday's loaf at three."},
    {"name": "Oven departures board", "works_by": "a board says which minute each tray comes out", "easy": 4, "new": 3, "useful": 5,
     "first": "Write three times on paper and hang it in the window."},
    {"name": "The as-always coin", "works_by": "hold up a wooden token, no need to talk", "easy": 4, "new": 4, "useful": 3,
     "first": "Give one coin to the guest who never speaks."},
    {"name": "Half a ticket", "works_by": "pay at eight, take it hot at four", "easy": 3, "new": 4, "useful": 5,
     "first": "Sell five tickets at eight, bake them at four."},
    {"name": "The travelling jar", "works_by": "sourdough on loan, all keepers sign the card", "easy": 3, "new": 3, "useful": 3,
     "first": "Fill one jar and tie a card to it."},
    {"name": "The elbow bell", "works_by": "ring by elbow, we fill your bag", "easy": 2, "new": 4, "useful": 2,
     "first": "Hold a bell at elbow height and try it with two parcels."},
    {"name": "Last loaf, next name", "works_by": "the last guest says who gets one tomorrow", "easy": 5, "new": 5, "useful": 2,
     "first": "Ask tonight's last guest: who should have this one?"},
    {"name": "Crust for the dog", "works_by": "each dog has a drawer with its name", "easy": 2, "new": 2, "useful": 3,
     "first": "Bake six biscuits from crusts, no salt."},
]


def font(size: int, bold: bool = False):
    for name in FONTS[bold]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def stems(text: str) -> set[str]:
    words = re.findall(r"[a-z']+", text.lower())
    return {re.sub(r"(ing|ed|es|s)$", "", w) for w in words if w not in SMALL}


def check(ideas: list[dict]) -> list[str]:
    if not isinstance(ideas, list) or not ideas:
        return ["the file must hold a list of ideas, see the top of this script"]
    wrong = []
    for i, idea in enumerate(ideas, 1):
        where = f"idea {i} ({idea.get('name', 'no name')})"
        wrong += [f"{where}: '{key}' is missing" for key in ("name", "works_by", "first") if not str(idea.get(key, "")).strip()]
        for key in ("easy", "new", "useful"):
            if idea.get(key) not in (1, 2, 3, 4, 5):
                wrong.append(f"{where}: '{key}' must be 1 to 5")
        text = f"{idea.get('name', '')} {idea.get('works_by', '')}".lower()
        for word in ORDINARY:
            if word in text and idea.get("new", 0) not in (1, 2):
                wrong.append(f"{where}: '{word}' is an ordinary idea, so 'new' is 1 or 2")
    for a, b in itertools.combinations(ideas, 2):
        one, two = stems(a.get("works_by", "")), stems(b.get("works_by", ""))
        if one and two and len(one & two) / min(len(one), len(two)) >= 0.6:
            wrong.append(f"the same idea twice: '{a.get('name')}' and '{b.get('name')}'")
    return wrong


def picks(ideas: list[dict]) -> list[tuple[str, dict]]:
    left, out = list(ideas), []
    for word, key in (("Most useful", lambda x: (x["useful"], x["easy"], x["new"])),
                      ("Easiest today", lambda x: (x["easy"], x["useful"], x["new"])),
                      ("Strangest", lambda x: (x["new"], x["useful"], x["easy"]))):
        if left:
            best = max(left, key=key)
            left.remove(best)
            out.append((word, best))
    return out


def wrap(draw, text: str, face, width: int) -> list[str]:
    lines = [""]
    for word in text.split():
        trial = (lines[-1] + " " + word).strip()
        if draw.textlength(trial, font=face) <= width or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines


def marks(draw, x: int, y: int, idea: dict, face, step: int) -> None:
    for word in ("easy", "new", "useful"):
        draw.text((x, y), word, font=face, fill="#3E5A52")
        at = x + draw.textlength(word, font=face) + 10
        for n in range(5):
            dot = (at + n * 17, y + 8, at + 12 + n * 17, y + 20)
            draw.ellipse(dot, fill="#17302A" if n < idea[word] else None, outline="#17302A", width=2)
        x += step


def board(ideas: list[dict], out: Path) -> bool:
    """Three picks as large notes, the rest as small ones. Every note has a number to answer with."""
    image = Image.new("RGB", (W, H), "#24483F")
    draw = ImageDraw.Draw(image)
    draw.text((60, 44), "Which one do we try?", font=font(60, True), fill="#FFFFFF")
    chosen, y, number, fits = picks(ideas), 144, 1, True
    for word, idea in chosen:
        how = wrap(draw, idea["works_by"], font(30), 800)
        today = wrap(draw, "Today: " + idea["first"], font(28), 800)
        tall = 88 + len(how) * 38 + len(today) * 36 + 46
        draw.rectangle((66, y + 6, W - 54, y + tall + 6), fill="#18342D")
        draw.rectangle((60, y, W - 60, y + tall), fill="#FFD84D")
        draw.text((84, y + 18), str(number), font=font(86, True), fill="#24483F")
        tag = draw.textlength(word, font=font(26, True))
        draw.text((W - 84 - tag, y + 26), word, font=font(26, True), fill="#7A4A00")
        draw.text((176, y + 18), idea["name"], font=font(42, True), fill="#17302A")
        fits &= 176 + draw.textlength(idea["name"], font=font(42, True)) < W - 100 - tag
        ty = y + 76
        for line in how:
            draw.text((176, ty), line, font=font(30), fill="#17302A")
            ty += 38
        for line in today:
            draw.text((176, ty + 6), line, font=font(28), fill="#5B4300")
            ty += 36
        marks(draw, 176, ty + 14, idea, font(22), 236)
        y, number = y + tall + 22, number + 1
    taken = {id(idea) for _, idea in chosen}
    rest = [idea for idea in ideas if id(idea) not in taken]
    y, wide = y + 12, (W - 120 - 20) // 2
    for n, idea in enumerate(rest):
        x, top = 60 + (n % 2) * (wide + 20), y + (n // 2) * 158
        how = wrap(draw, idea["works_by"], font(24), wide - 90)
        fits &= len(how) <= 2 and top + 140 < H - 20
        fits &= draw.textlength(idea["name"], font=font(29, True)) < wide - 80
        draw.rectangle((x, top, x + wide, top + 140), fill="#F3F6F1")
        draw.text((x + 18, top + 14), str(number + n), font=font(40, True), fill="#24483F")
        draw.text((x + 68, top + 18), idea["name"], font=font(29, True), fill="#17302A")
        for k, line in enumerate(how[:2]):
            draw.text((x + 68, top + 60 + k * 31), line, font=font(24), fill="#3E5A52")
    end = y + (len(rest) + 1) // 2 * 158 + 40
    image.crop((0, 0, W, min(H, end))).save(out)
    return fits


def main() -> int:
    parser = argparse.ArgumentParser(description="Check and sort ideas.")
    parser.add_argument("job", choices=["demo", "sort"])
    parser.add_argument("out", type=Path)
    parser.add_argument("--ideas", type=Path)
    args = parser.parse_args()
    if args.job == "sort" and not args.ideas:
        print("WRONG: give --ideas ideas.json")
        return 1
    ideas = DEMO if args.job == "demo" else json.loads(args.ideas.read_text(encoding="utf-8"))
    wrong = check(ideas)
    if args.job == "demo":                  # the check must also find what is really wrong
        twin = dict(DEMO[1], name="Toast from your loaf", works_by="hot cheese toast goes out for a dry loaf")
        if not any("same idea twice" in line for line in check(DEMO + [twin])):
            wrong.append("the check did not see two ideas that are the same")
    if not wrong:
        args.out.mkdir(parents=True, exist_ok=True)
        if not board(ideas, args.out / "board.png"):
            wrong.append("the board is too full: 9 ideas at most, or shorter names and words")
        text = "\n".join(f"{word}: {idea['name']} ({idea['works_by']})\n  Today: {idea['first']}" for word, idea in picks(ideas))
        (args.out / "picks.txt").write_text(text + "\n", encoding="utf-8")
        print(text)
    for line in wrong:
        print("WRONG:", line)
    if not wrong:
        print(f"OK: {len(ideas)} different ideas, picture in {args.out / 'board.png'}")
    return 1 if wrong else 0


def plain(kind, e, trace):
    """A wrong file or a wrong plan gives one clear line, not a page of code."""
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the list",
            "UnidentifiedImageError": f"this is no picture that can be read: {e}", "JSONDecodeError": f"the list is not proper JSON: {e}",
            "CalledProcessError": "ffmpeg cannot read this file as a film"}.get(kind.__name__)
    if not text and not issubclass(kind, (OSError, ValueError, TypeError, AttributeError, IndexError)):
        return sys.__excepthook__(kind, e, trace)
    print("Stopped:", text or f"this does not have the shape shown at the top of the script ({e})", file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]:
        sys.excepthook = plain
    sys.exit(main())
