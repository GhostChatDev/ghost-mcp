// What the video needs to know, and how long it gets. No React in here, so the site and the tests can use it too.
import { z } from "zod";

export const recapSchema = z.object({
  garden: z.string().min(2).max(28),
  week: z.number().int().min(1).max(53),
  litres: z.array(z.number().int().min(0).max(999)).length(7), // Monday first
  helpers: z.array(z.object({ name: z.string().min(1).max(14), evenings: z.number().int().min(1).max(7) })).min(1).max(5),
  needsHelpOn: z.string().min(2).max(12),   // empty would leave "still needs somebody"
  voice: z.string().nullable(), // a file in public/, or null
  captions: z.array(z.object({
    text: z.string(), startMs: z.number(), endMs: z.number(),
    timestampMs: z.number().nullable(), confidence: z.number().nullable(),
  })),
});
export type Recap = z.infer<typeof recapSchema>;

export const FPS = 30;
export const BEAT = 18; // frames. 30 frames x 60 / 100 beats a minute: pictures and music change together.

/** Every scene's first frame and length. One place, so a longer list makes a longer video and nothing slips. */
export function plan(data: Recap) {
  const title = { from: 0, length: 5 * BEAT };
  const days = { from: 4 * BEAT, length: 9 * BEAT };
  const people = { from: 12 * BEAT, length: (4 + data.helpers.length) * BEAT };
  const end = { from: people.from + people.length - BEAT, length: 6 * BEAT };
  return { title, days, people, end, total: end.from + end.length };
}

export const example: Recap = {
  garden: "Elm Row Garden", week: 24, litres: [84, 60, 96, 0, 72, 120, 54],
  helpers: [{ name: "Ines", evenings: 4 }, { name: "Tomasz", evenings: 2 }, { name: "Bea", evenings: 1 }],
  needsHelpOn: "Thursday", voice: null, captions: [],
};
