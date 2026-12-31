---
name: product-photos
description: "Photos that sell a thing: on white, in use, close, in a hand, as a set. For a small shop with only a phone. Use when someone says product photo, shop picture, white background, make my candle look good, or listing pictures. Has the list of 8 pictures, light with a window and paper, true colours and size, and what a picture may not promise."
---

# Product photos for a small shop

At the end you have 8 pictures of one product that answer what a buyer asks, in true colours and true size.
The letters on the packet are the real ones, and nothing is shown that the buyer does not get.

## Do it

1. **Start from a real photo of the real thing.** An invented product picture has an invented label, a wrong lid and one button too many. That is a complaint waiting to happen. AI may change what is **around** the product. It may not make the product. Without a photo you can only make a rough picture for planning: say so.
2. **Ask for five facts:** what it is made of, size in centimetres, what is in the box, who buys it and for what, where the picture goes (shop page, market place, poster). Look up the size and ground rules of that place; many want a pure white first picture, square, at least 1000 pixels, no added words.
3. **Take the photos with a phone** (next part). Ten minutes for all eight.
4. **Mend the light, not the thing:** `python3 scripts/white_ground.py mend photo.jpg white.jpg 2000`. It measures the paper, takes away yellow and dark sides, and puts the thing in the middle.
5. **Make the pictures in use** with the words below, and always give the real photo along.
6. **Hold the real thing next to the screen.** Compare label, colour, number of parts, proportions. If one is wrong, the picture is wrong, however nice it is.

### The table by the window
- A table one metre from a window **without** direct sun. Window at the side, lamps in the room **off**: two kinds of light give two colours.
- A big sheet of white paper, at least 70 x 100 cm, taped to the wall and running down over the table in a curve. No fold, no corner. The paper must reach all four edges of the photo.
- A white card on the dark side, 20 cm from the thing. Nearer is brighter. A **black** card there gives a dark clear edge: good for glass and white things.
- Phone 1 metre away, use 2x or 3x. Close with 1x makes bottles fat at the top. Camera as high as the middle of the thing. Lean the phone on books, use the timer.
- Touch the thing on the screen, hold until it locks, then pull the light up until the paper is nearly white but not burnt out. Wipe lens and product. Take three of each.

| Material | What to do |
|---|---|
| Glass, bottles | light from behind through thin paper; black card left and right just outside the picture draws the edges |
| Metal, shiny lids | they show the whole room: put white paper all around, leave a hole for the phone, one long bright line is enough |
| Matte, wood, wool | light low from the side, so that the surface shows |
| Cloth | iron it; let one fold fall, otherwise it looks like paper |
| Food | light from behind on the side; steam and crumbs; take it in the first three minutes |
| White on white (cream candle, soap) | light grey paper behind it, a black card at both sides; do not make the ground pure white: `mend` refuses it, because it would bleach the thing |
| Candles, lamps | cut the wick to 5 mm, wait two minutes until the flame stands still, no draught. Touch the **wax** on the screen, not the flame, and pull the light down until the flame keeps its yellow edge. Take picture 1 unlit, picture 4 lit in a dim room. Nothing that burns within 30 cm, never leave it alone |

### The 8 pictures of one product

| No. | Picture | It answers | How |
|---|---|---|---|
| 1 | Alone on white, straight | What is it? | fills 80 to 85% of the square, nothing else in it |
| 2 | Turned a little, from above | What shape has it? | camera 30 degrees above, shows top and side |
| 3 | In a hand, or next to a known thing | How big is it? | whole hand, natural hold; write the centimetres in the text beside it |
| 4 | In use | What does it do for me? | the second in which it helps, a real place |
| 5 | Very close | Is it well made? | seam, grain, bubbles; one place only, light from the side |
| 6 | Back or label | What is in it? | flat, sharp, every word can be read |
| 7 | Everything in the box, from above | What do I get? | exactly the parts, in a row, equal gaps |
| 8 | All colours or the set | Which one? | same light, same size, true colours in one photo |

Picture 1 wins the click. Pictures 3 and 7 save you from parcels coming back.

## Words to copy
Give the real photo with each. Change what is in [ ].

