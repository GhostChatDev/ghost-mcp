---
name: model-on-a-web-page
description: "Shows one 3D model (.glb) well on a normal web page: soft studio light and shadow, turned by finger, mouse or arrow keys while the page still scrolls, loaded only when it comes near, quiet when nobody touches it, and a matching still picture when 3D is missing, slow or not wanted. One command puts it into a site, another tries it like a visitor. Use when someone wants a 3D product, hero, character or prop on a website, landing page or shop page, or a model viewer that is too slow, blocks scrolling, looks dark or shows an empty box."
---

# A 3D model on a web page

At the end the page shows a picture at once, the picture becomes a thing you can turn, and nobody ever sees an empty box.
For a whole 3D game or world: `threejs-scene-setup`, `world-taste`. Many models, clips or decoders by hand: `threejs-gltf-loading`. The page around it: `web-pages-with-taste`.

![Without 3D, on a PC, on a phone, and turned by the mouse: picture and 3D are the same](example.png)

## Do it

1. **Have a good model.** Under 1 MB for a phone, 3 MB at most. Made with `blender-python-models`, checked with `blender-model-check`. Too big, or packed with Draco:
   `npx @gltf-transform/cli optimize in.glb out.glb --compress meshopt --texture-compress webp --texture-size 1024`
2. **Put it into the site** (Node, npm and playwright; the first time it fetches three.js and esbuild):

   ```bash
   node scripts/add.mjs SITE_FOLDER model.glb --alt "A small green dragon with orange wings" --turn -30 --tilt 8
   ```

   It makes `SITE_FOLDER/model/` and `model-demo.html`, takes the still picture from the very same view, and prints the lines for your page. Nothing comes from
   somebody else's server. `--ratio 1:1` changes the shape of the picture, for example for a phone page.
3. **Choose the view like a photographer.** Three quarters from the front (`--turn` -20 to -40), a little from above (`--tilt` 5 to 12). The picture is what most people
   will ever see: does it say in one second what this is? Else change the two numbers and run it again.
4. **Set it in the page.** Give it the width of the text or the whole screen, never a small box with a border. The ground is the page's own colour: the picture is
   see-through and brings its shadow. Say once in words that it can be turned. No endless spinning: it costs battery and says nothing.
5. **Try it like a visitor**, on your real page:

   ```bash
   node scripts/check.mjs SITE_FOLDER/index.html OUT
   ```

   22 things: finger sideways turns, finger up and down scrolls, keys, rest, less motion, saving data, no 3D, lost file, no JavaScript, the card drops 3D, the jump from picture to 3D. Mend each `MEND`, open `OUT/sheet.png`.
6. **On the server:** switch on gzip or brotli for `.js` (654 kB become about 165) and `.glb`, send `.glb` as `model/gltf-binary`, let browsers keep the `model/` folder.

On the `<figure>`: `data-turn`, `data-tilt`, `data-clip="Idle"` (plays a clip of the model; give it to `add.mjs` as `--clip Idle`, so that the picture has the first pose), `data-ask="Turn it in 3D"` (3D only after a tap: for a second or third model on one page).
Every `.model` is its own 3D window; browsers allow about 8 to 16. More than two on a page: use `data-ask`.

## Why it is built like this

| What people notice | Why it happens | How it is here |
|---|---|---|
| "I cannot scroll past it" | the 3D part takes every touch (`touch-action: none`) | `pan-y`: up and down belongs to the page, sideways to the model |
| An empty box for 4 seconds | nothing until three.js and the model are there | the picture is part of the page, 3D fades in over it |
| It jumps when 3D comes | the picture was made somewhere else | the picture is taken from this very view |
| Black or like plastic | no surroundings to mirror | a soft room as light, one warm key from the upper left, one cool edge from behind |
| The colours are not ours | film-like tone curve | `NeutralToneMapping`, made for things on show |
| It floats | no shadow | a soft shadow that goes with the turning |
| Hot phone | 60 pictures a second for a thing that stands still | draws only while something moves, is seen and the tab is open |
| Stutters on weak phones | three times the pixels | never more than 2 per point, and fewer when pictures come late |

## Look

1. The still picture alone, small, in grey: is it clear? Does it stand on the ground?
2. Turn it once round. A hole, a dark side, a part through another? Mend the model, not the page.
3. On a real phone: swipe over it with the thumb ten times. The page must never stick.
4. Is it needed? If turning it tells nothing new, the picture is enough, and faster.

Out of 10. **10:** people turn it twice because it is beautiful. **7:** works everywhere, light is right, the view is a bit dull. **4:** a grey box in a grey box.

## Tried

Chromium on Linux without a graphics card, as PC and as phone: all checks with our own dragon, chest and walking ranger, a packed model and one of Khronos' sample models;
planted faults were found. A second pair of eyes found four more (empty while resizing, Alt and left, lost focus, names in other scripts): mended and tested. Written for three.js r187, MIT.
Not tried: Safari, Firefox, a real phone and its speed, models over 3 MB, models packed with KTX2 (`add.mjs` says so and stops).

Learned from, in our own words and code: [open-3d-skills](https://github.com/Moh4696/open-3d-skills) by exploraX (MIT): no pictures drawn while nothing moves, a limit for pixels, getting everything ready behind the still picture. Its worlds and scroll films are worth a look for bigger things; nothing of it is copied.
