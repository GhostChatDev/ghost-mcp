#!/usr/bin/env python3
"""Cut and join phone clips of any size, speed and sound into one good file. The originals are only read.

  python3 join_clips.py demo OUT                     makes three made-up clips, joins them, checks the film
  python3 join_clips.py join plan.json FILM.mp4      joins what the plan says, then checks
  python3 join_clips.py check FILM.mp4 [WxH] [SECONDS]
  python3 join_clips.py sheet FILM.mp4 SHEET.png     12 pictures of the film to look at

plan.json:
{"size": "1080x1920", "fps": 30, "fill": "blur", "loudness": -14,
 "clips": [{"file": "a.mov", "from": 1.2, "to": 4.0},
           {"file": "b.mp4", "from": 0, "to": 3, "fill": "crop", "across": 0.3, "tilt": -1.5, "speed": 1.0, "sound": 1.0}]}
fill: "crop" fills the frame and cuts the sides, "blur" shows all of the clip over a soft copy of itself, "bars" is plain.
across / down: which part a crop keeps, 0 left or top, 1 right or bottom. tilt: degrees, + turns to the right.

Needs Python 3.10, ffmpeg and ffprobe (6 or newer). numpy and Pillow only for the demo.
"""
import hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path

def run(cmd, **k):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **k)
    if r.returncode: sys.exit("ffmpeg said:\n" + r.stderr[-1500:])
    return r

def probe(path):
    if not Path(path).is_file(): sys.exit(f"No such file: {path}")
    d = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]).stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    if not v or "duration" not in d["format"]: sys.exit(f"{path} is no film")
    turn = next((abs(int(float(s["rotation"]))) for s in v.get("side_data_list", []) if "rotation" in s), 0)
    w, h = int(v["width"]), int(v["height"])
    if turn % 180 == 90: w, h = h, w                                  # phones store upright film lying on its side
    rate = lambda t: (lambda n, m: float(n) / float(m or 1) if float(m or 1) else 0)(*(t + "/1").split("/")[:2])
    return dict(w=w, h=h, fps=rate(v["avg_frame_rate"]), fps_top=rate(v["r_frame_rate"]), seconds=float(d["format"]["duration"]),
                sound=float(a.get("duration") or 0) if a else None, codec=v["codec_name"], pix=v.get("pix_fmt"), hz=a and a["sample_rate"],
                hdr=v.get("color_transfer") in ("arib-std-b67", "smpte2084"), sar=v.get("sample_aspect_ratio", "1:1"))

def number(d, key, usual, low, high):
    v = float(d.get(key, usual))
    if not low <= v <= high: sys.exit(f"{key} must be between {low} and {high}, not {v}")
    return v

def picture_chain(c, W, H, fps, fill, hdr):
    f = []
    if hdr:                                                          # bright phone film to normal colours
        f.append("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.7:desat=0:peak=10,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
    speed, tilt = number(c, "speed", 1, .25, 8), number(c, "tilt", 0, -15, 15)
    f += [f"setpts=(PTS-STARTPTS)/{speed}", f"fps={fps}", "scale=trunc(iw*sar/2)*2:trunc(ih/2)*2", "setsar=1"]
    if tilt:                                                         # turn, then zoom just enough to hide empty corners
        f.append(f"scale=2*trunc(iw*K/2):2*trunc(ih*K/2),rotate={tilt}*PI/180:ow=iw/K:oh=ih/K:bilinear=1".replace(
            "K", f"{zoom_for(tilt, c['_shape']):.4f}"))
    x, y = number(c, "across", .5, 0, 1), number(c, "down", .5, 0, 1)
    big = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}:(iw-ow)*{x}:(ih-oh)*{y}"
    small = f"scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos"
    if fill == "crop": body = big
    elif fill == "bars": body = f"{small},pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=0x101014"
    elif fill == "blur":
        q = f"scale={W // 8 * 2}:{H // 8 * 2}:force_original_aspect_ratio=increase,crop={W // 8 * 2}:{H // 8 * 2},gblur=sigma=14,eq=brightness=-0.10:saturation=0.8,scale={W}:{H}"
        return ",".join(f) + f",split[s1][s2];[s1]{q}[back];[s2]{small}[front];[back][front]overlay=(W-w)/2:(H-h)/2"
    else: sys.exit(f"Unknown fill: {fill}")
    return ",".join(f) + "," + body

