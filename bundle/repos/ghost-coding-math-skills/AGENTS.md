# AGENTS.md: how to use these skills

Sound, music, pictures and video from code and numbers alone: no recordings, no stock files, no paid service. Node 20 or newer, nothing to install.

## Which skill for what
- Effects in a game or app (blows, shots, coins, steps, jumps, clicks, wins): `game-sounds`
- Voices without an actor (robots, creatures, monsters, ghosts): `robot-and-monster-voices`
- A place that plays in the background (rain, wind, sea, fire, cave, forest, night, machines): `weather-and-places`
- Many sounds that must fit together, or music that steps back for a voice: `mixing-and-loudness`
- Music for a menu, a fight, exploring or a win: `music-from-code`
- A simple icon, backdrop, pattern or title picture: `pictures-from-code`
- A short video without a video model: `video-from-code`

Read only the SKILL.md you need. All skills, one line each: `skills/INDEX.md`.

## Rules
1. Copy a script together with `lib/` and keep the folders as they are; the scripts import from `../../../../lib/`.
2. Same name and same seed, same sound. Use other seeds for sounds heard often, so the same one never plays twice running.
3. Run the script's `check` after a change: nothing silent, broken, clipping or doubled.
4. Before you hand sounds over, run `mixing-and-loudness` on the whole folder and listen on a phone speaker.
5. Music: `lib/music.mjs` (scales, chords, melodies), `lib/band.mjs` and `lib/instruments.mjs` make it, or use `music-from-code`.

## Checks
`python3 check.py` (skills, links, this file and the index fit together) and `node check-all.mjs` (every script's own check and every test).
