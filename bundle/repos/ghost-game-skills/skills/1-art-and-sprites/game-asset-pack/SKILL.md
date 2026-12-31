---
name: game-asset-pack
description: "Turn your game art into a clean pack others can use or buy: folders, names, preview, readme, licence, zip. Use when you want to sell or give away sprites, tiles or icons, put an asset pack on itch.io, hand art to another developer, or must know where every file is from. A script makes the folder, checks names, sizes, licences and origins, and zips it."
---

# A pack of game art that others can trust

At the end you have one folder and one zip: art in clear folders, a preview picture, a readme, a licence, a list of changes, and a manifest that says where every single file is from.

![Preview picture made by the script](example.png)

## Do it

Needs Python 3.10 or newer, and Pillow 10.1 or newer (the demo also numpy). Commands run in this skill's folder.

1. **See a finished one:** `python3 scripts/asset_pack.py demo OUT`. It draws 16 things and a bee, makes the pack, zips it, spoils a copy in 9 ways and finds all 9.
2. **Decide what the pack is,** in one line: for which kind of game, which style, how many. "16 things to find and a flying bee, for a side view adventure at night." 15 to 30 pictures that fit together beat 200 that do not.
3. **Empty pack:** `python3 scripts/asset_pack.py new night-orchard-items "Night orchard items"`

```
night-orchard-items/
  README.md  LICENSE.txt  CHANGELOG.md  manifest.json  preview.png
  sprites/   honey_pot.png             one thing, one picture, all the same size
  sheets/    bee_fly_32x32.png         one move, frames in one row, size of ONE frame in the name
  tiles/     ground_32x32.png
  palette/   palette.hex
  source/    files you draw in, or the script (leave it out if you do not want to share it)
```

4. **Names:** small letters, digits, `_` and `-`. What, then move, then size: `beetle_walk_48x32.png`. No spaces, no `final2`. A name never changes after the first version: other people's games point to it.
5. **Put the art in, then stamp it:** `python3 scripts/asset_pack.py stamp PACK --by "Pen name" --from "drawn by hand" --licence CC0-1.0`. New files get their origin, size, frames and hash; `preview.png` is made. Files from different places: copy and stamp them one place at a time. Never stamp "drawn by hand" on something you downloaded.
6. **Choose the licence yourself** (an agent asks the person, and never picks it alone):

| Licence | Others may | They must |
|---|---|---|
| CC0-1.0 | do everything, also sell | nothing |
| CC-BY-4.0 | do everything, also sell | name you |
| CC-BY-SA-4.0 | do everything, also sell | name you, and keep the same licence for changed art |
| own | what you write in LICENSE.txt | what you write there |

   For a pack you sell, "own" usually says: use in any number of games, also sold ones; change it; do not sell or give away the files themselves as art. A CC0 file cannot be taken back. Things from others go in only if their licence allows passing them on: NC ("not for money"), ND ("no changes") and "found on the net" stay out.
7. **Readme,** four parts, short: Inside, Use it (filter, frames, pictures per second), Licence in one line, Made with. Say honestly what came from an AI model. Shops ask about it, and the rules change: read the shop's page on the day you publish.
8. **Check:** `python3 scripts/asset_pack.py check PACK`. `mend` stops the zip. `look` is for your eyes: a frame that touches the rim, hidden words in a picture file (AI tools store the prompt there), a folder name of your computer or a mail address.
9. **Zip:** `python3 scripts/asset_pack.py zip PACK OUT` makes `night-orchard-items-1.0.0.zip`, opens it again and compares every file. The same pack always gives the same zip.
10. **Next version:** last number for mended pictures, middle one for new pictures, first one when names or sizes change. Change it in `manifest.json`, write the lines in `CHANGELOG.md`, stamp, check, zip. Keep the old zip.

Uploading needs the person's yes; how it goes: `itch-publish`.

## Good and bad

| What people notice | Why | Mend it |
|---|---|---|
| "How many frames?" | size not in the name | `walk_32x32.png`, pictures per second in the readme |
| The figure jumps in the game | frames have different middles or feet | one cell size, feet on one row (`sprite-sheet-packer`) |
| Blurred art | the user has a soft filter | write the nearest filter into the readme |
| "May I sell my game with this?" | licence missing or vague | one line in the readme, the whole in LICENSE.txt |
| One picture from elsewhere | collected in a hurry | origin at stamping, one place at a time |
| Update breaks their game | files renamed | old names stay, new art gets new names |
| Nobody clicks | preview full of words, art tiny | art large, one calm colour, name and count, nothing else |

## Look

1. `preview.png` at 315 x 250, the size of a small shop picture: do you see at once what it is? 1260 x 1000 is exactly twice 630 x 500, a common cover size.
2. All pictures side by side: does one look like a guest? Take it out.
3. Be a stranger: unzip into an empty folder, make a new Godot project, and get one move playing with only the readme. Every question you had to ask is a line that is missing.

Score out of 10. **10:** a stranger has art moving in five minutes and never asks about the licence, the check is clean, and the preview could hang in a shop. **6:** good art, but you must guess frames and rights. Mend rights first, then the readme, then the preview.

The example is about 9. Weakest: only one move, and no second preview that shows the things inside a game scene. Add one for a real shop page.

## Works well with

- `one-look-style-guide` and `sprite-check-and-mend` before packing, `sprite-sheet-packer` for the sheets, `tiles-and-room-art` for tiles.
- `itch-publish` for the upload, `trailer-and-store-pictures` for more pictures, `create-game-assets` for rights while art is being made.

Tried here: Python 3.13, Pillow 13.0.0, zip opened and compared. This is practical help, not legal advice.
Not tried: a real upload or sale, packs with sound or 3D files (they are listed and hashed, not looked into).
