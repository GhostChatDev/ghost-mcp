#!/usr/bin/env python3
"""Checks a text before it is sent: invented facts, empty big words, long sentences, versions that are too alike.

  python3 check_words.py demo OUT_FOLDER
  python3 check_words.py check OUT_FOLDER --words words.json

words.json: {"facts": ["Open Sundays 17 to 21", "A flat tyre costs 12 euros"], "seen_first": 120,
             "versions": [{"way_in": "their moment", "text": "..."}, ...]}      one to three versions
Every number and every name in a text must stand in the facts. What is not known is written as [price?].
"seen_first" is how many letters show before "more" (it differs from app to app: look).
Writes words.png: the versions side by side, dark what people see first, pale what is hidden.
Exit 1 when something is wrong. English only. Needs Python 3.10 or newer and Pillow 10.1 or newer.
"""
import argparse
import itertools
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONTS = {
    True: ["/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", "DejaVuSans-Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"],
    False: ["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "DejaVuSans.ttf", "Arial.ttf", "arial.ttf"],
}
EMPTY = ["amazing", "awesome", "best-in-class", "cutting-edge", "cutting edge", "delve", "effortless", "elevate", "exciting",
         "game-changer", "game changer", "game-changing", "groundbreaking", "in today's world", "innovative", "journey", "leverage", "look no further",
         "next level", "next-level", "one-stop", "passionate", "revolutionary", "seamless", "solutions", "state-of-the-art",
         "supercharge", "synergy", "take it to the next", "transform your", "unforgettable", "unleash", "unlock", "world-class",
         "circle back", "reach out", "touch base", "hope this finds you", "hope this email finds", "thrilled to", "humbled", "it's not just"]
NUMBER_WORDS = "two three four five six seven eight nine ten eleven twelve twenty thirty forty fifty sixty hundred thousand million".split()
COMMON = set("""i i'm i'll i've i'd ok am pm monday tuesday wednesday thursday friday saturday sunday mondays tuesdays wednesdays thursdays
fridays saturdays sundays january february march april may june july august september october november december""".split())
DEMO = {
    "seen_first": 120,
    "facts": ["Nadia mends bikes at Canal Street 4", "Open Sundays 17 to 21, others are shut then", "Flat tyre: 12 euros, 20 minutes, no booking",
              "She once walked nine kilometres to work: her chain broke on a Sunday night", "She makes tea"],
    "versions": [
        {"way_in": "Their moment", "text": "Sunday, 19:00. You carry the bike down for tomorrow, and the tyre is flat.\n"
         "Nadia is still open: 20 minutes, 12 euros, no booking.\nSundays, 17 to 21, Canal Street 4."},
        {"way_in": "The fact", "text": "A flat tyre: 12 euros, 20 minutes. On a Sunday evening.\n"
         "Canal Street 4, 17 to 21.\nSave this for the day you need it."},
        {"way_in": "Her own story", "text": "I once walked nine kilometres to work. My chain had broken on a Sunday night, and every shop was shut.\n"
         "So now I open when the others don't: Sundays, 17 to 21.\nBring the bike. I'll put the kettle on.\nNadia, Canal Street 4"},
    ],
}


def font(size: int, bold: bool = False):
    for name in FONTS[bold]:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def words(text: str) -> list[str]:
    return re.findall(r"[^\W\d_]+(?:['’-][^\W\d_]+)*|\d+(?:[.:,]\d+)*", text)


def check(data: dict) -> list[str]:
    wrong, facts = [], " ".join(data["facts"]).lower().replace("’", "'")
    known = {w.lower() for w in words(facts)}
    known |= {w[:-2] for w in known if w.endswith("'s")}
    texts = [v["text"] for v in data["versions"]]
    if not 1 <= len(texts) <= 3:
        return ["give one to three versions"]
    for number, text in enumerate(texts, 1):
        bare = re.sub(r"\[[^\]]*\]", " ", text)             # [price?] is an honest gap
        low = bare.lower().replace("’", "'")
        wrong += [f"version {number}: empty word '{w}'" for w in EMPTY if re.search(rf"\b{re.escape(w)}", low)]
        for sentence in re.split(r"(?<=[.!?:])\s+|\n+", bare):
            tokens = words(sentence)
            if len(tokens) > 25:
                wrong.append(f"version {number}: {len(tokens)} words in one sentence: '{' '.join(tokens[:6])} ...'")
            for place, token in enumerate(tokens):
                small = token.lower().replace("’", "'")
                base = small[:-2] if small.endswith("'s") else small
                if token[0].isdigit() or small in NUMBER_WORDS:
                    # a clock time may be a scene ("Sunday, 19:00"); every other number needs a fact
                    if base not in known and not re.fullmatch(r"\d{1,2}:\d{2}", token):
                        wrong.append(f"version {number}: the number '{token}' is not in the facts")
                elif place and token[0].isupper() and base not in known | COMMON:
                    wrong.append(f"version {number}: the name '{token}' is not in the facts")
        if text.count("!") > 1:
            wrong.append(f"version {number}: {text.count('!')} exclamation marks, one is plenty")
    for (i, one), (j, two) in itertools.combinations(enumerate(texts, 1), 2):
        a, b = [w.lower() for w in words(one)], [w.lower() for w in words(two)]
        if a[:3] == b[:3]:
            wrong.append(f"versions {i} and {j} open with the same words")
        rows = lambda w: {tuple(w[k:k + 3]) for k in range(len(w) - 2)}
        if min(len(a), len(b)) > 5 and len(rows(a) & rows(b)) / min(len(rows(a)), len(rows(b))) > 0.4:
            wrong.append(f"versions {i} and {j} are the same text with other words: take another way in")
    return wrong


def picture(data: dict, out: Path) -> None:
    shown, wide = data["versions"], 560
    image = Image.new("RGB", (40 + (wide + 40) * len(shown), 2600), "#D9DEE7")
    draw, deepest = ImageDraw.Draw(image), 0
    for column, version in enumerate(shown):
        x, y, seen = 40 + column * (wide + 40), 150, data.get("seen_first", 120)
        lines, count = [], 0
        for part in version["text"].split("\n"):
            line = ""
            for word in part.split():
                if line and draw.textlength(line + " " + word, font=font(34)) > wide - 72:
                    lines.append(line)
                    line = word
                else:
                    line = (line + " " + word).strip()
            lines += [line, None]
        tall = sum(46 if line is not None else 18 for line in lines) + 40
        draw.text((x, 60), version["way_in"], font=font(36, True), fill="#182033")
        draw.rounded_rectangle((x, 124, x + wide, 124 + tall), 22, fill="#FFFFFF")
        cut = False
        for line in lines:
            if line is None:
                y, count = y + 18, count + 1
                continue
            left = x + 36
            for word in line.split():
                count += len(word) + 1
                if count > seen and not cut:
                    cut = True
                draw.text((left, y), word, font=font(34), fill="#A7AEBD" if cut else "#182033")
                left += draw.textlength(word + " ", font=font(34))
            y += 46
        deepest = max(deepest, 124 + tall)
    draw.text((40, deepest + 28), f"Dark: the first {data.get('seen_first', 120)} letters. The pale part waits behind 'more'.", font=font(28), fill="#4A546B")
    image.crop((0, 0, image.width, min(2600, deepest + 96))).save(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check a text before it is sent.")
    parser.add_argument("job", choices=["demo", "check"])
    parser.add_argument("out", type=Path)
    parser.add_argument("--words", type=Path)
    args = parser.parse_args()
    if args.job == "check" and not args.words:
        print("WRONG: give --words words.json")
        return 1
    data = DEMO if args.job == "demo" else json.loads(args.words.read_text(encoding="utf-8"))
    wrong = check(data)
    if args.job == "demo":                      # a bad text must be caught as well
        bad = "Unlock an amazing 50% off at Bikeworld, loved by thousands!"
        found = " ".join(check({**DEMO, "versions": [{"way_in": "bad", "text": bad}]}))
        wrong += [f"the check did not see '{w}'" for w in ("unlock", "amazing", "50", "Bikeworld") if w not in found]
    args.out.mkdir(parents=True, exist_ok=True)
    picture(data, args.out / "words.png")
    for number, version in enumerate(data["versions"], 1):
        print(f"{number}. {version['way_in']}: {len(words(version['text']))} words, gaps to fill: {version['text'].count('[')}")
    for line in wrong:
        print("WRONG:", line)
    if not wrong:
        print(f"OK: every number and name is in the facts. Picture: {args.out / 'words.png'}")
    return 1 if wrong else 0


def plain(kind, e, trace):
    """A wrong file or a wrong plan gives one clear line, not a page of code."""
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the file",
            "UnidentifiedImageError": f"this is no picture that can be read: {e}", "JSONDecodeError": f"the file is not proper JSON: {e}",
            "CalledProcessError": "ffmpeg cannot read this file as a film"}.get(kind.__name__)
    if not text and not issubclass(kind, (OSError, ValueError, TypeError, AttributeError, IndexError)):
        return sys.__excepthook__(kind, e, trace)
    print("Stopped:", text or f"this does not have the shape shown at the top of the script ({e})", file=sys.stderr)


if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]:
        sys.excepthook = plain
    sys.exit(main())
