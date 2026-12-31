#!/usr/bin/env python3
"""Does the code that the skills print really work? python3 scripts/code-in-skills-test.py [words of a path] [--all]
Takes every code block out of skills/**/*.md and gives it to the real thing: GDScript and Godot shaders to Godot (GODOT=/path/to/godot),
JavaScript to TypeScript with the libraries' own types (JS_LIBS=a folder with node_modules, see LIBS), C# to Microsoft's compiler (dotnet) with
Godot's and Unity's libraries, Roblox code to the Luau compiler and the list of all classes, the rest to its own parser. C++ is not checked.
A block is a piece of a game: names it does not explain are taken as the game's. A name that Godot or the library does not have is a fault.
Not run: the blocks are read by the compiler, not played. Blocks marked "Godot 3", "old" or "wrong" in the line before are left out."""
import ast, json, os, re, shutil, subprocess, sys, tempfile, textwrap
from concurrent.futures import ThreadPoolExecutor
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIBS = "typescript three @types/three phaser pixi.js tone animejs motion @tsparticles/engine @tsparticles/slim canvas-confetti zzfx littlejsengine colyseus @colyseus/sdk boardgame.io react @types/react playwright @types/node luau-web luaparse @rbxts/types"
only = [a for a in sys.argv[1:] if not a.startswith("--")]
blocks = []                                                       # (language, page:line, code)
for d, ds, fs in os.walk(os.path.join(root, "skills")):
    ds.sort()
    for f in sorted(fs):
        page = os.path.relpath(os.path.join(d, f), root)
        if not f.endswith(".md") or only and not any(o in page for o in only): continue
        text = open(os.path.join(root, page), encoding="utf-8").read()
        for m in re.finditer(r"(?m)^([ \t]*)```([\w+-]+)[^\n]*\n(.*?)^[ \t]*```", text, re.S):
            before = text[:m.start()].rstrip().split("\n")[-1]
            if re.search(r"(?i)\b(godot 3|do not copy|wrong:|old:)", before + m[3].split("\n")[0]): continue
            blocks.append((m[2].lower(), f"{page}:{text[:m.start()].count(chr(10)) + 2}", textwrap.dedent(m[3])))
# --planted: does each part find a fault of its own kind, and leave the sound twin alone? (language, page, sound, spoiled, a word of the fault)
PLANTED = [("gdscript", "godot-x", "extends Node2D\nfunc _ready() -> void:\n\tposition = Vector2.ONE\n", "extends Node2D\nfunc _ready() -> void:\n\tvar t := create_tween()\n\tt.tween_everything(1)\n", "tween_everything"),
    ("gdshader", "godot-x", "shader_type canvas_item;\nvoid fragment() { COLOR.a = 0.5; }\n", "shader_type canvas_item;\nvoid fragment() { COLOUR.a = 0.5; }\n", "COLOUR"),
    ("js", "threejs-x", "const m = new THREE.Mesh(); m.position.set(1, 2, 3);\n", "const m = new THREE.Mesh(); m.position.setAll(1);\n", "setAll"),
    ("js", "phaser-x", "class A extends Phaser.Scene { create() { this.add.image(1, 2, 'a'); } }\n", "class A extends Phaser.Scene { create() { this.add.picture(1, 2, 'a'); } }\n", "picture"),
    ("csharp", "unity-x", "public class A : MonoBehaviour { void Start() { GetComponent<Rigidbody>().AddForce(Vector3.up); } }\n", "public class A : MonoBehaviour { void Start() { GetComponent<Rigidbody>().PushHard(Vector3.up); } }\n", "PushHard"),
    ("csharp", "unity-x", "void Update() { transform.Rotate(0f, 1f, 0f); }\n", "void Update() { transform.Spin(1f); }\n", "Spin"),
    ("csharp", "godot-x", "public partial class A : Node2D { public override void _Ready() { GD.Print(Position); } }\n", "public partial class A : Node2D { public override void _Ready() { GD.Prnt(Position); } }\n", "Prnt"),
    ("lua", "roblox-x", 'local Players = game:GetService("Players")\nPlayers.PlayerAdded:Connect(function(p) print(p.UserId) end)\n', 'local Players = game:GetService("PlayerService")\n', "PlayerService"),
    ("lua", "roblox-x", 'local p = Instance.new("Part")\np.Material = Enum.Material.Neon\n', 'local p = Instance.new("Part")\np.Material = Enum.Material.Glowing\n', "Glowing"),
    ("lua", "roblox-x", 'local h: Humanoid = c:WaitForChild("Humanoid")\nh:MoveTo(Vector3.zero)\n', 'local h: Humanoid = c:WaitForChild("Humanoid")\nh:WalkOver(Vector3.zero)\n', "WalkOver"),
    ("lua", "roblox-x", 'local n = 1\nn += 1\n', 'local h: Humanoid = c.H\nh:LoadAnimation(a)\n', "retired"),
    ("lua", "roblox-x", "local a = if x then 1 else 2\n", "local a = = 2\n", "Lua:"), ("lua", "love2d-x", "function love.draw() love.graphics.print('a') end\n", "function love.draw( love.graphics.print('a') end\n", "Lua:"),
    ("python", "x", "print(1)\n", "print(1\n", "python"), ("json", "x", '{"a": 1}', '{"a": 1,}', "json"), ("go", "x", "a := 1\n", "a := := 1\n", "go"), ("bash", "x", "echo a\n", "echo 'a\n", "bash")]