def zoom_for(tilt, shape):
    from math import sin, cos, radians
    a = abs(radians(tilt)); return cos(a) + max(shape, 1 / shape) * sin(a) + .002

def join(plan_file, out):
    plan_file, out = Path(plan_file), Path(out)
    plan = json.loads(plan_file.read_text(encoding="utf-8-sig")); base = plan_file.parent
    if out.exists(): sys.exit(f"{out} is already there. Give a new name; nothing was written.")
    if not out.parent.is_dir(): sys.exit(f"The folder {out.parent} is not there: make it first.")
    m = re.fullmatch(r"(\d{3,4})x(\d{3,4})", plan.get("size", "1080x1920"))
    if not m: sys.exit("size must look like 1080x1920")
    W, H = (int(v) // 2 * 2 for v in m.groups()); fps = number(plan, "fps", 30, 12, 60); fps = int(fps) if fps == int(fps) else fps
    clips = plan.get("clips") or sys.exit("The plan has no clips")
    total = 0
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        parts = []
        for i, c in enumerate(clips):
            src = (base / c["file"]).resolve(); p = probe(src); c["_shape"] = p["w"] / p["h"]
            a, b = float(c.get("from", 0)), min(float(c.get("to", p["seconds"])), p["seconds"])
            speed = number(c, "speed", 1, .25, 8)
            if b - a < .2: sys.exit(f"{src.name}: less than 0.2 seconds between from and to")
            long = round((b - a) / speed * fps) / fps; total += long    # whole pictures, so sound and picture stay together
            up = max(W / p["w"], H / p["h"]) if c.get("fill", plan.get("fill", "blur")) == "crop" else min(W / p["w"], H / p["h"])
            if up > 1.6: print(f"note: {src.name} is blown up {up:.1f} times and will look soft")
            if speed < 1 and p["fps"] * speed < fps * .8: print(f"note: {src.name} has too few pictures for this speed and will stutter")
            pic = f"[0:v]{picture_chain(c, W, H, fps, c.get('fill', plan.get('fill', 'blur')), p['hdr'])},setsar=1,tpad=stop_mode=clone:stop_duration=1,format=yuv420p[v]"
            snd, s = f"[{0 if p['sound'] is not None else 1}:a]", speed; tempo = []
            while s > 2: tempo.append("atempo=2"); s /= 2
            while s < .5: tempo.append("atempo=0.5"); s *= 2
            tempo.append(f"atempo={s}")
            vol = number(c, "sound", 1, 0, 4)
            snd += f"aformat=sample_fmts=fltp:channel_layouts=mono|stereo,asetpts=PTS-STARTPTS,{','.join(tempo)},aresample=48000,volume={vol},apad,atrim=0:{long:.5f},afade=t=in:d=0.02,afade=t=out:st={long - .02:.5f}:d=0.02[a]"
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", a, "-t", b - a, "-i", src]
            if p["sound"] is None: cmd += ["-f", "lavfi", "-t", b - a, "-i", "anullsrc=r=48000:cl=stereo"]
            part = Path(tmp) / f"{i:03}.mkv"
            run(cmd + ["-filter_complex", pic + ";" + snd, "-map", "[v]", "-map", "[a]", "-t", f"{long:.5f}", "-c:v", "libx264", "-preset", "veryfast",
                       "-crf", "14", "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", "-map_metadata", "-1", part])
            parts.append(part); print(f"{src.name}: {p['w']}x{p['h']}, {p['fps']:.4g} pictures a second, {'with' if p['sound'] is not None else 'no'} sound -> {long:.2f} s")
        lst = Path(tmp) / "list.txt"; lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
        want = number(plan, "loudness", -14, -30, -8)
        said = run(["ffmpeg", "-hide_banner", "-f", "concat", "-i", lst, "-vn", "-af", f"loudnorm=I={want}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]).stderr
        n = json.loads(said[said.rindex("{"):said.rindex("}") + 1]); af = []
        if float(n["input_i"]) > -60:                                # measured first, then turned up or down as a whole
            af = ["-af", f"loudnorm=I={want}:TP=-1.5:LRA=11:measured_I={n['input_i']}:measured_TP={n['input_tp']}:measured_LRA={n['input_lra']}:measured_thresh={n['input_thresh']}:offset={n['target_offset']}:linear=true,aresample=48000"]
        run(["ffmpeg", "-v", "error", "-n", "-f", "concat", "-i", lst, *af, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.5f}", "-movflags", "+faststart", out])
    return check(out, W, H, total, want if af else None)

def check(path, W=None, H=None, seconds=None, want=-14):
    p, bad = probe(path), []
    def need(ok, text): print(("ok    " if ok else "WRONG ") + text); ok or bad.append(text)
    need((W is None or (p["w"], p["h"]) == (W, H)) and p["sar"] in ("1:1", "N/A", None), f"size {p['w']}x{p['h']}, square dots")
    need(p["codec"] == "h264" and p["pix"] == "yuv420p", f"plays everywhere ({p['codec']}, {p['pix']})")
    need(abs(p["fps"] - p["fps_top"]) < .05, f"steady {p['fps']:.4g} pictures a second")
    if seconds: need(abs(p["seconds"] - seconds) < .12, f"{p['seconds']:.2f} s long, planned {seconds:.2f}")
    need(p["sound"] is not None and abs(p["sound"] - p["seconds"]) < .12, "sound is as long as the picture")
    log = run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "blackdetect=d=0.12:pix_th=0.06,freezedetect=n=-60dB:d=1", *(["-af", "ebur128=peak=true"] if p["sound"] else []), "-f", "null", "-"]).stderr
    need("black_start" not in log, "no black holes"); print("note: a part stands still for a second or more" if "freeze_start" in log else "ok    picture never freezes")
    if p["sound"]:
        i, peak = float(re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", log)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", log)[-1])
        if want is not None: need(abs(i - want) < 1.5, f"loudness {i:.1f} LUFS (wanted {want:g})")
        need(peak <= -.5, f"loudest peak {peak:.1f} dB")
    return 1 if bad else 0

def sheet(path, out, cols=4, rows=3):
    s = probe(path)["seconds"]
    run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", f"fps={cols * rows / s:.5f}:start_time=0,scale=-2:360,tile={cols}x{rows}:padding=6:color=0x202024", "-frames:v", "1", out])

def main(a):
    if len(a) == 2 and a[0] == "demo":
        from demo_clips import make
        out = Path(a[1]); out.mkdir(parents=True, exist_ok=True); plan, files = make(out)
        marks = lambda: [hashlib.sha256(f.read_bytes()).hexdigest() for f in files]
        before = marks(); film = out / "film.mp4"; film.unlink(missing_ok=True)
        bad = join(plan, film); sheet(film, out / "sheet.png")
        same = marks() == before; print(("ok    " if same else "WRONG ") + "originals are unchanged"); print("Look at:", out / "sheet.png")
        return 1 if bad or not same else 0
    if len(a) == 3 and a[0] == "join": return join(a[1], a[2])
    if len(a) >= 2 and a[0] == "check":
        W, H = map(int, a[2].split("x")) if len(a) > 2 else (None, None)
        return check(a[1], W, H, float(a[3]) if len(a) > 3 else None)
    if len(a) == 3 and a[0] == "sheet": apart(a[2], a[1]); sheet(a[1], a[2]); return 0
    print(__doc__); return 2

def plain(kind, e, trace):
    """A wrong file, number or plan gives one clear line, not a page of code."""
    if not issubclass(kind, (OSError, ValueError, KeyError, EOFError, TypeError, AttributeError)): return sys.__excepthook__(kind, e, trace)
    text = {"FileNotFoundError": f"not found: {getattr(e, 'filename', '')}", "KeyError": f"{e} is missing in the plan", "JSONDecodeError": f"the plan is not proper JSON: {e}"}
    if re.search("literal|could not convert", str(e)): text["ValueError"] = f"this should be a number: {str(e).split(': ')[-1]}"
    print("Stopped:", text.get(kind.__name__, e), file=sys.stderr)

def apart(out, *read):
    if any(Path(out).resolve() == Path(r).resolve() for r in read): sys.exit(f"{out} is the original: give the new file another name. Nothing was written.")

if __name__ == "__main__":
    if sys.argv[1:2] != ["demo"]: sys.excepthook = plain
    sys.exit(main(sys.argv[1:]))
