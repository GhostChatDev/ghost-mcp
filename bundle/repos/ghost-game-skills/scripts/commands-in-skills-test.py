#!/usr/bin/env python3
"""Do the commands that the skills print really run? python3 scripts/commands-in-skills-test.py [skill ...] [--say]
Takes a fresh copy of skills/, goes through every page and runs its python3, node and godot commands in the order they stand there,
each in its skill's folder with OUT as a folder of its own. A command that needs something only a person has (a game, a file of theirs,
the network) is given a small stand-in from READY, or is counted as not run, with the reason from NOT_RUN: nothing is skipped silently.
The Godot checks of the skills look at a sound small game, where they must be quiet, and at the same game with one fault each, which they must find.
Also loads every script: Python, JavaScript and GDScript. Needs Pillow; GODOT=/path/to/godot and xvfb-run for the Godot ones, lune for Roblox's."""
import os, re, shlex, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
only = [a for a in sys.argv[1:] if not a.startswith("--")]; say = "--say" in sys.argv
godot = os.environ.get("GODOT") or shutil.which("godot")
NOT_RUN = [  # (what stands in the command, why it is not run here)
    (r"scripts/field\.mjs|GAME_FOLDER.*CREDITS", "is a server that stays open"),
    (r"tale\.json|level\.tmj|credits\.mjs GAME_FOLDER", "needs a file of the person's"),
    (r"kit/draw|--kit kit|\bTOOL\b|cli\.mjs|run_in_blender|find_references|find_assets|refs\.mjs|get_font|pip install|world-check|new-world|Editor\.log", "needs the network, another studio or another program"),
    (r"smoke\.mjs|tools/(package|icons)\.mjs|--export-|--main-pack|--build-solutions", "needs a file the reader writes, export templates or C#"),
    (r"arcade\.py +(make|sheet)", "renders for a minute each in Blender: run by hand (the first, steps, is run)"),
    (r"test_heights", "needs four minutes: run by hand"),
    (r"SITE_FOLDER|look_at_ui|playtest\.mjs", "has its own test (model-page-test, look-at-ui-test) or needs a page of the person's"),
    (r"blender-|model_check|check_moves|\.glb\b", "has its own test (model-check-test, blender-to-godot-test) or needs a model"),
    (r"feel_probe|robot\.gd", "has its own test (feel-probe-test)"),
    (r"^godot --path (FOLDER|THIS_FOLDER)( *#| *$)|play_painted|room\.gd -- play|player_demo|one_hour_test", "opens a window to play in"),
    (r"scan\.ply|shots\.json|take best|key\.png|before after both|BEFORE|write-movie|(check|page|--kit) my\.json|my_folder|mine\.json|my\.js\b|my\.txt|my\.png|hero_hurt|PACK|art/style\.json|check frames|mend  ?frames|tiles\.png|place\.ply|tug_strip|jump\.csv|hero\.png foe\.png|same targets|waves\.json|\bmy-game$|GAME_FOLDER/plan|project>?/(docs|design)|path/to/Project", "needs a file of the person's"),
    (r"^godot --headless( --import)?$|--path GAME |--path <project>|<project|<this skill>|GAME_FOLDER$|--path \.", "needs a game of the person's"),
    (r"film\.mjs|make_gifs|agent_test|paint\.cjs ninja", "draws for minutes or needs an AI: run by hand"),
]
bad, ran, left = [], 0, {}
work = tempfile.mkdtemp(prefix="commands-"); skills = os.path.join(work, "skills")
shutil.copytree(os.path.join(root, "skills"), skills, ignore=shutil.ignore_patterns("__pycache__", ".godot"))
libs = os.environ.get("JS_LIBS")                                         # a folder with node_modules, see scripts/code-in-skills-test.py
if libs and os.path.isdir(libs + "/node_modules/@colyseus/sdk"): os.symlink(os.path.abspath(libs) + "/node_modules", skills + "/8-browser-games/multiplayer-with-colyseus/node_modules")   # only there: its browser tool is not the one of the others
else: NOT_RUN.insert(0, (r"two_players", "needs the libraries (JS_LIBS)"))
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", HOME=work, XDG_DATA_HOME=work, XDG_CONFIG_HOME=work, XDG_CACHE_HOME=work)
blender = os.environ.get("BLENDER_PATH") or ""                     # a folder with the Python module bpy, as for scripts/model-check-test.py
def go(args, cwd, limit=170, more={}):
    try: r = subprocess.run(args, cwd=cwd, env={**env, **more}, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=limit); return r.returncode, r.stdout
    except subprocess.TimeoutExpired as e: return 124, f"not finished after {limit} seconds"
    except OSError as e: return 127, str(e)