- **New surroundings:** `Keep the [jar] from the photo exactly as it is: shape, lid, every letter, colour. Put it on [a worn oak table in a kitchen, a slice of bread with one bite taken beside it]. Window light from the left as in the photo, soft shadow to the right on the table, ground out of focus. The jar takes up 60% of the height. No other product, no new letters.`
- **In a hand:** `The [soap] from the photo lies in the open hand of [a potter with clay under her nails]. True size: it is [8 cm] long, as long as her palm is wide. Skin real, light from one window. Letters on the soap unchanged.`
- **The second it helps:** `[Rain at a bus stop, evening.] A man opens the [umbrella] from the photo, drops fly off its edge and light up. We see the [handle] clearly. The umbrella keeps its real colour [#B3202A] and its [8] ribs.`
- **Set from above:** `Seen straight from above on plain [warm grey] paper: exactly [1 teapot, 2 cups, 1 sieve], in one row, equal gaps, one soft light from top left, all shadows in the same direction. Nothing else.`
- **A candle at work:** `The lit [candle] from the photo stands on [the edge of a bath], evening. Its flame is the only near light: warm on the wall beside it, the melted wax shines through at the top, the far side of the room falls into deep blue. One small sharp flame, no star, no second flame. Glass, label and [amber] colour exactly as in the photo. Nothing that burns near it.`
- **Only a place, product put in later:** `An empty [stone shelf in a bathroom], light from the left, a soft bright wall behind, free room in the middle [30%] wide. No bottles, no letters.` Then lay the cut-out product in and draw its shadow. This keeps the label safest.

**Letters on the packet.** If the tool bends even one letter, don't ask again: lay the packet from the real photo back over the picture. Check at full size: name, amount, warning signs, bar code.

## A whole example
Low Orchard, an invented jam kitchen, sells plum jam, 250 g, 9 cm high. The phone photo was yellow and dark on the right. Mended with the script: ground white, the jam plum red again instead of brown, the soft shadow stays. Picture 3: the jar in a hand in a gardening glove, "9 cm" in the text. Picture 4: a knife has just drawn a line through jam on toast, the jar behind it, label to the camera. Picture 7: one jar. Not the spoon, not the cloth: the buyer does not get them.

## What a picture may not promise
- Things that are not in the box, unless the text beside the picture says "without spoon".
- Bigger, fuller, thicker or more than it is. No tiny hand, no doll's table, no jar filled higher.
- Effects: before and after, healing, slimmer, whiter teeth. Only what you can prove.
- Seals, prizes, stars, "organic", "handmade" that are not true. No invented customers, no invented reviews.
- A real person who did not say yes. A face made by AI is no "happy customer".
- Another firm's logo in the picture. A colour that is not the one you send.
No sexual pictures to sell a thing. Children only with their parents' yes and in harmless scenes.
In many places a misleading picture breaks the law on fair trade. Some market places want AI pictures to be marked. Look it up for the country and the shop.

## Good and bad

| People notice | Why | Mend it |
|---|---|---|
| Grey or yellow ground | phone makes white paper grey; lamp in the room | lamps off, `white_ground.py mend` |
| It floats | cut out without its shadow | keep the soft shadow, darkest where it touches |
| Pasted into the scene | light from the other side, other height of camera | same side of light, horizon at the same height |
| You see yourself in the lid | shiny things mirror the room | white paper around, phone behind a hole |
| Bottle leans, neck too big | too near, camera too high | step back, 2x, lens at the middle |
| Smells of advertising | too clean, too many petals and drops | one trace of use, two things around it at most |

## Look
Look at all 8 side by side, then picture 1 at 150 pixels: do you still know what it is? Then real thing beside screen. Then `python3 scripts/white_ground.py check white.jpg`.
Out of 10: 5 is sharp and white. 8 answers all eight questions with the same light. 10 is: a stranger can say what it is, how big it is and what comes in the box, wants to hold it, and is not surprised by the parcel. Mend the weakest picture first, then look again.

## Works well with
`edit-a-photo` for changes around the product. `picture-looks` for one kind of light in all pictures. `ads-and-product-videos` to make it move. `one-idea-many-sizes` for poster and square. `find-and-mend-ai-faults` for letters and fingers. `picture-prompts`.

Tried here: `scripts/white_ground.py demo OUT` with Python 3.13, numpy 2.5, Pillow 13. The test photo is a drawn jar with bad light laid over it, one warm, one blue and dark. Its colours were wrong by 42 steps of 255 before and by 5 after. A patterned table, empty paper and a cream candle on white paper are refused; drawn candles in amber glass, honey and sage came out clean, also from a photo saved sideways.
Not tried: a real phone photo, shiny things in the script, the words with a paid picture tool.
