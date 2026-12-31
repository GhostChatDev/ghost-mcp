"""The pictures and the self check behind "python3 figure.py demo OUT", and the table of "python3 figure.py sizes". Nothing to run here by itself."""
import os
import numpy as np
from PIL import Image
import figure as f


def sizes():
    print("| Height | Build | Head | Shoulder row | Waist row | Crotch row | Knee row | Ankle row | Shoulders wide | Waist wide | Thigh, shin | Hand |\n|" + "---|" * 12)
    for height in (48, 64, 75, 96):
        for b in f.BUILDS:
            r, wd, k = f.rows_of(b, height, 17 if height >= 70 or b == "child" else 13)
            print("| %d | %s | %d | %d | %d | %d | %d | %d | %d | %d | %d, %d | %d |" % (height, b, r[0], *(round(v) for v in r[1:6]), round(14 * wd[0] * k), round(8.5 * wd[1] * k), round(6 * wd[3] * k), round(4 * wd[4] * k), max(2, round(3.4 * k * wd[0] ** 0.5))))


def demo(out):
    """Makes all pictures and gives back the faults in plain words."""
    os.makedirs(out, exist_ok=True); book = f.BOOK; pal = f.palette(); pics = []; bad = []
    for who in book["cast"]:
        img, letters = f.figure(who["outfit"], who["hair"], who["look"], who["build"], who["height"], f.palette(who["colours"])); pics.append(f.crop(img))
        bad += [f"{who['outfit']}: {b}" for b in f.check(img, letters)]; cloths = {p["m"] for p in book[who["outfit"]] if "m" in p} - {"skin"}
        if len(cloths) > 6: bad.append(f"{who['outfit']}: {len(cloths)} materials, more than 6")
        Image.fromarray(pics[-1]).save(os.path.join(out, who["outfit"] + ".png"))
    f.board(pics, 6).save(os.path.join(out, "cast.png")); f.board([np.where(p[..., 3:] > 0, np.array([20, 20, 30, 255], np.uint8), p) for p in pics], 3, ground=(200, 204, 214)).save(os.path.join(out, "black.png"))
    for view in ("right", "front", "side", "small"): pic, b = f.heads(view, pal); pic.save(os.path.join(out, f"heads_{view}.png")); bad += b
    f.board([f.crop(f.figure(height=h)[0]) for h in (48, 64, 75, 96)] + [f.crop(f.figure("coat", "messy", "cool", b, h)[0]) for b, h in (("man", 78), ("broad", 81), ("child", 54))], 4).save(os.path.join(out, "sizes.png"))
    extra = [f.crop(f.figure("coat", "bob", "cool", item="spear", add="scarf")[0]), *(f.crop(f.figure("robe", "long", "angry", "man", h, f.palette({"hair": "#dcdce4", "coat": "#4a3f8a"}), "staff", "beard,hat")[0]) for h in (64, 78)),
             f.crop(f.figure("armour", "spiky", "calm", "man", 78, item="sword")[0]), f.crop(f.figure("cape", "tail", "smile", item="spear")[0])]
    f.board(extra, 5).save(os.path.join(out, "extras.png")); bad += [f"extra: {b}" for p in extra for b in f.check(np.pad(p, ((1, 1), (1, 1), (0, 0))))]
    bad += [f"grid [{n}]: rows are not all the same length" for n, (_, g) in f.GRIDS.items() if len({len(r) for r in g}) != 1]
    bad += [f"grid [{n}]: the letter {c} has no colour" for n, (_, g) in f.GRIDS.items() for c in sorted(set("".join(g)) - set(f.LETTERS) - {"."})]
    a, b = f.figure()[0], f.figure(pal=f.palette({"hair": "#c8683c", "coat": "#4a62b0"}))[0]
    if (a == b).all() or (a[..., 3] != b[..., 3]).any(): bad.append("another palette must change colours and no shape")
    dirty = f.figure()[0]; dirty[2, 2] = (255, 0, 0, 255); dirty[40, 4] = (9, 9, 9, 120)
    if len(f.check(dirty)) < 2: bad.append("the check does not see planted dirt")
    return bad
