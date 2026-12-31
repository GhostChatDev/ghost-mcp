#!/usr/bin/env python3
"""Idle, run, turn, jump, fall, land and roll of a small hero, drawn from joint angles, with a check for sliding feet.
  python3 move.py demo OUT                               story.gif (all moves in a row), feet.gif (standing and sliding feet), hero.png and hero.json
                                                         (a see-through sheet to try in a game), sheet.png (to look at), then checks itself (exit 1 if wrong)
  python3 move.py feet --tall 64 --speed 270 --stride 134 [--pictures 8]     says how fast the run must play: tall in px, speed in px a second, stride = px of one round"""
import argparse, json, math, os, sys
from PIL import Image, ImageDraw
import moves as M
from figure import Stage, font, joints, save_gif

SPEED = 4.2                 # body heights a second
ROLL_WAY = 1.9              # body heights of a roll
ROW = ["idle", "run", "turn", "jump", "land", "roll"]
WORDS = {"turn": ["brake", "swap", "push"], "jump": ["crouch", "take off", "rise", "top", "fall"], "land": ["touch", "squash", "up"]}


def story():
    """Every step of 1/60 s: (move, pose, x, y, looks right). The rules give speed and place, the pictures follow them."""
    out, state = [], {"x": .9, "y": 0.0, "right": True, "u": 0.0}

    def put(name, steps, pose_at, speed=lambda k: 0, height=lambda k: 0, blend=0):
        """blend: over so many steps the last pose turns into the new one."""
        old = out[-1][1] if out else None
        for k in range(steps):
            state["x"] += speed(k) / 60 * (1 if state["right"] else -1)
            state["u"] += speed(k) / 60 / M.STRIDE                # the run is driven by the way he goes, never by a clock
            p = pose_at(k)
            if old and k < blend:
                p = M.mix(old, p, (k + 1) / (blend + 1))
            out.append((name, p, state["x"], height(k), state["right"]))

    def leap():
        up, down, tall = 20, 17, 1.35
        put("jump", 2, lambda k: M.CROUCH, lambda k: SPEED, blend=1)
        h = lambda k: tall * (1 - (1 - (k + 1) / up) ** 2) if k < up else tall * (1 - ((k + 1 - up) / down) ** 2)
        put("jump", 4, lambda k: M.TAKEOFF, lambda k: SPEED, h, 3)
        put("jump", 9, lambda k: M.RISE, lambda k: SPEED, lambda k: h(k + 4), 4)
        put("jump", 10, lambda k: M.APEX, lambda k: SPEED, lambda k: h(k + 13), 6)
        put("fall", up + down - 23, lambda k: M.FALL, lambda k: SPEED, lambda k: h(k + 23), 6)

    calm = lambda k: M.idle((k / 54) % 1)
    go = lambda k: M.run(state["u"])
    put("idle", 54, calm)
    put("run", 42, go, lambda k: SPEED * min(1, (k + 1) / 5), blend=5)
    leap()
    put("land", 5, lambda k: M.LAND, lambda k: SPEED * .8, blend=2)
    put("roll", 25, lambda k: M.roll(k / 24), lambda k: ROLL_WAY * 60 / 25, blend=3)
    put("turn", 4, lambda k: M.BRAKE, lambda k: 1.6 - .4 * k, blend=2)
    state["right"] = False
    put("turn", 3, lambda k: M.SWAP)
    put("turn", 3, lambda k: M.PUSH, lambda k: 1.5 * (k + 1), blend=1)
    state["u"] = .5 + .30                                         # the run goes on with the foot that has just pushed
    put("run", 44, go, lambda k: SPEED, blend=4)
    leap()
    put("land", 6, lambda k: M.LAND, lambda k: max(0, 1.2 - .5 * k), blend=2)
    put("land", 5, lambda k: M.UP, blend=3)
    put("idle", 40, calm, blend=8)
    left = state["x"] - .9
    state["u"] = 0
    put("run", max(1, round(left / SPEED * 60)) if left > .1 else 1, go, lambda k: SPEED, blend=4)
    state["right"] = True
    put("turn", 3, lambda k: M.SWAP)
    put("idle", 10, calm, blend=5)
    return out


def draw_story(steps, path, tall=72):
    w, h, ims = 700, 236, []
    for name, pose, x, y, right in steps:
        st = Stage(w, h, tall, h - 40, ss=3)
        for i in range(0, w, 72):
            st.d.rectangle((i * 3, (h - 40) * 3, i * 3 + 5, (h - 33) * 3), fill="#3b4764")
        g = max(.35, 1 - y * .45) * .20 * st.k                    # shadow: small when he is high
        cx, cy = x * tall * 3, (h - 40) * 3
        st.d.ellipse((cx - g, cy - 5, cx + g, cy + 11), fill="#1a2030")
        lifted = dict(pose, hip=(pose["hip"][0], pose["hip"][1]))
        st.ground -= y * st.k
        st.figure(lifted, x * tall, flip=not right)
        im = st.done()
        ImageDraw.Draw(im).text((12, 9), name, font=font(15), fill="#e9eef8")
        ims.append(im)
    save_gif(path, ims, [1] * len(ims))


