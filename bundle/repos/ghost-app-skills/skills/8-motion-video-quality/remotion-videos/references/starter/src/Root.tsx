import { Composition } from "remotion";
import { example, FPS, plan, recapSchema } from "./data";
import { WeekRecap } from "./WeekRecap";

// Words with times, as a tool that writes down speech gives them. The space before a word belongs to it.
const said = [" Elm", " Row", " drank", " a", " lot", " this", " week."].map((text, i) => (
  { text, startMs: 200 + i * 340, endMs: 520 + i * 340, timestampMs: null, confidence: null }));

export const Root = () => (
  <>
    <Composition id="WeekRecap" component={WeekRecap} schema={recapSchema} defaultProps={example}
      fps={FPS} width={1080} height={1920} durationInFrames={300}
      // Remotion 4 only warns when data does not fit the schema and renders anyway. parse() stops it.
      calculateMetadata={({ props }) => ({ durationInFrames: plan(recapSchema.parse(props)).total })} />
    <Composition id="WithCaptions" component={WeekRecap} schema={recapSchema} defaultProps={{ ...example, captions: said }}
      fps={FPS} width={1080} height={1920} durationInFrames={90} />
  </>
);
