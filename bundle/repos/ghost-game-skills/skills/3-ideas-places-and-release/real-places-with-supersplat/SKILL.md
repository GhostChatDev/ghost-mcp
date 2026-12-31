---
name: real-places-with-supersplat
description: "Turns a filmed real place into a 3D scan for your game: backgrounds, cut scenes, menus, first person walks and trailers. Use when someone says SuperSplat, Gaussian splat, 3DGS, 3D scan, scan my street or my room, photo-real background, .ply, .sog or .spz file, camera flight through a real place, or asks how a scan gets into Godot. Covers cropping, cleaning, smaller files, phones and the right to film."
---

# Real places with SuperSplat

A Gaussian splat is a cloud of soft, coloured spots that together look like a real place from (nearly) every side.
At the end you have a clean, cropped scan, small files, and the thing your game really uses: layered backgrounds, a video, a sheet with real sizes, a web page to walk in, or a mesh to stand on.

![Above: the scan with its mess, and cropped. Then the near, middle and far layer, and a calm base to paint over](example.png)

## Which use, and what it needs

| You want | Take from the scan | Works in plain Godot? |
|---|---|---|
| A background for a 2D game | near, middle and far as PNGs, painted over | yes |
| Believable sizes and light for your own models | sheet with metre lines, a 1.7 m person, main colours | yes, it is a picture |
| Cut scene, menu, trailer shot | a camera path, saved as video or pictures | yes, as a video or a picture series |
| A walk in first person | the splats themselves in a web page; in Godot a mesh made from them | web page yes, splats in Godot only with an add-on |
| Something to stand on or bump into | the collision mesh (.glb), never shown | yes |

**Godot 4.7 has no splats of its own.** Add-ons exist (one is GDGS, by ReconWorldLab, for .ply, .compressed.ply, .splat and .sog); what we found about it on phones contradicts itself, so try it on the real phone before you plan with it. The honest way round: pictures, video, or a mesh. A scan as a mesh looks rough near by; use it for far things and for collisions, and build the near things by hand after the scan's sizes.

## Do it

1. **Ask first.** Private house, garden, shop, museum, a school: written yes from whoever may give it. No faces, number plates, screens, letters, art on walls, brand signs: film when it is empty, or cut them out in step 4. Laws differ by country for buildings and artworks; ask before you sell. Keep who, where, when and the yes in `CREDITS.md`.
2. **Film.** A dull day or steady light, 1 to 3 minutes, 60 frames a second, focus and brightness locked. Walk three slow rounds: knee, chest and above the head. Each spot must be seen from many places, so walk sideways; never stand and turn. Leave out mirrors, glass, water, waving trees: they turn to fog.
3. **Train it** with a tool of the person's choice (a phone app that scans, a desktop program such as Postshot or Brush, or an open library). Compare price, whether the film is sent to a server, and whether the licence allows a sold game: the first research code does not. Ask before anything is uploaded. Save as `.ply`.
4. **Clean it in SuperSplat** (free, MIT, in the browser at `https://superspl.at/editor`, nothing to install). Turn it until the floor is flat, scale it until a door is about 2 m high (measure tool), put the floor at height 0. Box or sphere selection round what you keep, `Select > Invert`, `Select > Delete Selection`. In the data panel pick `opacity`, take the lowest few percent, delete the haze. `File > Export`. `Publish` puts the place on the internet: only after a clear yes.
5. **Or clean it with one command.** `splat-transform` (MIT, Node 22 or newer; ask, then `npm install -g @playcanvas/splat-transform@3.13.1`):
   ```
   python3 scripts/splat_place.py facts scan.ply
   python3 scripts/splat_place.py clean scan.ply out --box -5.5,-0.15,-3,5.5,3.5,3
   ```
   `facts` says where 98 of 100 splats lie: a good first box. `clean` makes `.ply`, `.compressed.ply`, `.sog` and `place.html`, a page with a viewer that needs no server. Without `splat-transform` it still crops and cleans, and writes `place.ply` only: enough for steps 6 and 7.
