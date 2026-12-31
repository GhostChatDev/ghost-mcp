---
name: threejs-film-scene
description: "Builds a small 3D scene for a web page, an intro or a video: a thing on a table, good light, a slow camera. Use when someone wants something in 3D in the browser, a product that turns, a 3D title or background, a scene that can be filmed as MP4, or says that their 3D looks flat, dark, slow, blank or like plastic. Uses the free library three.js, with a tested example to copy."
license: MIT
---
# 3D scenes with three.js

You end with one page that shows a small 3D scene on phones and computers, or a video filmed from it picture by picture.
A short film with several shots is planned with `scene-director` first; this skill is the engine under it. Games belong to the repository `ghost-game-skills`.

## Do it

1. **Say the scene in one sentence with one hero.** "Three glazed bowls drop into each other on a table by a window." One thing, one light, one move of the camera. Say honestly what it will be: clean simple shapes, not a film studio.
2. **Start from the example.** Copy `scripts/bowls.js` and `scripts/bowls.html` into an empty folder:

```
npm install three@0.188.0 esbuild
npx esbuild bowls.js --bundle --minify --outfile=bowls.bundle.js     # then open bowls.html
```
   Fix the exact version: this library changes names between versions. Extra parts come from `three/addons/...` of the same version, never from another place.
3. **Light before detail.** It makes nine tenths of the look:

| Part | Start with | Why |
|---|---|---|
| Light from everywhere | `RoomEnvironment` at 0.35 | shiny things need something to mirror, else they look like plastic |
| One sun | `DirectionalLight`, strength 3, from the side at 35 to 45 degrees, warm | the shape is read from its shadow side |
| Shadow | `PCFShadowMap`, map 2048, `radius` 5, `normalBias` 0.03, shadow camera only as big as the scene | sharp near, no stripes |
| Colours on screen | `ACESFilmicToneMapping` | bright spots stay soft |
| Air | fog in the colour of the background | the table's edge melts away |

4. **Shapes for people who can't model.** A line turned round (`LatheGeometry`): bowls, bottles, lamps, chess pieces. A drawing with thickness (`ExtrudeGeometry`): logos, letters, biscuits. `RoundedBoxGeometry` from the addons: boxes, books, phones. Real edges are never sharp: round them by 1 to 3 percent of the size. A ready model comes as `.glb` with `GLTFLoader`; look at its licence and size (under 5 MB for a page).
5. **Surface**: `roughness` 0.9 paper and clay, 0.6 wood, 0.4 glaze, 0.2 polished; `metalness` is 0 or 1, never between. Glaze and lacquer: `clearcoat` 0.6. Colours 10 percent less strong than you think.
6. **Camera**: narrow lens for things, 25 to 35 degrees; 48 for upright phones, or the sides are cut. It moves once, slowly, 3 to 6 seconds, eases in and out, and rests for the last second. The hero fills half of the height.
7. **Motion from the time alone.** `seek(t)` works out everything from `t`, with no chance and no "a little more than before". Then a slow phone shows the same film, and it can be filmed. Falling speeds up, then it rocks and lies still: numbers in `motion-basics`.
8. **Film it** with the tool of `titles-and-text-motion` (the example has the `window.film` it asks for):
   `node film.mjs film bowls.html bowls.mp4 --size 1920x1080`, first `sheet bowls.html look.png`.
9. **Make it kind to every machine.**
   - Pixel ratio at most 2, one light with shadow, no more than 100 to 200 draw calls (`renderer.info.render.calls`). Many equal things are one `InstancedMesh`.
   - No WebGL: show a picture and one sentence, never an empty page. The example does it.
   - Less motion asked for: show the finished picture at once. A scene that has ended stops its loop, a hidden tab pauses it.
   - A canvas says nothing to a blind person: `role="img"` and one sentence in `aria-label`. Words and buttons stand in HTML over it.
   - Leaving the page inside an app: `dispose()` geometries, materials, textures and the renderer, or a phone runs out of memory.

### Words to copy for whoever builds it

`A 3D scene for the top of my page: a brass bell hangs in front of a dark green wall. Once, it swings by itself and comes to rest. One warm light from the upper left, its shadow on the wall swings along. The camera does not move. 5 seconds, then still. On upright phones the bell stays whole. For people who asked for less motion: the bell hangs still. No 3D on this machine: a picture of it.`

No tools? Then give the person this text, filled in for their thing, and the table of step 3.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| Looks like grey plastic | no surroundings to mirror, all surfaces alike | `RoomEnvironment`, different `roughness` for each material |
| Flat like a sticker | light from the front | one sun from the side, less light from everywhere |
| Things float | no shadow where they touch the ground | `castShadow` and `receiveShadow`, shadow camera small |
| Stripes on round things | shadow falls on itself | `normalBias` 0.02 to 0.05 |
| Black page | an error, or the camera stands inside something | open the console; camera back, `lookAt` the hero |
| Squeezed after turning the phone | the camera kept the old shape | on `resize`: new size, `aspect`, `updateProjectionMatrix()` |
| Warnings about Clock or soft shadows | old examples | `THREE.Timer` for `Clock`, `PCFShadowMap` for `PCFSoftShadowMap` |
| Phone gets hot | a loop that never ends | stop it when nothing moves |

## Look

Make the sheet of 16 pictures, once wide and once 1080x1920. Look for: the hero known by its dark outline alone, a light side and a shadow side, contact with the ground, nothing cut off when upright, stillness at the end. Then watch it once on a real older phone.
Score: light and shadow 3, hero clear 2, motion with weight 2, runs and has a way out without 3D 2, idea 1. A 10: someone asks where the photo was taken. Mend the lowest first, one change, new sheet.

## Works well with

`scene-director`, `shot-timeline`, `look-inspector`, `render-producer` (films with several shots), `motion-basics`, `titles-and-text-motion` (letters and filming), `product-photos` (light and place), `frontend-design`, `sound-effects-and-mix`.

Always: models, textures and logos only with the right to use them; no more than 3 flashes in one second; nothing sexual; say that a product picture is drawn if it could pass for a photo of the real thing. three.js has the MIT licence: keep its notice with the bundle.

Tried here in December 2026: three 0.188.0, esbuild, Chromium without a graphics card: the example, wide and upright, filmed as sheets, no warning from the library.
Not tried: a real phone, Safari, Firefox, loading a `.glb`, instancing.
