// Colors, type and the few movements that every scene shares.
import { loadFont } from "@remotion/fonts";
import file from "@fontsource-variable/bricolage-grotesque/files/bricolage-grotesque-latin-standard-normal.woff2";
import more from "@fontsource-variable/bricolage-grotesque/files/bricolage-grotesque-latin-ext-standard-normal.woff2";
import { Easing, interpolate } from "remotion";

export const FONT = "Recap Grotesque";
// The render waits until both are there. "more" has the letters of Łukasz and Ayşe. Names in Greek, Cyrillic or Arabic letters need another font.
for (const url of [more, file]) loadFont({ family: FONT, url, format: "woff2", weight: "200 800", stretch: "75% 100%" });

export const color = { can: "#F6C22F", dry: "#D8AE7C", wet: "#3D271B", water: "#1C63C9", leaf: "#1B6B42", sprout: "#7CC36A", ink: "#21140D", white: "#FFFDF8" };

export const EDGE = 84;                             // px free left and right
export const SAFE = { top: 220, bottom: 340 };      // px that phone apps cover with their own buttons

const both = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
/** 0 to 1 between two frames, fast first and soft at the end. */
export const arrive = (frame: number, from: number, length: number) =>
  interpolate(frame, [from, from + length], [0, 1], { ...both, easing: Easing.bezier(0.16, 1, 0.3, 1) });
/** 0 to 1 between two frames, slow first: for things that leave. */
export const leave = (frame: number, from: number, length: number) =>
  interpolate(frame, [from, from + length], [0, 1], { ...both, easing: Easing.bezier(0.7, 0, 0.84, 0) });
/** 0 to 1 between two frames, for things that pour or fill. */
export const pour = (frame: number, from: number, length: number) =>
  interpolate(frame, [from, from + length], [0, 1], { ...both, easing: Easing.inOut(Easing.cubic) });

/** The biggest letters that still fit one line. At width 80% a letter of this font takes about 0.38 of its size; counted here with some air. Another font: other numbers. */
const wide = (letter: string) => /[WM@]/.test(letter) ? 0.74 : /[A-Zmw]/.test(letter) ? 0.58 : 0.46;
export const fit = (words: string, biggest: number, room: number) => Math.min(biggest, Math.floor(room / [...words].reduce((sum, letter) => sum + wide(letter), 0)));
