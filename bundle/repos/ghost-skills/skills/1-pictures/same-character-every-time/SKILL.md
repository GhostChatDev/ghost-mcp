---
name: same-character-every-time
description: "Keep a hero looking the same in every picture and video: face, hair, clothes, colours, angles. Use when someone makes a comic, picture book, film, mascot or series and says it is a different person each time, keep my character, make more pictures of her. Gives a character sheet to fill in, words to copy and a way to mend drift."
---

# The same hero in picture 1 and picture 20

At the end you have a character card in words, a sheet of the hero from several sides, and a series in which a child would point and say "that is her" each time.

## Do it

1. **Find a hero that can be kept.** Models forget small things and hold on to big ones. Choose 5 fixed marks, no more:
   - the outline: could you know the hero as a black shadow? (a wide coat, a very tall hat, a round belly)
   - hair: shape and colour, with one odd thing
   - one thing on the face (round glasses, a gap between the teeth, a scar through the left eyebrow)
   - clothes: one main piece in one strong colour, one second piece in another
   - one object that is always there
   Keep away from: small logos, checks and stripes, many buttons, five necklaces. They are different every time.
2. **Fill in the card.** Every mark gets plain words, and colours get a name and a number. Words stay the same for ever: never "coat" today and "jacket" tomorrow.
3. **Make the reference picture first.** Front view, whole body, standing still, quiet face, plain light ground, even light. Make 4 to 8, choose one, and check all 5 marks. All later pictures come from this one.
4. **Make the sheet from it.** Give the reference picture along and ask for one view at a time: front, three-quarter left, side, back; then the face close up with four feelings. One view for each picture keeps more detail than all on one page.
5. **Every scene: reference picture plus fixed block plus scene.** Copy the block word for word. Give 1 to 3 reference pictures: the whole body, the face, and the view nearest to the new one. Always go back to the first picture. Never take picture 7 as the reference for picture 8: small mistakes add up.
6. **After every fourth picture lay all next to each other** and look for drift. Mend at once.
7. **For a video** make the first picture of each shot this way, check it, and only then let it move (`picture-to-video`). In the words for the movement say what moves, not how she looks; the picture knows that already.

## The card, filled in

```
NAME      Mara Voss (invented), lighthouse keeper, about 45, small and sturdy, 5.4 heads tall
OUTLINE   a bell-shaped coat on thin legs, bob haircut like a helmet
FIXED 1   black bob to the chin, one white streak on HER RIGHT side (left in the picture from the front)
FIXED 2   round silver glasses
FIXED 3   mustard coat to the knee, three wooden toggles     #E0A526
FIXED 4   teal scarf, one end hanging down in front          #1F7F86
FIXED 5   dark red rubber boots                              #8C2F2B
FACE      light brown skin, straight nose, thick straight eyebrows, small mouth
OBJECT    a small black lantern, only in scenes outside
MOVES     walks with short quick steps, hands still, looks before she speaks
NEVER     a hat, a hood, long hair, an open coat
LOOK      flat drawing, few shapes, no outlines, one side in shade
```

## Words to copy

**Fixed block** (stands word for word in each prompt):
> Mara, a small sturdy woman of about 45 with a black chin-length bob and one white streak on her right side, round silver glasses, thick straight eyebrows. She wears a closed knee-length mustard coat with three wooden toggles, a teal scarf with one end hanging in front, and dark red rubber boots.

**Reference picture:** [fixed block] She stands still, seen from the front at eye level, arms hanging a little away from the body, calm face, feet visible. Plain light grey ground, even light, no other things. [LOOK line]. Upright 4:5, she fills 85 percent of the height.

**Another side:** The same woman as in image 1, same clothes, same colours, same size, now seen [from her left side / from behind / three-quarter from the left]. Same calm pose, same light, same ground. Change nothing but the direction she faces.

**Feelings:** The same woman as in image 1, only head and shoulders, same direction, same light. Her face: [she has just heard a noise downstairs: eyebrows up, mouth a little open]. Hair, streak, glasses and scarf stay as they are.