def stand(rate, steps=60, speed=SPEED):
    """Where the balls of the feet are on the ground, over some steps. rate: how fast the run plays; 1 is right."""
    out = []
    for k in range(steps):
        walked, u = speed / 60 * k, speed / 60 * k / M.STRIDE * rate
        out.append((walked, u, joints(M.run(u))))
    return out


def slide(rate, tall):
    """The furthest a standing foot wanders on the ground, in px."""
    worst, start = 0, {}
    for walked, u, j in stand(rate, 240):
        for s, off in (("n", 0), ("f", .5)):
            if (u + off) % 1 < M.STAND:
                x = (j["ball_" + s][0] + walked) * tall
                start.setdefault(s, x)
                worst = max(worst, abs(x - start[s]))
            else:
                start.pop(s, None)
    return worst


def draw_feet(path, tall=104):
    w, h, ims = 420, 176, []
    lanes = [("the round fits the speed: feet stand", 1.0), ("the same run, played at half speed: feet slide", .5)]
    both = [stand(r) for _, r in lanes]
    for k in range(60):
        big = Image.new("RGB", (w, h * 2))
        for n, (words, rate) in enumerate(lanes):
            walked, u, j = both[n][k]
            st, x0 = Stage(w, h, tall, h - 28, ss=3), 200
            for i in range(-2, 8):                                # posts of the ground go by
                x = (x0 + (i * M.STRIDE / 4 - walked % (M.STRIDE / 4)) * tall) * 3
                st.d.rectangle((x, (h - 28) * 3, x + 6, (h - 20) * 3), fill="#46557a")
            st.figure(M.run(u), x0)
            for s, off in (("n", 0), ("f", .5)):
                v = (u + off) % 1
                if v < M.STAND:                                   # a line from where the foot came down to where it is now
                    came = M.FRONT - v / rate * M.STRIDE
                    a, b = st.at((came, 0), x0), st.at((j["ball_" + s][0], 0), x0)
                    st.d.line((a[0], a[1] + 30, b[0], b[1] + 30), fill="#ff5d4d", width=12)
                    st.d.ellipse((a[0] - 12, a[1] + 18, a[0] + 12, a[1] + 42), fill="#7ddc8b" if abs(a[0] - b[0]) < 6 else "#ff5d4d")
            im = st.done()
            ImageDraw.Draw(im).text((12, 9), words, font=font(14), fill="#e9eef8")
            big.paste(im, (0, h * n))
        ims.append(big)
    save_gif(path, ims, [1] * 60)


def points(pose, tall):
    """Places on the body in px from the feet, y down: where hair, scarf, a lamp or a blade are fastened in this picture."""
    j, a = joints(pose), math.radians(pose.get("head", 0) + pose.get("spin", 0))
    j["hair"] = (j["head"][0] - .097 * math.cos(a), j["head"][1] + .097 * math.sin(a))
    n = [(b - h) / .29 for h, b in zip(j["hip"], j["chest"])]
    j["neck"] = (j["chest"][0] + n[0] * .03 - n[1] * .065, j["chest"][1] + n[1] * .03 + n[0] * .065)
    return {k: [round(j[p][0] * tall, 1), round(-j[p][1] * tall, 1)] for k, p in (("head", "head"), ("hair", "hair"), ("neck", "neck"), ("chest", "chest"), ("hip", "hip"), ("hand", "hand_n"))}


def sheets(out, tall=64):
    """hero.png: see-through cells for a game. sheet.png: the same poses bigger, with words."""
    cw, ch, foot_x, foot_y = 104, 88, 50, 80
    cols = max(len(p) for p in M.SET.values())
    hero = Image.new("RGBA", (cw * cols, ch * len(ROW)), (20, 26, 43, 0))
    look = Image.new("RGB", (156 * cols, 168 * len(ROW)), "#1b2234")
    d, data = ImageDraw.Draw(look), {}
    for y, name in enumerate(ROW):
        for x, (pose, n) in enumerate(M.SET[name]):
            st = Stage(cw, ch, tall, foot_y, back=None)
            st.figure(pose, foot_x)
            hero.paste(st.done(), (x * cw, y * ch))
            st = Stage(152, 146, 104, 130)
            st.figure(pose, 74)
            look.paste(st.done(), (x * 156, y * 168))
            words = WORDS.get(name, [f"{name} {i + 1}" for i in range(8)])[x]
            d.text((x * 156 + 6, y * 168 + 147), words + (f"  {n} step{'s' if n > 1 else ''}" if n else "  by distance" if name == "run" else "  held"), font=font(13), fill="#c9d3ea")
        data[name] = {"row": y, "pictures": len(M.SET[name]), "steps": [n for _, n in M.SET[name]], "loop": name in ("idle", "run"), "points": [points(p, tall) for p, _ in M.SET[name]]}
    hero.save(os.path.join(out, "hero.png"), optimize=True)
    look.quantize(64, dither=0).save(os.path.join(out, "sheet.png"), optimize=True)
    # "frames" and "clips": the form all our tools read (godot-sprites-from-sheet, sprite-sheet-packer). The rest is for hero_pictures.gd.
    order = [(y, x, n, name) for y, name in enumerate(ROW) for x, (_, n) in enumerate(M.SET[name])]
    run_ms = 1000 * M.STRIDE / SPEED / len(M.SET["run"])            # right at SPEED only; hero_pictures.gd goes by the way instead
    frames = [{"x": x * cw, "y": y * ch, "w": cw, "h": ch, "px": foot_x, "py": foot_y, "ms": round(n * 1000 / 60 if n else run_ms if name == "run" else 100, 1)} for y, x, n, name in order]
    at = {name: [i for i, o in enumerate(order) if o[3] == name] for name in ROW}
    clips = {name: {"frames": at[name][:3] if name == "jump" else at[name], "loop": name in ("idle", "run")} for name in ROW}
    clips.update({"top": {"frames": at["jump"][3:4], "loop": False}, "fall": {"frames": at["jump"][4:], "loop": False}})
    with open(os.path.join(out, "hero.json"), "w", encoding="utf-8") as f:
        json.dump({"image": "hero.png", "frames": frames, "clips": clips, "cell": [cw, ch], "feet": [foot_x, foot_y], "tall": tall, "stride_px": round(M.STRIDE * tall, 1), "roll_px": round(ROLL_WAY * tall, 1), "moves": data}, f, indent=1)
    return hero