if "--planted" in sys.argv: blocks = [b for i, (l, w, good, spoiled, _) in enumerate(PLANTED) for b in ((l, f"skills/0/{w}{i}good/SKILL.md:1", good), (l, f"skills/0/{w}{i}bad/SKILL.md:1", spoiled))]
faults, notes, seen = [], [], {}
def of(*langs): return [b for b in blocks if b[0] in langs]
def tell(where, line, what):
    page, first = where.rsplit(":", 1); faults.append(f"{page}:{int(first) + max(line - 1, 0)}: {what}")


# ---- Godot ----------------------------------------------------------------------------------------------------------------------
TRY = '''extends SceneTree
func _init() -> void:
	for f in DirAccess.get_files_at("res://b"):
		if f.ends_with(".gd"):
			print("@@ ", f)
			var s := GDScript.new(); s.source_code = FileAccess.get_file_as_string("res://b/" + f); s.reload()
	print("@@ end"); quit()
'''
def dress(code):
    """The block as a whole script, and which of its lines each line was."""
    code = re.sub(r"\bconst (\w+)\s*(?::=|:\s*\w+\s*=|=)\s*(?:pre)?load\(", r"var \1 = load(", code).replace("preload(", "load(")   # the game's files are not here
    lines = code.split("\n"); head, top, body = [], [], []; where = "top"; open_ = 0
    for n, l in enumerate(lines, 1):
        l = re.sub(r"^( {4})+", lambda m: "\t" * (len(m[0]) // 4), l)
        bare = l and not l[0].isspace() and open_ <= 0
        if bare and not l.startswith("#"):
            where = "head" if re.match(r"(@tool|class_name|extends|@icon|@static_unload)\b", l) else "top" if re.match(r"(@?(export|onready|rpc|abstract|warning_ignore)\w*|static|func|signal|enum|class|const|var)\b", l.lstrip("@")) or re.match(r"[@]", l) else "body"
        if where == "top" and re.match(r"(var|const)\b", l) and body and not re.search(r"(?m)^(@|func|static|signal)", code): where = "body"
        {"head": head, "top": top, "body": body}[where].append((n, l))
        s = re.sub(r"\"[^\"\n]*\"|'[^'\n]*'|#.*", "", l); open_ += sum(s.count(c) for c in "([{") - sum(s.count(c) for c in ")]}")
    out = head if any(re.search(r"^extends|^class_name.*extends", l) for _, l in head) else head + [(0, "extends " + ("CharacterBody3D" if re.search(r"Vector3|3D\b", code) and "velocity" in code else "CharacterBody2D" if re.search(r"velocity|is_on_floor|move_and_slide", code) else "Node3D" if re.search(r"3D\b|Vector3|Basis\(", code) else "Control" if re.search(r"custom_minimum|grab_focus|_gui_input|add_theme", code) else "Node2D"))]
    if body: top += [(0, "func _block_() -> void:")] + [(n, "\t" + l) for n, l in body] + [(0, "\tpass")]
    return out + [(0, "#VARS")] + top
def godot():
    g = os.environ.get("GODOT") or shutil.which("godot"); mine = [b for b in of("gdscript", "gd") if "..." not in re.sub(r"#.*|\"[^\"]*\"", "", b[2])]
    if not g: notes.append(f"NOT CHECKED: Godot 4 is not on this computer (GODOT=/path), {len(mine)} blocks"); return
    skipped = len(of("gdscript", "gd")) - len(mine)
    tmp = tempfile.mkdtemp(prefix="blocks-"); os.mkdir(tmp + "/b"); open(tmp + "/project.godot", "w").write("config_version=5\n[debug]\ngdscript/warnings/unsafe_method_access=2\ngdscript/warnings/unsafe_property_access=2\n"); open(tmp + "/try.gd", "w").write(TRY)
    made = {f"{i:03d}.gd": [w, dress(c), {}, []] for i, (_, w, c) in enumerate(mine)}; todo = set(made)
    for _ in range(14):                                           # a name nobody explains is the game's: declare it and ask again
        if not todo: break
        shutil.rmtree(tmp + "/b"); os.mkdir(tmp + "/b")
        for f in todo:
            w, rows, given, _e = made[f]
            open(f"{tmp}/b/{f}", "w").write("\n".join("\n".join(given.values()) if l == "#VARS" else l for _, l in rows) + "\n")
        r = subprocess.run([g, "--headless", "--path", tmp, "-s", "try.gd"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=100)
        parts = re.split(r"(?m)^@@ (\S+)\n?", r.stdout)[1:]; again = set()
        for f, said in zip(parts[::2], parts[1::2]):
            if f not in made: continue
            w, rows, given, _e = made[f]; made[f][3] = errs = re.findall(r"(?:Parse|Compile) Error: (.*?)\n\s+at: \S+ \([^)]*?:(\d+)\)", said, re.S); new = False
            for what, line in errs:
                m = re.search(r'Identifier "(\w+)" not declared|Could not find type "(\w+)"|Function "(\w+)\(\)" not found in base self|Could not find base class "(\w+)"|Identifier not found: (\w+)|function "(\w+)\(\)" not found in base self', what, re.I)
                if not m: continue
                v, t, fn = m[1] or m[5], m[2] or m[4], m[3] or m[6]; k = v or t or fn
                if k in given: continue
                if t or v and re.match(r"[A-Z][a-z]\w*$", v): given[k] = f"\nclass {k} extends Node2D:\n\tvar _nothing_ := 0\n" if (t or re.search(rf"\b{v}\.new\(", "\n".join(l for _, l in rows))) else f"\nvar {k}"
                elif fn: given[k] = f"\nfunc {fn}(_a = null, _b = null, _c = null, _d = null, _e = null, _f = null): return null\n"
                else: given[k] = f"\nvar {k}"
                new = True
            if new: again.add(f)
        todo = again
    for f, (w, rows, given, errs) in made.items():
        flat = []
        for n, l in rows: flat += [0] * ("\n".join(given.values()).count("\n") + 1) if l == "#VARS" else [n]
        for what, line in errs:
            loose = re.search(r'not present on the inferred type "(\w+)"', what)     # a Node or a Resource may be anything; a Tween may not
            if loose and (loose[1] in given or loose[1] in ("Variant", "Object", "Node", "Node2D", "Node3D", "Control", "CanvasItem", "Resource", "RefCounted", "CharacterBody2D", "CharacterBody3D", "RigidBody2D", "RigidBody3D", "Area2D", "Area3D", "CollisionObject2D", "CollisionObject3D", "PhysicsBody2D", "PhysicsBody3D", "Material", "InputEvent", "Shader", "MainLoop", "Script", "GDScript", "Texture2D", "Window", "Viewport", "Mesh", "Shape2D", "Shape3D", "MultiplayerPeer", "MultiplayerAPI", "AudioStreamPlayback", "AudioEffect")): continue
            if any(re.search(rf'"{k}(\.|")', what) for k in given if given[k].startswith("\nclass")): continue    # about a class of the game, of which only the name is known here
            if re.search(r"Cannot infer the type|Could not (load|resolve|preload)|has the same name|already declared|hides", what) and "Could not find" not in what: continue
            if re.search(r"typed as Variant|Cannot (assign|return|pass) a value of type|Invalid argument.*\bnull\b|should be .* but is (\"?)Node2D", what) and given: continue
            tell(w, flat[int(line) - 1] if 0 < int(line) <= len(flat) else 1, "GDScript: " + what.strip())
    seen["gdscript"] = f"{len(made)} blocks in Godot" + (f" ({skipped} with ... left out)" if skipped else ""); shutil.rmtree(tmp)


def shaders():
    g = os.environ.get("GODOT") or shutil.which("godot"); screen = shutil.which("xvfb-run"); mine = [b for b in of("glsl", "gdshader") if "shader_type" in b[2]]
    if not mine: return
    if not g or not screen: notes.append(f"NOT CHECKED: {len(mine)} Godot shaders need Godot and xvfb-run"); return
    tmp = tempfile.mkdtemp(prefix="shaders-"); os.mkdir(tmp + "/b"); open(tmp + "/project.godot", "w").write('config_version=5\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
    for i, (_, _, c) in enumerate(mine): open(f"{tmp}/b/{i:03d}.gdshader", "w").write(c)
    open(tmp + "/try.gd", "w").write('extends SceneTree\nfunc _init() -> void:\n\tfor f in DirAccess.get_files_at("res://b"):\n\t\tif f.ends_with(".gdshader"):\n\t\t\tprint("@@ ", f)\n\t\t\tvar s := Shader.new(); s.code = FileAccess.get_file_as_string("res://b/" + f); s.get_shader_uniform_list()\n\tprint("@@ end"); quit()\n')
    r = subprocess.run([screen, "-a", g, "--path", tmp, "--rendering-driver", "opengl3", "--audio-driver", "Dummy", "-s", "try.gd"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=100)
    parts = re.split(r"(?m)^@@ (\S+)\n?", r.stdout)[1:]
    for f, said in zip(parts[::2], parts[1::2]):
        for m in re.finditer(r"SHADER ERROR: (.*?)\n\s+at: [^\n]*?:(\d+)\)", said): tell(mine[int(f[:3])][1], int(m[2]), "Godot shader: " + m[1])
    seen["shader"] = f"{len(mine)} Godot shaders"; shutil.rmtree(tmp)


# ---- JavaScript with the libraries' own types --------------------------------------------------------------------------------------
def javascript():
    mine = of("js", "javascript", "mjs", "ts", "typescript", "jsx", "tsx"); libs = os.environ.get("JS_LIBS")
    if not mine: return
    if not libs or not os.path.isdir(os.path.join(libs, "node_modules", "typescript")): notes.append(f"NOT CHECKED: {len(mine)} JavaScript blocks (npm install {LIBS} in a folder of its own, JS_LIBS=that folder)"); return
    tmp = tempfile.mkdtemp(prefix="blocks-", dir=libs)
    for i, (l, w, c) in enumerate(mine):
        c = re.sub(r"(['\"])https?://[^'\"]*/(?:npm/)?(three|phaser|pixi\.js|tone|animejs|motion|zzfx|littlejsengine)(@[^/'\"]*)?[^'\"]*\1", r"'\2'", c)
        used = "" if re.search(r"import .*\bTHREE\b", c) else ("import * as THREE from 'three';" if "THREE." in c else "")
        used += "" if re.search(r"import .*\bPhaser\b", c) else ("import Phaser from 'phaser';" if "Phaser." in c else "")
        used += "" if re.search(r"import .*\bTone\b", c) else ("import * as Tone from 'tone';" if "Tone." in c else "")
        if re.search(r"(?m)^(async )?\w+\([^()]*\) \{", c) and not re.search(r"(?m)^(class|function|export|if|for|while|switch)\b.*\{", c):   # methods without their class
            up, down = re.split(r"(?m)^(?=(?:async )?\w+\([^()]*\) \{)", c, maxsplit=1)
            c = up + f"class Block extends {'Phaser.Scene' if 'Phaser' in used or 'phaser' in w else 'Object'} {{" + down + "}"
            if "phaser" in w and "phaser'" not in used: used += "import Phaser from 'phaser';"
        open(f"{tmp}/{i:03d}.{'tsx' if 'x' in l else 'ts' if l.startswith('t') else 'js'}", "w").write(used + "export {};" + c)
    json.dump({"compilerOptions": {"allowJs": True, "checkJs": True, "noEmit": True, "skipLibCheck": True, "strict": False, "noImplicitAny": False, "module": "esnext", "moduleResolution": "bundler", "target": "esnext", "lib": ["esnext", "dom", "dom.iterable"], "jsx": "react-jsx", "types": ["node"]}, "include": ["*"]}, open(tmp + "/tsconfig.json", "w"))
    r = subprocess.run(["node", os.path.join(libs, "node_modules/typescript/bin/tsc"), "-p", tmp, "--pretty", "false"], capture_output=True, text=True, timeout=170)
    # 2304 unknown name, 2307 the game's own file, 2451/2300 twice declared, 7xxx types: the game's business. What is left is the library's.
    for m in re.finditer(r"(?m)^(?:.*/)?(\d{3})\.\w+\((\d+),\d+\): error TS(\d+): (.*)", r.stdout):
        w, code, what = mine[int(m[1])][1], int(m[3]), m[4]
        if code in (2304, 2552, 2503, 2451, 2300, 2395, 2440, 2580, 2582, 2393, 2309, 1184, 18004, 2683, 2454, 2448, 2314, 2694) or code >= 7000 and code < 8000 or code == 2307 and re.search(r"'(\.|/|\w+\.)", what): continue
        if code == 2339 and re.search(r"type '(Window|Element|HTMLElement|EventTarget|Event|Object3D|\{|never|void|unknown|Window & )", what) and "--all" not in sys.argv: continue
        if code in (2532, 18048, 2367, 2528, 2739, 2810): continue        # may be undefined, compares, several files in one block, types wider than the truth
        if code == 2307 and not any(f"'{lib}" in what for lib in re.sub(r"@types/\S+", "", LIBS).split()): continue      # a library that is not in LIBS
        if code == 2339 and re.search(r"on type '(Block|GameObject|Body)'", what): continue     # the game's own fields; Phaser's callbacks give sprites
        if code == 2769 and "Callbacks.get" in mine[int(m[1])][2]: continue   # Colyseus: the state has no type in plain JavaScript; two_players.mjs runs these lines
        if code == 1108: continue                                  # return outside a function: the block is the inside of one
        tell(w, int(m[2]), f"JavaScript: {what[:260]} (TS{code})")
    seen["js"] = f"{len(mine)} JavaScript blocks with the libraries' types"; shutil.rmtree(tmp)


# ---- C#: Microsoft's compiler with Godot's library and Unity's -------------------------------------------------------------------------
PROJECT = '''<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><RollForward>Major</RollForward><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup>
<PackageReference Include="Microsoft.CodeAnalysis.CSharp" Version="4.11.0" /><PackageDownload Include="GodotSharp" Version="[4.8.0]" /><PackageDownload Include="GodotSharpEditor" Version="[4.8.0]" /><PackageDownload Include="UnityEngine.Modules" Version="[2021.3.33]" /><PackageDownload Include="Unity3D.SDK" Version="[2021.1.14.1]" /></ItemGroup></Project>'''
NEWER = re.compile(r"linearVelocity|linearDamping|angularDamping|Slide(Movement|Results)?'|'Slide|Awaitable|destroyCancellationToken|FindFirstObjectByType|FindAnyObjectByType|FindObjectsByType|BuildProfile|PhysicsMaterial'|GetSourceTextureWidthAndHeight")   # Unity 2022 and 6: newer than the library on NuGet
def csharp():
    mine = of("csharp", "cs")
    if not mine: return
    if not shutil.which("dotnet"): notes.append(f"NOT CHECKED: {len(mine)} C# blocks need dotnet 8 or newer"); return
    tmp = os.path.join(tempfile.gettempdir(), "csharp-blocks" + ("-planted" if "--planted" in sys.argv else "")); os.makedirs(tmp, exist_ok=True)     # kept: building it again takes seconds; the planted run may go on beside the other
    shutil.copy(os.path.join(root, "scripts", "csharp-blocks.cs"), tmp + "/Program.cs"); open(tmp + "/blocks.csproj", "w").write(PROJECT)
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_NOLOGO="1"); made = subprocess.run(["dotnet", "build", "-c", "Release", "-o", tmp + "/out"], cwd=tmp, env=env, capture_output=True, text=True, timeout=170)
    if made.returncode: notes.append(f"NOT CHECKED: {len(mine)} C# blocks, dotnet cannot build the checker: " + (re.findall(r"error .*", made.stdout) or [made.stdout[-200:]])[0][:200]); return
    def kind(w, c): return "godot" if "godot" in w or re.search(r"using Godot|GD\.Print", c) else "unity" if "unity" in w or re.search(r"UnityEngine|MonoBehaviour|Unity ", c) else "plain"
    json.dump([{"id": str(i), "guide": w.split("/")[-2 if w.count("/references/") == 0 else -3], "kind": kind(w, c), "code": c} for i, (_, w, c) in enumerate(mine)], open(tmp + "/blocks.json", "w"))
    r = subprocess.run(["dotnet", tmp + "/out/blocks.dll", tmp + "/blocks.json"], env=env, capture_output=True, text=True, timeout=170); newer = 0
    if r.returncode: notes.append(f"NOT CHECKED: C#: {r.stderr[:200]}"); return
    for line in r.stdout.split("\n"):
        if line.count("|") < 3: continue
        i, n, code, what = line.split("|", 3); w = mine[int(i)][1]
        # names nobody explains are the game's or of a package that is not here (Input System); pieces of a class or a method
        if code in ("CS0103", "CS0246", "CS0234", "CS8805", "CS8803", "CS0106", "CS0116", "CS0825", "CS1624", "CS4033", "CS0236", "CS0501", "CS0115", "CS0534", "CS0535", "CS0161", "CS0165", "CS0128", "CS0136", "CS0111", "CS0102", "CS8120") or "SignalName" in what: continue
        if NEWER.search(what): newer += 1; continue
        tell(w, int(n), f"C#: {what[:230]} ({code})")
    seen["csharp"] = f"{len(mine)} C# blocks with Microsoft's compiler" + (f" ({newer} names newer than Unity 2021 taken on trust)" if newer else "")


# ---- Lua: Roblox with the real Luau compiler and the list of all its classes, Love2D and Defold as Lua 5.1 ----------------------------------
READ_LUA = '''import fs from "node:fs"; import { createRequire } from "node:module"; const r = createRequire(process.argv[2] + "/x.js"), blocks = JSON.parse(fs.readFileSync(process.argv[3], "utf8")), parse = r("luaparse"); const { LuauState } = await import(r.resolve("luau-web"));
const state = await LuauState.createAsync({}); for (const [i, luau, code] of blocks) { try { if (luau) state.loadstring(code, "b", true); else parse.parse(code, { luaVersion: "LuaJIT" }); } catch (e) { console.log(i + "|" + String(e.message).split("\\n")[0]); } } process.exit(0);'''
def lua():
    mine = of("lua", "luau"); libs = os.environ.get("JS_LIBS")
    if not mine: return
    types = os.path.join(libs or "", "node_modules/@rbxts/types/include")
    if not os.path.isdir(types) or not os.path.isdir(os.path.join(libs, "node_modules/luau-web")): notes.append(f"NOT CHECKED: {len(mine)} Lua blocks (luau-web, luaparse and @rbxts/types in JS_LIBS)"); return
    roblox = lambda w: "roblox" in w
    tmp = tempfile.mkdtemp(prefix="lua-"); open(tmp + "/read.mjs", "w").write(READ_LUA); json.dump([[i, roblox(w), c] for i, (_, w, c) in enumerate(mine)], open(tmp + "/b.json", "w"))
    r = subprocess.run(["node", tmp + "/read.mjs", os.path.abspath(libs), tmp + "/b.json"], capture_output=True, text=True, timeout=100); shutil.rmtree(tmp)
    if r.returncode: notes.append("NOT CHECKED: Lua: " + r.stderr.strip()[-200:]); return
    for line in r.stdout.strip().split("\n"):
        if "|" in line: i, what = line.split("|", 1); n = re.search(r":(\d+):|\[(\d+):", what); tell(mine[int(i)][1], int(n[1] or n[2]) if n else 1, "Lua: " + what[:200])
    # every class with its members, and which of them Roblox has retired
    text = "".join(open(f"{types}/{f}").read() for f in ("generated/None.d.ts", "generated/PluginSecurity.d.ts", "roblox.d.ts")); own, base, old = {}, {}, {}
    for m in re.finditer(r"(?ms)^(?:declare )?interface (\w+)(?:<[^>{]*>)?(?: extends ([\w, <>\"]+))? \{\n(.*?)^\}", text):
        base.setdefault(m[1], set()).update(re.findall(r"\w+", m[2] or ""))
        for k in re.finditer(r"(?s)(/\*\*(?:(?!\*/).)*\*/)?\s*^ {4}(?:readonly )?(\w+)\??(?:<[^>\n]*>)?[(:]", m[3], re.M):
            own.setdefault(m[1], set()).add(k[2])
            if k[1] and "@deprecated" in k[1]: old.setdefault(m[1], {})[k[2]] = re.sub(r"\s+", " ", re.sub(r"[*/]", " ", k[1].split("@deprecated")[1]))[:120].strip()
            else: old.get(m[1], {}).pop(k[2], None)
    def line_of(c): out, todo = [], [c]; [out.append(x) or todo.extend(base.get(x, ())) for x in todo if x not in out]; return out
    services = own.get("Services", set()); makes = own.get("CreatableInstances", set()) | own.get("Instances", set()); enums = {}; at = None; everything = set().union(*own.values()); enum = open(types + "/generated/enums.d.ts").read()
    for m in re.finditer(r"(?m)^ {4}export namespace (\w+) \{|^ {8}export (?:interface|const|type) (\w+)", enum):
        if m[1]: at = enums.setdefault(m[1], set())
        elif at is not None: at.add(m[2])
    for _, w, c in (b for b in mine if roblox(b[1])):
        c = re.sub(r"--\[\[.*?\]\]", lambda m: "\n" * m[0].count("\n"), c, flags=re.S); known = {"workspace": "Workspace", "game": "DataModel"}
        for n, l in enumerate(c.split("\n"), 1):
            l = re.sub(r"--.*", "", l)
            for s in re.findall(r':GetService\(\s*"(\w+)"', l):
                if s not in services and s not in own: tell(w, n, f"Roblox has no service {s}")
            for s in re.findall(r'Instance\.new\(\s*"(\w+)"', l):
                if s not in makes: tell(w, n, f'Roblox: Instance.new("{s}") makes nothing')
            for e, i in re.findall(r"Enum\.(\w+)\.(\w+)", l):
                if e not in enums: tell(w, n, f"Roblox has no Enum.{e}")
                elif i not in enums[e] | {"Name", "Value"} and not i.startswith(("GetEnum", "From")): tell(w, n, f"Roblox: Enum.{e} has no {i}")
            for m in re.finditer(r'local (\w+)(?:\s*:\s*(\w+))?\s*=\s*(?:game:GetService\("(\w+)"\)|Instance\.new\("(\w+)")?', l): known[m[1]] = m[3] or m[4] or (m[2] if m[2] in own else None)
            for a, t in re.findall(r"\b(\w+)\s*:\s*(\w+)", l):
                if t in own and a not in known: known[a] = t
            for v, member in re.findall(r"(?<![\w.:\"'])(\w+)\s*[.:](\w+)", re.sub(r'"[^"]*"', '""', l)):
                k = known.get(v)
                if not k or member == "new": continue
                family = line_of(k); has = next((x for x in family if member in own.get(x, ())), None)
                if has is None and k not in ("Workspace", "DataModel", "ReplicatedStorage", "ServerStorage", "ServerScriptService", "Players", "Folder", "Model", "Instance", "Configuration", "ScreenGui", "Frame"): tell(w, n, f"Roblox: {k} has no {member}")
                elif has and member in old.get(has, {}): tell(w, n, f"Roblox: {has}.{member} is retired. {old[has][member]}")
    seen["lua"] = f"{len(mine)} Lua blocks, Roblox's against {len(own)} classes"


# ---- the rest: is it written right at all ------------------------------------------------------------------------------------------
def others():
    n = 0
    for l, w, c in blocks:
        try:
            if l in ("python", "py"): ast.parse(c)
            elif l == "json": json.loads(re.sub(r"(?m)^\s*//.*$|\s//[^\"\n]*$", "", c))
            elif l in ("bash", "sh"):
                r = subprocess.run(["bash", "-n"], input=re.sub(r"<([\w -]+)>", r"\1", c), capture_output=True, text=True)
                if r.returncode: raise SyntaxError(r.stderr.strip().split("\n")[0])
            elif l == "go" and shutil.which("gofmt"):
                tries = [c, "package p\n" + c, "package p\nfunc _() {\n" + c + "\n}"]; r = [subprocess.run(["gofmt", "-e"], input=t, capture_output=True, text=True) for t in tries]
                if all(x.returncode for x in r): raise SyntaxError("; ".join(x.stderr.split("\n")[0] for x in r[1:]))
            elif l == "rust" and shutil.which("rustfmt"):
                r = [subprocess.run(["rustfmt", "--edition", "2024", "--emit", "stdout"], input=t, capture_output=True, text=True) for t in (c, "fn f() {\n" + c + "\n}", "type T = " + re.sub(r"//.*", "", c).strip() + ";\n")]
                if all(x.returncode for x in r): raise SyntaxError(r[0].stderr.split("\n")[0])
            else: continue
            n += 1
        except (SyntaxError, ValueError) as e: tell(w, getattr(e, "lineno", None) or 1, f"{l}: {e}")
    if n: seen["rest"] = f"{n} blocks of Python, shell, JSON, Go and Rust by their own parsers"
with ThreadPoolExecutor(4) as pool:
    for job in [pool.submit(f) for f in (godot, shaders, javascript, csharp, lua, others)]: job.result()
if "--planted" in sys.argv:
    wrong = [f"not found: {l}, {word}" for i, (l, w, _, _, word) in enumerate(PLANTED) if not any(f"/{w}{i}bad/" in f and word in f for f in faults)] + [f"FALSE ALARM: {f}" for f in faults if re.search(r"\d+good/", f)]
    print("\n".join(wrong + notes)); print("FAIL" if wrong else f"PASS: {len(PLANTED)} planted faults are found, their sound twins left alone" + (f"; {len(notes)} kinds not checked here" if notes else "")); sys.exit(1 if wrong else 0)
print("\n".join(sorted(set(faults)))); print("\n".join(notes))
print(f"{'FAIL: ' + str(len(set(faults))) + ' faults in' if faults else 'PASS:'} {'; '.join(seen.values())}")
sys.exit(1 if faults else 0)