6. **A 2D background:** `python3 scripts/splat_place.py layers out/place.ply bg --eye 0,1.4,6.3 --to 0,1.3,0 --cuts 4.9,7 --fov 32`. Eye at the height of your game's camera, `--fov` 25 to 35 so that lines stay calm. `--cuts` are metres from the eye where near ends and far begins; put them in empty space. In Godot each PNG becomes one `Parallax2D`, `scroll_scale` 0.3 (far), 0.6, 1.2 (near).
7. **Paint over it.** Raw scan behind drawn heroes looks like two games. `paint_over_base.png` is the same view with 24 colours and no specks: paint on top, in your own palette, and drop its contrast below the heroes'.
8. **Video or pictures from a path:** in the editor open the timeline, set a key at each end, `Render > Video` (mp4, or numbered PNGs with a clear background). 4 to 6 seconds, one direction, no turn faster than 30 degrees a second. Same thing without the editor: `splat-transform place.ply view.webp --camera-pos 0,1.4,6.3 --camera-target 0,1.3,0 --camera-fov 32`.
9. **A mesh to stand on:** `splat-transform place.ply --seed-pos 0,1,2 --collision-mesh place.voxel.json` writes `place.collision.glb`. `--seed-pos` is a free spot at chest height. Outdoors add `--voxel-floor-fill`, in rooms `--voxel-external-fill --voxel-carve`. In Godot: `mesh.create_trimesh_shape()`. This and the `.webp` pictures need a graphics card; `clean` and `layers` do not.

**Size:** one splat is 56 bytes in a plain .ply, up to 248 with colours that change with the view. A million is 56 to 248 MB. Our test place, 127,679 splats: .ply 7.2 MB, .compressed.ply 2.1 MB, .sog 0.9 MB. Smaller still: `--filter-harmonics 0` (no shine), then `--decimate 50%` as the last action, written to a `.ply`. Do that first if a scan has over a million: our picture script is slow.
**Phones:** splats lie over each other in many see-through layers, and that is what a phone is slowest at. Begin with under 300,000 (our guess, not measured), half the picture size, and measure 5 minutes of play, warm phone. For a phone game pictures cost next to nothing: take them.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| Blurred blobs hang in the air | the program guessed where the film showed little | box, then delete low opacity; film that side again |
| The floor tilts, the hero slides or floats | the scan has no idea of "up" or metres | turn and scale it first, before any cut |
| Half a tree in the middle layer | a cut goes through it | move the cut into empty space |
| Sky shines through small holes in a wall | too few splats there | `layers` closes small ones; paint the rest |
| It looks like a photo with a sticker on it | light and detail differ from the heroes | paint over, one light direction, less contrast behind |
| Everything is sharp and nothing is important | a scan has no centre | darken the edges, keep one lit place where the action is |
| The phone gets hot | layers over layers | pictures or a video in its place |

## Look

`python3 scripts/splat_place.py demo out` builds a small test courtyard with 1,200 blobs and haze in the air, cleans it, and writes the pictures.
- `before.png` and `after.png` beside each other: nothing in the air, nothing real gone. The script counts: exactly the place's own splats are left.
- `near.png`, `middle.png`, `far.png` on a loud colour: no halves, no holes. Then `pan.gif`: do near things pass quicker than far ones, and does no gap open?
- `sizes_and_colours.png`: is the person as high as a person would be beside that door?
- Your game's hero in front of the finished background, both small: whom do you see first?

Out of 10: 4 is a raw scan with blobs. 7 is clean, straight and cropped. 9 is painted so that hero and place look drawn by one hand. 10: someone who knows the place smiles, someone who does not only sees your world. Mend the weakest thing first, then look again.

## Works well with

`one-look-style-guide` (one hand for all pictures), `tiles-and-room-art`, `godot-2d-light-and-mood`, `godot-3d-models-in-game`, `blender-python-models` (build near things after the scan's sizes), `trailer-and-store-pictures`, `threejs-scene-setup` (a game in the browser), `performance-optimization`.

Tried here, December 2026: splat-transform 3.13.1 on Node 22 with the test courtyard (crop, all formats, there and back without loss of splats, one rendered picture that matches ours, a collision mesh of a 1.4 m piece loaded in Godot 4.7.2). Without a real graphics card the mesh of the whole place was not done after 55 seconds.
Not tried: a real film, any training program, the editor by hand, the Godot add-on, a phone. The viewer page was opened here only as far as its loading bar.
