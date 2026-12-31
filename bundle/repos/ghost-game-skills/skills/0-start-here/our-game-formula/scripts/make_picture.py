#!/usr/bin/env python3
"""python3 make_picture.py: draws ../example.png from the example plan of test_plan.py. Needs Pillow."""
import contextlib, io, os, re, tempfile
from PIL import Image, ImageDraw, ImageFont
import check_plan, new_plan, test_plan

HERE = os.path.dirname(os.path.abspath(__file__))
INK, PAPER, GREY, ACCENT, GREEN = (30, 24, 36), (246, 240, 228), (150, 146, 140), (214, 90, 52), (60, 120, 80)
STEPS = [("1 Idea", "check says PASS"), ("2 Story on paper", "you say yes"), ("3 Gray boxes", "\"one more\""),
         ("4 One full room", "room 2 is as good"), ("5 Look at films", "marks of 7 or more"),
         ("6 Fix the worst", "9, or gains stop"), ("7 Robots test", "one command green"),
         ("8 Play on phone", "3 friends finish")]


def font(size, bold=False):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        with contextlib.redirect_stdout(io.StringIO()):
            new_plan.main([tmp] + test_plan.GOOD)
        bad, n, total = check_plan.check(tmp)
    rooms = [(r.split("|")[0], float(r.split("|")[1]), r.split("|")[3])
             for r in (test_plan.GOOD[i + 1] for i, a in enumerate(test_plan.GOOD) if a == "--room")]
    im = Image.new("RGB", (1200, 760), PAPER)
    d = ImageDraw.Draw(im)
    d.text((30, 20), "The game formula: build small, look, fix, repeat", font=font(32, True), fill=INK)
    for i, (title, done) in enumerate(STEPS):
        x, y = 30 + (i % 4) * 290, 100 + (i // 4) * 150
        hot = 3 <= i <= 5
        d.rounded_rectangle((x, y, x + 258, y + 96), 12, fill=(255, 252, 246), outline=ACCENT if hot else INK, width=4 if hot else 2)
        d.text((x + 14, y + 14), title, font=font(19, True), fill=INK)
        d.text((x + 14, y + 48), "done when:", font=font(14), fill=GREY)
        d.text((x + 14, y + 68), done, font=font(17), fill=GREEN)
        if i % 4 < 3:
            d.polygon([(x + 265, y + 40), (x + 283, y + 48), (x + 265, y + 56)], fill=INK)
    d.text((30, 352), "Orange steps 4 to 6 repeat for every new room.", font=font(18), fill=ACCENT)
    d.text((30, 400), f"The example plan: {n} rooms, {total:g} of 10 minutes, check_plan says {'FAIL' if bad else 'PASS'}",
           font=font(23, True), fill=INK)
    x = 30.0
    for k, (name, mins, trick) in enumerate(rooms):
        w = 1140 * mins / 10
        box = (x, 450, x + w - 10, 640)
        d.rectangle(box, fill=(196, 192, 186), outline=INK, width=2)
        floor = 612
        d.rectangle((x + 2, floor, x + w - 12, 638), fill=(120, 116, 112))
        hx = x + 40  # a gray-box hero with a long ladle
        d.rectangle((hx - 10, floor - 44, hx + 10, floor), fill=(70, 66, 74))
        d.ellipse((hx - 13, floor - 68, hx + 13, floor - 42), fill=(70, 66, 74))
        d.line((hx + 4, floor - 24, hx + 48, floor - 58), fill=INK, width=5)
        d.ellipse((hx + 42, floor - 72, hx + 62, floor - 52), outline=INK, width=5)
        tx = x + w - 62
        if k == 0:  # gate
            for j in range(4):
                d.rectangle((tx + j * 11, floor - 80, tx + j * 11 + 5, floor), fill=ACCENT)
        elif k == 1:  # steam
            for j in range(4):
                d.ellipse((tx - 4 + (j % 2) * 14, floor - 34 - j * 26, tx + 30 + (j % 2) * 14, floor - 6 - j * 26), outline=ACCENT, width=4)
        elif k == 2:  # sliding ice
            d.polygon([(tx - 40, floor), (tx + 40, floor), (tx + 26, floor - 12), (tx - 26, floor - 12)], fill=(150, 200, 224), outline=INK)
            d.line((tx - 24, floor - 34, tx + 24, floor - 34), fill=ACCENT, width=4)
            d.polygon([(tx + 24, floor - 42), (tx + 38, floor - 34), (tx + 24, floor - 26)], fill=ACCENT)
        else:  # pot with a lid
            d.rounded_rectangle((tx - 22, floor - 46, tx + 34, floor), 10, fill=(70, 66, 74))
            d.arc((tx - 24, floor - 86, tx + 36, floor - 54), 180, 360, fill=ACCENT, width=7)
        d.text((x + 10, 460), f"{name}  {mins:g} min", font=font(18, True), fill=INK)
        words, line, row = trick.split(), "", 0
        for word in words + [None]:
            if word is None or d.textlength((line + " " + word).strip(), font=font(15)) > w - 30:
                d.text((x + 10, 488 + row * 20), line, font=font(15), fill=INK)
                line, row = word or "", row + 1
            else:
                line = (line + " " + word).strip()
        x += w
    d.rectangle((30 + 1140 * total / 10, 450, 1160, 640), outline=GREY, width=2)
    d.text((30 + 1140 * total / 10 + 14, 535), "spare", font=font(16), fill=GREY)
    d.text((30, 670), "One room, one trick of its own. Hero in gray boxes before any art.", font=font(20), fill=INK)
    d.text((30, 706), "A second pair of eyes. Never remove a failing check. Make everything your own.", font=font(20, True), fill=INK)
    out = os.path.join(HERE, "..", "example.png")
    im.save(out, optimize=True)
    print("wrote", os.path.normpath(out), os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
