# Media and chat skills: read this page, then only the skills your task needs

Find the line that fits, read those skills in that order, and nothing else. Skip what the task doesn't need.

| The person wants | Skills, in this order |
|---|---|
| **A picture** | `picture-prompts`, `picture-looks`, `find-and-mend-ai-faults` |
| A photo changed or mended | `edit-a-photo`, `find-and-mend-ai-faults` |
| The same hero in many pictures, a comic or a picture book | `same-character-every-time`, `comics-and-picture-stories` |
| Pictures of a product, a shop, an advert | `product-photos`, `ads-and-product-videos`, `one-idea-many-sizes` |
| A poster, cover or thumbnail | `thumbnails-posters-and-covers`, `one-idea-many-sizes` |
| A pattern, wallpaper or stickers | `patterns-wallpapers-and-stickers` |
| **A video** | `storyboard-and-shots`, `video-shot-prompts`, `find-and-mend-ai-faults` |
| A short upright video | `short-video-people-finish`, `voice-over-and-captions` |
| A picture that moves | `picture-to-video` |
| Own clips cut together | `edit-phone-footage`, `film-look-and-colour` |
| A music video | `music-and-song-prompts`, `music-video-and-beat-cuts` |
| A speaker or a talking figure | `talking-person-videos`, `voice-over-and-captions` |
| **An explainer video made with code** | `explainer-script`, `explainer-video-by-code`, `voice-over-and-captions` |
| A video that teaches coding | `explainer-script`, `coding-lesson-video` |
| Numbers or maps that move | `charts-and-maps-that-move` |
| **Motion:** titles, logo, loops, GIFs | `motion-basics`, `titles-and-text-motion`, `logo-motion-and-loops` |
| Motion in an app or a page | `motion-basics`, `motion-for-apps-and-sites`, `animejs-motion` or `motion-ui` |
| A 3D scene for the web, an intro | `scene-director`, `shot-timeline`, `threejs-film-scene`, `look-inspector`, `render-producer` |
| **A song or music** | `music-and-song-prompts` |
| Sound effects, a mix, a podcast | `sound-effects-and-mix`, `podcast-and-audio-stories` |
| Everything in one look | `one-look-for-a-whole-project` |
| **Ideas** | `idea-finder`, `app-website-and-game-ideas` |
| **A PDF, Word file, table or slides** | `pdf-files`, `word-files`, `spreadsheets`, `slides` |
| A CV, an invoice, a form | `cv-and-letters`, `invoices-forms-and-lists`, then `pdf-files` |
| A text, a post, a plan | `words-that-work`, `plan-anything` |
| Long files made short, facts checked | `long-files-to-short`, `look-it-up-and-check` |
| A website's look, or a look through an app | `frontend-design`, `mobile-native`, `break-ui`, `webapp-testing` |

Games: the repository `ghost-game-skills`. Apps, servers and databases: the repository `ghost-app-skills`.

## Rules

1. What the person asked for comes first, then their project's own rules, then these skills.
2. If the person names a skill, start with that one. Never invent a skill that isn't in `skills/INDEX.md`.
3. No tool for it? Then give the ready words, the plan or the text, and say what the person does with it.
4. Say in one short line which skills you use. Never show a made picture, voice or fact as real.

## Changing this repository

Every skill has the header `name` (its folder) and `description` (what it does and "Use when ..."). After a change:
`python3 check.py index`, then `python3 check.py`. Keep the licences of what was copied (see README).