def check(steps, hero):
    bad = []
    good, half = slide(1, 64), slide(.5, 64)
    print(f"a standing foot wanders {good:.2f} px at 64 px body height; played at half speed {half:.1f} px")
    leaps = []
    for (_, p, x, y, r), (_, q, x2, y2, r2) in zip(steps, steps[1:]):
        if r == r2:
            a, b = joints(p), joints(q)
            leaps.append(max(math.dist(a[k], b[k]) for k in ("head", "hip", "hand_n", "ball_n", "ball_f")))
    low = min(min(v[1] for k, v in joints(p).items() if k[:4] in ("ball", "heel")) + y for _, p, x, y, _ in steps)
    area = [s[0] * s[1] for name in M.SET for p, _ in M.SET[name] for s in [p.get("scale", (1, 1))]]
    u = [M.run(i / 60) for i in range(61)]
    both_up = sum(min(joints(p)["ball_n"][1], joints(p)["ball_f"][1]) > .01 for p in u[:60]) / 60
    print(f"biggest jump of a hand, foot or head between two steps {max(leaps):.2f} body heights, lowest foot {low:.3f}, in the air {both_up:.0%} of a round")
    inside = all(hero.crop((x, y, x + 104, y + 88)).getbbox() is None or all(hero.getchannel("A").crop(b).getextrema()[1] == 0 for b in ((x, y, x + 1, y + 88), (x + 103, y, x + 104, y + 88), (x, y, x + 104, y + 1)))
                 for y in range(0, hero.height, 88) for x in range(0, hero.width, 104))
    for ok, words in ((good < 1, "standing feet slide"), (half > 10, "the check does not notice sliding feet"), (max(leaps) < .40, "a hand or foot jumps from one place to another"),
                      (low > -.02, "a foot is in the ground"), (max(area) < 1.03 and min(area) > .97, "squash changes his size"), (.2 < both_up < .6, "a run needs time with both feet in the air"),
                      (inside, "a picture is cut off at the edge of its cell"), (abs(steps[0][2] - steps[-1][2]) < .1, "the story does not end where it began")):
        if not ok:
            bad.append(words)
    return bad


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=["demo", "feet"])
    a.add_argument("out", nargs="?")
    for name, v in (("--tall", 64), ("--speed", 270), ("--stride", 0), ("--pictures", 8)):
        a.add_argument(name, type=float, default=v)
    o = a.parse_args()
    if o.what == "feet":
        if min(o.tall, o.speed, o.pictures) <= 0 or o.stride < 0:
            a.error("--tall, --speed, --stride and --pictures must be more than 0")
        stride = o.stride or M.STRIDE * o.tall
        rounds, each = o.speed / stride, 60 * stride / o.speed / o.pictures
        print(f"{rounds:.2f} rounds a second, {rounds * o.pictures:.1f} pictures a second, one picture for {stride / o.pictures:.1f} px of way ({each:.1f} steps)")
        print(f"in the game: picture = int(way / {stride:g} * {o.pictures:g}) % {o.pictures:g}")
        print(f"{o.speed / o.tall:.1f} body heights a second, a round is {stride / o.tall:.2f} body heights" + ("" if 1.5 <= stride / o.tall <= 2.8 else ": unusual for a run (1.5 to 2.8), draw longer or shorter steps"))
        if each < 2:
            print("under 2 steps for a picture: draw a longer stride or fewer pictures")
        return 0
    if not o.out:
        a.error("demo needs a folder")
    os.makedirs(o.out, exist_ok=True)
    steps = story()
    draw_story(steps, os.path.join(o.out, "story.gif"))
    draw_feet(os.path.join(o.out, "feet.gif"))
    bad = check(steps, sheets(o.out))
    print("\n".join(bad) or "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
