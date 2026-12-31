# Readable on light, middle and dark places

## The rules
1. Every shape has its own dark line, darker than its darkest tone. Pale elements (wind, light) live by it.
2. Effects take 28% of the place's light: colour = mix(colour lit by the place, colour, 0.72). Night stays night,
   effects do not turn muddy.
3. In a dark place the dark line becomes a pale rim (tone 2). Without this, five of six failed the outline
   measure on the dark place in the example (0.21 to 0.56 of the outline stood out; with it 0.98 to 1.00).
4. No additive blending over the fight. Many added glows make one yellow cloud that hides both fighters.
   Where glow is used, compress it: b / (1 + 2.6 x max(peak - .22, 0)).
5. One short light per hit, a new one of the same colour nearby only refreshes it, at most 4. Faint by day.
6. Big forms follow the same light as everything else.

## Weak points met and how each was mended
| Weak point | Mend | Seen in the example |
|---|---|---|
| One shape in six colours | six builders, one per row | black shapes share at most 45% |
| Soft fire trail reads as smoke | hard tone steps, flames that point up | yes |
| Bright light covers the foe | narrow arc, stars outside, no added glow | covers about 5% of the foe |
| Wind lost on a bright sky | pale core on a wider dark green line | edge 0.74 on the light place |
| Earth lost on brown ground | near-black line, light top faces | edge 0.93 on the brown place |
| Earth looked like beads on a wire | lay each rock over the end of the last | by eye |
| Earth "blade" that was still a crystal | own rod and rock weapon | by eye |

## The test picture
Six panels side by side: same pose, same moment, close up (hero over half the panel). Rows: light place, middle
busy place, dark place with one small lamp; then black shapes. A second copy in grey.
Pass by code: see SKILL.md. Pass by eye: someone who did not make it names all six from the grey copy.
The code measures brightness only. A red trail on green of the same brightness would fail though the eye sees it;
a shape can pass and still be ugly. Look.
