"use client"; // Next.js: the Player only works in the browser
import { Player } from "@remotion/player";
import { FPS, plan, type Recap } from "./data";
import { WeekRecap } from "./WeekRecap";

/** The same video live in a page. Nothing is rendered to a file, the data can change while it plays. */
export function RecapPlayer({ data }: { data: Recap }) {
  return (
    <Player component={WeekRecap} inputProps={data} durationInFrames={plan(data).total} fps={FPS}
      compositionWidth={1080} compositionHeight={1920} controls acknowledgeRemotionLicense initialFrame={48}
      style={{ width: "100%", maxWidth: 360, aspectRatio: "9 / 16" }} />
  );
}
