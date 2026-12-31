# Places and light

Learned from a finished painted game, made for a view of 1920 x 1080 with a hero 240 px tall (1 H, H = the hero's body height). Give sizes as shares of H
or of the view height; the weak point of the original was fixed pixel positions. The example here is 960 x 540, H 108.

## 1. Words and text
A land is one text file, one `word: value` per line, `#` starts a remark: name, seed, hour (0 to 24 or a word such as
dawn or dusk), light (left or right), sun (0 to 1), sky (cloud words), evening sky, wind 0 to 1, weather (one word),
veil 0 to 3, ground materials, colours for earth, stone, grass, flowers, water, then `layer name: key=value` lines far
to near and `thing id: kind= high= wide= ...`. A room is a second short file: width, start, hour, weather, `ground: x
height, x height`, `ledge: from height to`, `water:`, `thing: id x back|front`, lamp, shade, dark. Heights count up from
a base line. Each part gets a seed from land seed plus part name, so repainting one leaves the others. A wrong word gets a
warning with a suggestion and the usual value. Rooms were 15 to 32 H wide.
Weak: nothing here is proven about how large this format can grow. The example keeps its room as data in `room_scene.gd`.

## 2. Layers
Far strips 2048 px wide that tile; water is not painted, the game mirrors it. Haze is not painted in.

| Layer | depth | foot y | haze | scale |
|---|---|---|---|---|
| hills | .10 | 664 | .46 | .86 |
| far shore | .28 | 668 | .24 | 1 |
| fields | .36 | 1095 | .16 | 1 |
| isles | .40 | 800 | .15 | 1 |
| woods | .45 | 850 | .12 | 1.15 |
| reeds | .62 | 960 | .07 | 1 |
| roofs | .66 | 900 | .07 | 1 |
| grove | .78 | 912 | .05 | 1 |
| near | 1.32 | 1130 | 0 | 1 |

Sky depth .03, drifting 3 px/s. A layer reads its picture at x = camera.x x depth + along x max(depth, .17).
Draw order: sky, far layers, water, near layers, sun beams, veil, smoke, far props, props, glows, back grass, ground,
contact shadows, people, front grass, pool, front props, near layer, air.
Near layer: colour x0.62, sunk fully within 0.20 of the view width from the middle, up again beyond 0.33, so it never
covers the fight. Far pictures may be stored at half to seven eighths size.
Hills: one bare ridge mixed 42 % to pale blue-grey, then three ranges with tree clumps, crests at .60, .74, .87 of the
strip height, each paler the farther.
Weak: saved pictures showed hard straight seams in the far water and trees, and a pale busy backdrop. Mend: build strips
from whole waves across the width, and look at the seam column enlarged. Keep the far value calm behind fighters.

## 3. Colour and light apart, lit by the hour
Paint each thing in grey-day colours plus l (0 shade, 1 sun), light from direction (-0.62, -0.66) (the example brush uses
(-0.68, -0.73)), mirrored for a light from the right.
`key = key colour x power`, `shade = shade colour x power`,
`c = mix(paint x shade, paint x key, smoothstep(.12, .88, l)) + key x .16 x smoothstep(.80, 1, l) x paint`, then haze.
Blend rows: colours in OKLab, numbers straight, moon rounded to 0 or 1, night wraps into morning.
Lamps (8 nearest): near = 1 - min(1, d^2 / reach^2); add paint x (1.0, .69, .43) x power x near^2 x (.30 + .62 l);
result = sum / (1 + .62 x biggest channel), so many lamps never turn white. Lamp strength = the larger of the hour's lamp
value and .62 x how closed the sky is.

| hour | sky | middle | low | glow | key x power | shade x power | haze | cloud | cloud shade | rim | people | people shade | sun h | stars | lamps | moon |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 2b113b | 3f2455 | 586298 | 96d7c5 | 82ccd0 .78 | 53367a .80 | 554e7f | a99ac1 | 422857 | 9ee9e1 | c3e1de | 8e77b0 | .9 | 1 | 1 | 1 |
| 4.6 | 471538 | 733b6a | cf7d84 | fba686 | c7a9cb .70 | 5c4688 .84 | 9c708f | c586a1 | 50325b | e9c5d8 | ccb5cd | 8471b1 | .25 | .55 | 1 | 1 |
| 6.6 | 57aab3 | 96d6c1 | fed1aa | f2f1c4 | ffd5b2 1.16 | 979ac9 .94 | c2ded2 | fee7e3 | a99cc5 | f3efb9 | ffe8d9 | a493cc | .24 | 0 | .25 | 0 |
| 10 | 5361bc | 6ca9d0 | bff1e7 | edfce6 | eff4db 1.20 | 9d8fc5 .94 | b0d1d4 | e1fcf7 | a5a6d7 | eff8dc | f2f8e5 | 9d8ec3 | .8 | 0 | 0 | 0 |
| 15 | 058eaf | 5fc4c5 | eeecb9 | f3f1bd | f4e8af 1.20 | 8294ca .94 | afd8d3 | f9eee0 | 97a1bf | fee6c8 | f7e7cd | 938ebf | .7 | 0 | 0 | 0 |
| 18.6 | 007283 | d98f6e | fea56d | ffdd9f | fdbb80 1.24 | 8f75b3 .94 | d2a790 | fbb397 | 995f7d | fed1aa | fed4b6 | 9977aa | .16 | 0 | .35 | 0 |
| 20 | 401d44 | 7a466d | e16949 | fea167 | e47073 .98 | 5d4687 .86 | 7e617c | d07e76 | 4d2e5b | f8a78a | eeb2ae | 8463a1 | .02 | .25 | .9 | 0 |
| 21.6 | 02212a | 003d47 | 367272 | 94c4ae | 85bfcb .72 | 263b73 .80 | 27545e | 6f9ba1 | 003041 | 80e1e2 | c9e9e4 | 6072a2 | .45 | .9 | 1 | 1 |

Weak: the table was judged by eye on one set of pictures. Your paint may need other key powers; measure (part 7).

## 4. Brush and line
Brush pass: draw at twice the size and shrink; repaint with bristle strokes from large to small radius on a jittered grid,
colour taken from a blurred copy, and after the first size only where the result still differs by more than about .022, so
flat areas stay calm. Strokes follow edges (jitter .16 rad), strength .86. Radii in px: sky 28,15,8,5,3; hills 10,6,3;
woods 8,5,3; general 9,5,3; tufts 5,3,2.
Line: black (.045, .045, .070) at .94 round every outline after closing small gaps, inner lines on strong edges (drop
pieces under 46 px) at .78 width and opacity; then white (.975, .99, .955) at .86 just inside on the lit side, broken by
noise. Widths black/white in px at 1080 (opacity): things 4.2/2.5 (1); ground 4.2/2.4; hanging 2.6/1.7; roofs 2.2/1.5
(.55); grove 1.7/1.2 (.45); isles 1.5/1.1 (.40); woods 1.8/1.3 (.35); figures about 2. None on sky, hills, far shore,
near foreground, grass. Never line a picture twice (keep a checksum).
Weak: houses behind a fight with the same strong line and warm colour as the fighters swallowed the hero. Mend: behind the
play use .55 opacity or less, less saturation, more veil.
Not in the example: the bristle pass (it uses noise grain only) and inner lines.

## 5. Sky
Three grey bands (cloud light, cover, brush tone), 2048 x 640, tiling. Cloud words: towers, heaps, bars, veil, bank,
cover, feathers, sheep, anvil, waves, rags. t = y + (tone - .5) x .16; sky to middle (smoothstep .10 to .72) to low
(.55 to 1.0). Sun glow, screen blend: .80 exp(-d^2/.010) + .42 exp(-d^2/.176) + .16 exp(-d^2/.81), capped .88, d = distance
from sun over sky height with y x1.25, x.55 by moon. Stars: 26 px cells, 20 % filled, radius .7 to 1.9, upper sky only.
Cloud colour from shade to lit (smoothstep .14 to .48 and .42 to .80), pulled to "low" near the horizon, then lifted so
it is at least .07 brighter than the sky behind: else thin parts become dark lines hanging in the air.
Disc radius sun 36, moon 44. y = 720 - 590 x sin(pi x share of day or night)^p, p 1.2 sun, 1.0 moon; they swap below 720.
Evening clouds: turn = max(smoothstep(15.4, 18.2, h), 1 - smoothstep(6.4, 9.2, h)); old melt over 0 to .62, new grow
over .38 to 1.
Weak: one saved room showed two moon discs (cause not traced). Mend: exactly one object owns the disc.

## 6. Air and weather
distant = 1 - depth. Mix .42 x distant toward grey; .34 x distant x (.75 + .35 smoothstep(.3, 1, v)) toward haze x .8 x
(.93, 1.0, 1.10); then toward haze by haze + .7 haze x smoothstep(.45, 1, v).

| Word | haze | sky closed | wind | falls | light pulled to |
|---|---|---|---|---|---|
| fog | .42 | .35 | | | |
| storm | .20 | 1 | +.45 | rain | 6ea1ae |
| rain | .16 | .85 | +.1 | rain | 6ea1ae |
| snow | (set here .10) | (set here .6) | | snow | d7d3f0 |

haze, pollen, leaves, fireflies have starting values set for this skill in `rules.gd`; so has the strength of the pull.
One gust for everything: (sin(.0021x - 1.3t) + .6 sin(.0047x - 2.1t + 1.7) + .35 sin(.0113x - 3.4t + .6)) x .52.
Sway px = sway x wind x height^1.5 x (30 (.35 + gust) + 5 sin). Sway: reeds 1.0, near .8, grove .14, woods .12, far .10.
420 particles placed in the vertex shader; rain at two depths (62 % fine 1.5 x 30 px, rest 2.9 x 66). Snow lies over 45 s,
wet and dry over 8 s. Calm setting: wind x0.3, time x0.6.
Weak: the example only draws falling things and haze; it has no lying snow or wet ground.

## 7. Separate the figure
Veil: full screen haze between layers and props. Day: alpha rises from y 300 to 760 (of 1080). Night: a band on the floor,
up = floor - y + 26 sin(.004x) + 14 sin(.011x + 2), (1 - smoothstep(170, 380, up)) x mix(.72, 1, smoothstep(-20, 70, up)).
Alpha = lerp(.24 (+ up to .19 at dusk), .47 dark or .60 moonlit, night) x veil + .5 weather haze, capped .8. Veil 1 usual,
1.2 to 2.2 used. Colour: haze darkened .54 at night; moonlit: .95 toward glow, so figures are dark with a silver rim.
Night props: x (1 - .32 on their unlit side); behind the play also x (.62, .74, .83). Front props over a person fade to
.35 (out .15 s, back .30 s).
The check: screenshot with and without each figure; score = max(|figure mean - ring mean|, .8 x mean change along the
rim); under .085 lost, under .13 faint; with front things hidden too, at least 70 % of the figure must stay visible.
Mended here: the original check needed a person to start it; here it is part of one command over every hour, with a
control that must fail. Still weak: the rim part alone can pass a figure whose body matches its background, so read
"body alone"; the 70 % rule is not in the example.

## 8. Light on the figure
Every 4th physics step ask the place for key, rim, direction, shade at .6 of the figure's height. Direction from the sun
side and above (.8 side, -0.5). Shade 55 % toward shade tinted by the ground's hue. Night: key 80 % toward the moon
colour at equal brightness; dusk or moonlit mist darkens key x.76 to x.80. Lamp: nearness = (1 - d/reach) x min(power, 1);
key toward (1, .74, .50) by .66 nearness, rim toward (1, .73, .47). With P = figure pixels per H: rim width .0125 P
(1.6 to 9 px) strength .6; black line = clamp(1.90/P, .0060, .0130) H x 1.12; white line 2.3 px at .90, 85 % weaker on a
small face; warm edge .32. Moonlit: key x1.24, rim x1.25; figures under .54 H tall: key x1.3, rim toward (1.25, 1.22, 1.10).

## 9. Ground that answers
8 tuft pictures 150 x 150, two rows (behind, and in front at x.86, sparser). thick = .5 + .5 sin(.0061x + 1) sin(.0147x +
2.2), plant with chance .55 + .45 thick (front .35 +), size .7 to 1.25 (front .55 to .95) x (.55 + .65 thick), 16 to 46 px
apart (front x1.7). Lean = wind (.10 + .30 gust + .05 sin) x (1 - |push|) + .95 push. A walker pushes within half width x
.8 + 22 px, weighted 1 - d^2. Each step speed = (speed - .10 push) x .86; push += speed. A blow cuts to height 0, regrows
.0009 a step. Contact shadows: half width x1.75 by 25 px at .62 and x.92 by 11 px at .80, shifted from the light, cut at
the floor edge, fading (1 - height/420)^1.5, colour shade x ground x .2. Birds leave at 330 px from someone moving, 90 px
from someone still.

## 10. Water
Far: the screen mirrored about the water line, bent by two scrolling reads of the sky tone, wave .35 + down/170, mixed .80
far and .62 near with a deep colour (between sky and shade, darkened 35 %). Sun path broken and wider downward. Pool in
play: wavy top (2.5 and 1.8 px), bright lip .42 exp(-down/3), rings squashed 3.2 x, radius 12 + 150 age, at most 12, about
1 s. Figure reflections: height x.55, tint (.66, .72, .97), alpha .62 to .12 over 420 px, 6 nearest foes. Keep a cheap
flat-colour version. See `godot-2d-light-and-mood` for the low-quality form.

## 11. A night look for one room
One data row: moon, dark, water area, fireflies, far window. Overlay above people: a = dark x (1 - min(lit, 1)),
colour (.024, .018, .058) x a + glow; lit = sum of f x strength, f = max(0, 1 - d^2)^2, d.y x1.25; glow = .24 sum(colour x f
x strength) / (1 + 2 max(biggest - .30, 0)). At most 16 lights: a companion's lamp (about 2 H, .62), glowing foes, heroes,
blows. Flash 9 steps, reach 220 px (heavy 300), merge same colour within 150 px, at most 4. Shadows lean clamp(dx/210,
+-1.5), alpha .46. dark .10 to .15 walking, .30 to .86 in a boss fight. Two mist banks at parallax .30 and .62 drifting
opposite ways.
Weak: these numbers lived in game scripts, not the shared kit, and a low quality setting lost the darkening. Mend: keep the
look as one data row read by one module. The example has no overlay: its night is the table, the veil and a lamp.

## 12. Beams and glows
One added full-screen sheet centred 160 px above the sun: a = atan(dx, dy), ray = .5 + .5 sin(23a + .9 sin(9a + .05t) +
.06t) x sin(41a - .045t + 1.3), smoothstep(.42, .95), only below the sun. Strength (1 - closed) x lerp(.30 clamp(1.05 -
sun height, .12, 1), .10, moon). Under a forest roof rays .44 broad + .34 broad x thin, keyed to camera.x x .05. Lamps
flicker 7 %; going out: flare 7 steps, sink 22, smoke 40; on 34; one after another. Optional post: bright from .58, three
blur passes, saturation +20 %, vignette .30, switchable off. Not in the example.

## 13. Room layout
Start at x 260; vary ground gently; change material by section; keep each fight stretch flat with nothing tall in front.
Jump 1.55 H, hole at most 2.6 H, gap under 40 px of 240 H is a crack, wall at most 1.55 H, ledge searched 300 px to
each side, floating = more than 26 px off the ground, twin wide props 1300 px apart, lamps at most 520 px up, the low end of
a thing to strike at most 200 px up. Floor near .78 of the view height.
Mended here: a hole must also fit 85 % of run speed x air time (2.6 H alone can be too far for a slow hero), and the
wall limit is 97 % of the jump so it is not pixel perfect. Weak: a dark empty quarter under the floor.
The check is about boxes, not a played jump: play it too.

## 14. Title, menus, talk
The title is a live room at evening, the hero doing one small thing in a loop (sit 260 steps, rise 34, stroll, play with
his tool, turn 24), a still camera, the logo top right with a soft dark halo, a "press" line pulsing. Menus are warm paper
slips. One colour marks the chosen item and nothing else. Panel bae5e1, card a8dedd, edge 437d94, button d4f4ed, pressed
e3f7e8, ink 112c3e, soft 435b6a, accent c52c5c, chosen fd3c6c, radius 4, margin 30. Text 3.45 % of picture height (at
least 14.5 points, at most 6.2 %), touch buttons at least 36 points, button height 2.3 text sizes, portrait 6.4. Logo width
min(.50 view width, .90 view height), fades in over 40 steps. Not in the example.

## 3D (Godot 3D)
Not proven in a finished game. Proven here only that the example renders and measures in the Compatibility renderer.
- Sun: `DirectionalLight3D`, colour key, energy key power x (1 - .5 closed), elevation -(10 + 55 x sun height) degrees,
  turned about -38 so shade stays on one side.
- Ambient: colour source, shade, energy shade power x .75. Sky: `ProceduralSkyMaterial` from sky, low, haze.
- Fog: depth mode, colour haze darkened .45 at night, begins behind the fight (8 H, nearer in bad weather). Exponential
  fog at these strengths washed the figure out.
- Far layers: plain shapes or cards, fog makes the distance. Lamp: `OmniLight3D` (1.0, .69, .43), energy 2.2 x lamps.
- Figure: toon diffuse, no specular, rim on, a second pass hull (front faces culled, grown .014 H, near black), a little
  emission from the rim colour at night so it carries its own light.
- Not done: screen-space outline for thin parts, the veil (try a fog volume or a transparent quad behind the fighters),
  water, particles for weather.