PICTURE = "from PIL import Image, ImageDraw\nim = Image.new('RGBA', (320, 480))\nd = ImageDraw.Draw(im)\nfor y in range(40):\n    for x in range(20):\n        if 4 < y < 36 and 3 < x < 17: d.rectangle([x*8+60, y*8+40, x*8+67, y*8+47], fill=(60 + x*8, 90, 200 - y*4, 255))\nim.save('made.png')"
HERS = '{"hair": "#c8683c", "coat": "#4a62b0", "eye": ["#30184a", "#7a48c0", "#d8a0ff"]}'
def ready(name, folder, out):
    """What a person has when they come to the page."""
    def put(file, text): open(os.path.join(folder, file), "w").write(text)
    if name == "pixel-anime-character":
        for f in ("my.json", "girl.json", "wizard.json"): put(f, HERS)
        go([sys.executable, "-c", PICTURE], folder)
    if name == "tiles-and-room-art": go([sys.executable, os.path.join(skills, "1-art-and-sprites/one-look-style-guide/scripts/style_page.py"), "demo", folder], folder)
    if name == "film-look-improve": go([sys.executable, "-c", "from PIL import Image, ImageDraw\nfor i in range(8):\n    im = Image.new('RGB', (160, 90), (30, 34, 60)); ImageDraw.Draw(im).rectangle([10 + i*12, 40, 26 + i*12, 70], fill=(240, 200, 90)); im.save(r'%s/f%08d.png' % (OUT, i))".replace("OUT", repr(out))], folder)
    if name == "feel-tricks" and godot:
        game = os.path.join(out, "game"); os.makedirs(game); open(game + "/project.godot", "w").write("config_version=5\n"); go([sys.executable, "scripts/add.py", game], folder)
def printed(text):
    for block in re.findall(r"(?m)^[ \t]*```(?:bash|sh|text|)\n(.*?)^[ \t]*```", text, re.S):
        for line in re.sub(r"\\\n\s*", " ", block).split("\n"):
            if re.match(r"\s*(python3|godot|xvfb-run|lune run|node \S+\.[cm]?js\b)", line): yield line.strip()
    yield from (re.sub(r"\s+", " ", c) for c in re.findall(r"`((?:python3 |godot |lune run |node \S+\.[cm]?js\b)[^`]+)`", re.sub(r"(?ms)^[ \t]*```.*?^[ \t]*```", "", text)))
