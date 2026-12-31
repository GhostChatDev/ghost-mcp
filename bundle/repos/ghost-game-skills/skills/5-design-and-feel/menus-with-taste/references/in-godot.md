# The same menu in Godot

How the steps of `SKILL.md` are said in Godot 4.8. Anchors, containers and themes in detail: `godot-ui-control`. Keeping a HUD off the phone's cut-outs: `game-ui-ux`.

![The same task in Godot, title screen on phone and PC and HUD: above without the skill, below with it](godot-example.png)

## Set up once

1. **Stretch:** `window/stretch/mode="canvas_items"`, `aspect="expand"`. Choose the base size of the screen you play on most; for a game on lying phones 844 x 390 makes one unit one point.
2. **Letters:** `node scripts/get_font.mjs GAME/fonts "Federo"` (Godot reads `.woff2` as it is). One `Theme` with the quiet face as `default_font`; the face with character
   as a type variation `Title`, set by `theme_type_variation`, not by an override on every label.
3. **The THING as a `StyleBox`:** a board, a tag, a plate is a `StyleBoxTexture` from your own picture (nine patches, so corners stay whole) or, for plain shapes, `StyleBoxFlat`
   with a thick lower border and no blur. Give the Theme all five: `normal`, `hover`, `pressed` (lower border gone, content 2 units down), `disabled`, `focus`.
   `focus` is drawn over the others: an outline or a mark, never `StyleBoxEmpty` unless something else shows the choice.
4. **The scene behind** is the game's own scene in a `SubViewport` or below the `CanvasLayer`, with `process_mode` as you need it. Everything drawn only for looks gets
   `mouse_filter = MOUSE_FILTER_IGNORE`, else it swallows presses.

## Two compositions, not one stretched

With one base size a menu made for a lying phone shrinks to less than half on an upright one. Turn the base size with the phone:

```gdscript
func _ready() -> void:
    get_window().size_changed.connect(_arrange)
    _arrange()

func _arrange() -> void:
    var w := get_window()
    var upright := w.size.y > w.size.x
    w.content_scale_size = Vector2i(390, 844) if upright else Vector2i(844, 390)
    var s := get_viewport_rect().size
    $Name.position = Vector2(24, 48) if upright else Vector2(s.x * 0.06, s.y * 0.12)
    $Rows.position = Vector2(24, s.y - $Rows.size.y - 32) if upright else Vector2(s.x * 0.06, s.y * 0.45)
    $Scene.position = Vector2(s.x * 0.5, s.y * 0.42) if upright else Vector2(s.x * 0.72, s.y * 0.55)
```

## Motion

`scripts/menu_motion.gd` holds the table for lists: copy it into the game.

```gdscript
const Motion := preload("res://ui/menu_motion.gd")
add_child(Motion.over($Rows, $Lamp))       # the lamp slides to the chosen row in 80 ms; a press answers at once
Motion.calm = settings.less_motion         # nothing moves
```

It chooses the first row when the screen opens and the last used one when it comes back, so a gamepad can always start. It needs Godot 4.7 or newer (`offset_transform_scale`:
`scale` would be undone by the container). A panel opens from 0.95 with a fade in 200 ms, `TRANS_QUINT`, `EASE_OUT`. In a stopped game give the menu
`process_mode = PROCESS_MODE_ALWAYS`, tweens follow it.

## HUD parts that are things

- A value that fills a thing (oil in a lamp): `TextureProgressBar` with your own under and progress pictures, bottom to top. The number stands beside it, not inside.
- Seats, hearts, keys: one small control that draws all of them in `_draw()` and calls `queue_redraw()` when the count changes.
- Letters over the moving game: `outline_size` 6 to 8 in the scene's darkest colour.
- Show and hide with `modulate.a` in a tween; set the text first, the motion after.

## Look at it

```bash
xvfb-run -a -s "-screen 0 2000x2000x24" godot --path GAME -s /full/path/scripts/look_at_menu.gd --rendering-driver opengl3 --audio-driver Dummy \
  -- res://ui/title.tscn /full/path/OUT
```

With a real screen leave `xvfb-run -a -s "..."` out. `press=Settings` presses something first, `hud` is for screens where nothing has to be chosen, `sizes=844x390` for one size.
It opens the scene by itself with the project's autoloads. A scene that needs a running game gets a small test scene that sets it up.

It measures what the web script measures, and four things only an engine has: does a gamepad reach every button, does something invisible lie on top of one, does it still
wear Godot's grey look or letters, is something chosen when the screen opens. Contrast comes from two pictures, with and without the letters, so pictures, shaders and
outlines behind them count. A scene whose words and buttons are all drawn by hand cannot be
measured, and it says so. Not measured either: menus in other windows (`PopupMenu`, `Window`), 3D menus.

Tried: Godot 4.8 built from its source, on Linux with a drawn screen (xvfb): twelve planted faults were found, two of our own games opened. The lower menu in the picture was built by an AI that had the
rules but could not run this script; the script then found rows of 28 points on a sideways phone that it had missed. Not tried: Windows, Mac, Godot before 4.8, a real gamepad.
