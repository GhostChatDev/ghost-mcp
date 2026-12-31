---
name: scene-director
description: "Use when a short cinematic three.js scene (game intro, product reveal, world preview, title sequence) is only an idea, a brief or a reference image: turns it into one filled scene brief with a hero subject, look, light, shots, duration and quality profile, before any code. Step 1 of Ghost Cinematics."
---
# Skill: Scene Director

## Purpose

Turn an idea into one small, buildable scene plan: a filled
`../templates/scene-brief.md`. Every later step reads that file, so a choice
that is not in it does not exist. This skill decides; it writes no scene code.

## When to use it

- Step 1 of Ghost Cinematics: someone asks for an intro, reveal, preview or
  title sequence, with or without a reference image.
- An existing scene has no brief, or its brief no longer fits what is wanted.
- The engine is three.js. Setup, loading and resize follow
  `../../3-motion/threejs-film-scene/SKILL.md`; name that skill in the brief.

## When not to use it

- Games and anything with a win or lose state: use
  `game-planning-and-scope` in the ghost-game-skills repository.
- Scenes the viewer steers (product viewers, free cameras). They have no shots.
- An exact copy of a real place, person or product from a photo. This pack
  cannot do that; see step 2.

## Steps

### 1. Read before you decide

1. Read the target repository's own instructions, its three.js version and its
   checks. If they forbid something the idea needs (for example outside art or
   post-processing), the repository wins: write the limit into the brief.
2. Copy `../templates/scene-brief.md` into the target project, for example as
   `SCENE.md`. Keep every heading.
3. Fill in what the person already said, in their words. Ask only about a gap
   that changes the scene and that you can't settle with a default. Ask at most
   three questions, all at once. The defaults are in step 5.

### 2. Treat a reference image as a target, not as data

- Write down what you see: subject, main shapes, 3 to 5 colours, where the light
  comes from, mood. Keep "seen" and "guessed" apart.
- Say in the brief, in plain words: the back, the inside and everything hidden
  is **invented, not recovered**, and proportions are estimates.
- Don't copy a brand, logo, character or artwork from the image. Take the mood
  and the light, and design an original subject.
- Can't open the image? Say so and work from the written idea. Never describe an
  image you did not see.

### 3. Choose one of each

| Choose | Rule |
| --- | --- |
| Hero subject | One thing. If you name two, one of them is a prop. It must be recognisable as a dark shape alone. |
| Environment | One place, with at most three supporting props. Each prop has a reason. |
| Look | One style, 4 to 6 colours as hex values, one of them the accent. `../../1-pictures/picture-looks/SKILL.md` has ready looks. |
| Light | One key light: direction, warm or cool, time of day. At most one fill. It does not move to a new side between shots. |
| Feeling | One sentence and two or three mood words. Every later choice has to serve it. |

### 4. Sketch the shots

1. Use 2 to 4 shots for a first build. Give each one a job: *show the place*,
   *show the subject*, *end on the title*.
2. For each shot write: an id in lower-case words, seconds, what the camera
   does, what is in focus, and **why** it moves. No reason means no move.
3. Keep a shot between 2 and 6 seconds. The seconds must add up exactly to the
   total. Write the sum out, for example `4 + 5 + 3 = 12`.
4. Say how each shot starts and how the last one ends: cut, fade or dissolve.
   Use a cut unless there is a reason. `shot-timeline` allows a fade out only on
   the last shot.
5. Give every focus target a name. The same names are used in the timeline's
   `targets` and in the scene.

Don't write camera coordinates here. They belong to `shot-timeline`.

### 5. Set the limits

- **Total:** 8 to 15 seconds. Default: 12.
- **Quality profile per device:** default `light` on phones and `standard` on
  desktop, from `../references/quality-profiles.md`. Check the idea against the
  profile now. `light` has no post-processing and no shadows, so a scene that
  only works with bloom needs another idea, not another profile.
- **Reduced motion:** name one: a static frame (which shot?) or a slow pan.
- **Sound:** none, unless it was asked for. Then it starts only after a click or
  tap and needs a recorded licence.

### 6. Cut, and write down what you cut

Read the plan again and remove what does not help the feeling. Put it under
"Explicitly out of scope", so that nobody adds it later by accident. Things
that usually go there: a second subject, crowds, gameplay, weather that nobody
asked for, a longer version, extra shots.

A new wish after this point changes the brief first and the scene second. If it
adds something, ask what goes out.

### 7. Hand over

Show the person a short summary: subject, place, look, light, shots with
seconds, and the out-of-scope list. Continue with `shot-timeline` when they
agree, or when they have already told you to build without asking.

## Example

Idea: *"A cool intro for my game about an old lighthouse."*

- **Hero:** a short, leaning lighthouse with one lamp. **Place:** a small rock in
  a calm night sea. **Props:** a boat, a stair, a fence.
- **Look:** low poly; `#0e1a2b #1f3a52 #5b7f95 #d9d2c0`, accent `#ffb347`.
- **Light:** cool moon from the upper left. The lamp glows, but lights nothing.
- **Feeling:** "Someone is still waiting here."
- **Shots:** `sea` 4 s, a slow push over the water: shows how alone it is.
  `lamp` 5 s, a rise along the tower to the lamp: the lamp is the story.
  `title` 3 s, camera still, title over the sky: time to read. `4 + 5 + 3 = 12`.
- **Out of scope:** people, storm, waves that break, a day version, sound.

## Common mistakes

- Two heroes. The camera then has no reason to go anywhere.
- "Cinematic" as the look. It says nothing: name the style, colours and light.
- A camera that moves because it can.
- Shot seconds that don't add up to the total. `shot-timeline` refuses them.
- Promising that a photo will be rebuilt exactly.

## Done means

- Every heading of the brief is filled, or says "none" with a reason.
- There is one hero, one place, one look and one key light.
- Every shot has a job, a reason to move and a focus target. The sum is right.
- There is a profile per device, a reduced-motion choice and an out-of-scope
  list.
- With a reference image: seen and guessed are apart, and "invented, not
  recovered" is written down.
- No scene code was written in this step.