def follow(folder):
    """One skill: its commands one after the other, as somebody would who follows the page."""
    name = os.path.basename(folder); out = os.path.join(work, "out", name); os.makedirs(out); ready(name, folder, out); done = set(); lines = []
    for line in printed(open(os.path.join(folder, "SKILL.md"), encoding="utf-8").read()):
        cmd = re.sub(r"\s+#.*$", "", line).strip()
        if cmd in done: continue
        done.add(cmd); why = next((w for p, w in NOT_RUN if re.search(p, cmd)), "" if godot or "godot" not in cmd else "Godot 4 is not on this computer")
        if not why and cmd.startswith("lune") and not shutil.which("lune"): why = "needs Lune (cargo install lune)"
        if not why and "arcade.py" in cmd and not blender: why = "needs Blender (BLENDER_PATH)"
        if why: left.setdefault(why, []).append(f"{name}: {cmd}"); continue
        real = re.sub(r"(/(?:whole|full)/path/)?\bOUT(_FOLDER)?\b", out, cmd); real = re.sub(r"(?<=demo )out\b", out, real).replace("THIS_FOLDER", folder).replace("$skill_dir", folder); real = re.sub(r"--path FOLDER\b", "--path " + folder, real); real = re.sub(r"\bmygame\b", os.path.join(out, "mygame"), real, count=1) if "--out mygame" in real else real
        try: args = shlex.split(real)
        except ValueError as e: bad.append(f"{name}: {cmd}: {e}"); continue
        if ">" in args: args = ["bash", "-c", real]                      # writes to a file
        cwd = folder
        at = next((a for a in args if re.search(r"\.(py|mjs|cjs|gd)$", a)), "")
        if at and "--path scripts" not in cmd and not os.path.exists(os.path.join(folder, at)) and os.path.exists(os.path.join(folder, "scripts", at)): cwd = os.path.join(folder, "scripts")
        args = [sys.executable if a == "python3" else godot if a == "godot" else a for a in args]
        if godot in args and "--headless" not in args and args[0] != "xvfb-run": args = ["xvfb-run", "-a"] + args
        if godot in args and "--audio-driver" not in args: args[args.index(godot) + 1:args.index(godot) + 1] = ["--audio-driver", "Dummy"]
        t = time.time(); code, text = go(args, cwd, more={"PYTHONPATH": blender} if "arcade.py" in cmd else {})
        faults = re.findall(r"(?m)^(?:SCRIPT |USER |SHADER )?ERROR: .*|^Traceback.*|^FAIL.*", text)
        faults = [f for f in faults if not re.search(r"resources still in use|RID|ObjectDB|leaked|Unable to open file: .*\.uid", f)]
        lines.append(f"{'ok  ' if not code and not faults else 'BAD '}{time.time() - t:5.1f} s  {name}: {cmd}")
        if code or faults: bad.append(f"{name}: {cmd}\n    ends with {code}: " + "\n    ".join((faults[:3] or []) + text.strip().split("\n")[-4:]))
    return lines
GAME = {"project.godot": """config_version=5
[application]
config/name="Sound"
run/main_scene="res://level.tscn"
[input]
""" + "\n".join(f'{a}={{"deadzone": 0.2, "events": [Object(InputEventKey,"device":-1,"physical_keycode":{k},"pressed":false,"echo":false)]}}' for a, k in (("jump", 32), ("move_left", 65), ("move_right", 68), ("move_up", 87), ("move_down", 83))) + "\n",
"player.gd": """extends CharacterBody2D
func _physics_process(delta: float) -> void:
	velocity.y += 980.0 * delta
	if Input.is_action_just_pressed("jump") and is_on_floor(): velocity.y = -400.0
	velocity.x = Input.get_axis("move_left", "move_right") * 160.0
	move_and_slide()
""",
"player.tscn": """[gd_scene format=3]
[ext_resource type="Script" path="res://player.gd" id="1"]
[sub_resource type="RectangleShape2D" id="s"]
size = Vector2(20, 40)
[sub_resource type="Animation" id="a"]
length = 1.0
[sub_resource type="AnimationLibrary" id="l"]
_data = {&"idle": SubResource("a"), &"run": SubResource("a"), &"attack": SubResource("a")}
[node name="Player" type="CharacterBody2D"]
script = ExtResource("1")
[node name="Shape" type="CollisionShape2D" parent="."]
shape = SubResource("s")
[node name="AnimationPlayer" type="AnimationPlayer" parent="."]
libraries = {&"": SubResource("l")}
[node name="Steps" type="AudioStreamPlayer2D" parent="."]
bus = &"SFX"
""",
"level.tscn": """[gd_scene format=3]
[sub_resource type="BoxMesh" id="b"]
[sub_resource type="Environment" id="e"]
background_mode = 1
ambient_light_source = 2
ambient_light_color = Color(0.6, 0.6, 0.7, 1)
[node name="Level" type="Node3D"]
[node name="Sun" type="DirectionalLight3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 0.7, 0.7, 0, -0.7, 0.7, 0, 5, 0)
[node name="Air" type="WorldEnvironment" parent="."]
environment = SubResource("e")
[node name="Box" type="MeshInstance3D" parent="."]
mesh = SubResource("b")
[node name="Eye" type="Camera3D" parent="."]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 5)
""",
"default_bus_layout.tres": """[gd_resource type="AudioBusLayout" format=3]
[resource]
bus/1/name = &"SFX"
bus/1/solo = false
bus/1/mute = false
bus/1/bypass_fx = false
bus/1/volume_db = 0.0
bus/1/send = &"Master"
"""}
CHECKS = [  # (check, what follows --, the file with the fault, how the fault gets in)
    ("4-godot/godot-2d-movement/assets/test_character_controller.gd", ["res://player.tscn"], "player.gd", lambda s: s.replace("velocity.y = -400.0", "velocity.y = 0.0")),
    ("4-godot/godot-animation/assets/test_animation_states.gd", [], "player.tscn", lambda s: s.replace('&"run"', '&"runn"')),
    ("4-godot/godot-3d-essentials/assets/check_3d_scene.gd", ["res://level.tscn"], "level.tscn", lambda s: s.split('[node name="Eye"')[0]),
    ("4-godot/godot-audio/assets/check_audio_buses.gd", [], "player.tscn", lambda s: s.replace('&"SFX"', '&"SFXX"')),
    ("4-godot/godot-gdscript/assets/check_scripts_compile.gd", [], "player.gd", lambda s: s.replace("move_and_slide()", "move_and_slde()")),
    ("4-godot/godot-nodes-scenes/scripts/check_godot_project.py", [], "player.tscn", lambda s: s.replace("res://player.gd", "res://plyer.gd"))]