**Scene:** Image 1 shows Mara. [fixed block] Now: [she kneels on wet rock at dawn and holds her lantern over a stranded seal pup, her coat tail in the water]. Seen from [the side, at the height of the seal]. Light: [grey morning, warm lantern light from below on her glasses]. [LOOK line]. Take face, hair and clothes from image 1, but not its pose, not its light and not its plain ground.

**Two heroes:** give each a different outline, main colour and height, and name the place: "Image 1 is Mara, she stands on the left. Image 2 is Otto, a head taller, in a grey jumper, he stands on the right. They are different people and don't swap clothes." Make both alone first.

**Another outfit:** change only one of the five marks and say it: "tonight without the coat: a grey jumper; glasses, white streak, teal scarf and red boots stay". Put the new outfit on the card as its own line.

## Check each picture (yes or no)

1. Outline: still her as a black shadow?
2. Hair: length, colour, streak on the right side of her head?
3. Face thing: there, same shape?
4. Main colour: same coat, same length, three toggles?
5. Second colour and boots?
6. Age and body: not younger, taller or slimmer?
7. Kind of drawing: same line, same shade, same amount of detail?
8. Two of her in the picture? Things nobody asked for?

8 yes: in. 7 yes: mend. 6 or fewer: make it again, mending takes longer.

## Mending drift

| People notice | Why | Mend it with |
|---|---|---|
| The streak or scar changes sides | left and right are weak words | "on the left in the picture"; or mirror the whole picture if there are no letters in it |
| She gets younger and prettier | models pull faces to the middle | age, eyebrows and nose in the block, face picture as second reference |
| Coat turns orange in the evening | the light colours everything | "mustard coat, darker because it is evening", check against the number |
| Always the same stiff pose | the reference is copied whole | "take face and clothes, not the pose", a verb, another camera height |
| Clothes of two heroes mix | too alike | different main colours, make them alone, then put both in one (`edit-a-photo`) |
| From picture 9 on all is a bit off | each made from the one before | back to picture 1, make 8 again |
| Small, far figures have no face | too few pixels | fewer marks count there: outline and main colour; or come closer |
| One thing wrong, the rest perfect | normal | change only that with `edit-a-photo`, don't make it all again |

If the tool can learn a figure from pictures: 10 to 20 checked pictures from different sides, in different light and in front of different grounds, all of them with 8 yes. One wrong coat in there is learnt too.

## Look
```
python3 scripts/character_sheet.py demo OUT_FOLDER
python3 scripts/character_sheet.py CARD.json --out sheet.png
```
Look at each picture, write its head box into `CARD.json` (the comment at the top of the script shows how) and you get all pictures in one row, all heads at the same size below, and for each fixed colour whether it is there. In the example picture 4 has another coat, the streak on the other side and no glasses. The script reports the coat; streak and glasses you see in the row of heads. Without tools: open picture 1 and the new one next to each other and go through the 8 questions.
Score out of 10 for the whole row. 10 is: somebody who has seen only picture 1 finds her in all the others at once, and no picture stands out from the row. The worst picture gives the score. Mend that one first.

## Limits
Invented heroes only, or a real person who said yes to this series and has seen the result. Don't build on a known film, game or comic figure. No sexual pictures; child heroes only in harmless stories, dressed for the weather. Tell the readers that it was made with AI where the law or the place asks for it.

## Works well with
`picture-prompts` for the scenes. `edit-a-photo` for one wrong thing. `storyboard-and-shots`, `picture-to-video` for a film. `one-look-for-a-whole-project` for colours and drawing beyond the hero.

Tried: the script with Python 3.13, numpy 2.5 and Pillow 13 on five pictures drawn by code; it finds the wrong coat and is not fooled by the evening picture.
Not tried: the words with a paid picture model, training a figure, and the colour check on real photos. Strong coloured light can fool it, and so can another thing in nearly the same colour (a red-brown shadow counts as red boots).