def game_checks():
    """Quiet about a sound game, and each finds its own fault. Two scripts of the skills that take no game are tried the same way."""
    n = 0
    if not godot: left.setdefault("Godot 4 is not on this computer", []).extend(c[0] for c in CHECKS); return n
    for check, more, file, spoil in CHECKS:
        for fault in (False, True):
            game = tempfile.mkdtemp(dir=work)
            for f, text in GAME.items(): open(os.path.join(game, f), "w").write(spoil(text) if fault and f == file else text)
            full = os.path.join(skills, check); go([godot, "--headless", "--path", game, "--import"], game)
            code, text = go([sys.executable, full, game] if full.endswith(".py") else [godot, "--headless", "--path", game, "--script", full, "--"] + more, game); n += 1
            if bool(code) != fault: bad.append(f"{check}: {'does not see the fault planted in ' + file if fault else 'FALSE ALARM on a sound game'}\n    " + "\n    ".join(text.strip().split("\n")[-6:]))
    return n
def loads():
    """Every script can at least be read by its language."""
    n = 0; every = [os.path.join(d, f) for d, ds, fs in os.walk(skills) if "node_modules" not in d for f in fs]
    for p in every:
        if p.endswith(".py"):
            n += 1
            try: compile(open(p, encoding="utf-8").read(), p, "exec")
            except SyntaxError as e: bad.append(f"{os.path.relpath(p, skills)}: {e}")
    js = [p for p in every if re.search(r"\.(mjs|cjs)$", p)]
    with ThreadPoolExecutor(4) as pool:
        for p, (code, text) in zip(js, pool.map(lambda p: go(["node", "--check", p], work, 30), js)):
            if code: bad.append(f"{os.path.relpath(p, skills)}: {text.strip()[:300]}")
    return n + len(js)
folders = sorted(d for d, _, fs in os.walk(skills) if "SKILL.md" in fs and (not only or os.path.basename(d) in only))
with ThreadPoolExecutor(4) as pool:
    first = pool.submit(loads) if not only else None; games = pool.submit(game_checks) if not only or "game-checks" in only else None
    for lines in pool.map(follow, folders):
        ran += len(lines)
        if say and lines: print("\n".join(lines), flush=True)
    n = first.result() if first else 0; g = games.result() if games else 0
shutil.rmtree(work, ignore_errors=True)
if say:
    for why, cmds in left.items(): print(f"NOT RUN, {why}:"); print("\n".join("    " + c for c in cmds))
print("\n".join(bad))
print(f"{'FAIL: ' + str(len(bad)) + ' faults,' if bad else 'PASS:'} {ran} printed commands ran as they stand, {n} scripts load, {g} looks at a sound and a broken game; {sum(map(len, left.values()))} not run ({'; '.join(f'{len(c)} {w}' for w, c in left.items())})")
sys.exit(1 if bad else 0)
