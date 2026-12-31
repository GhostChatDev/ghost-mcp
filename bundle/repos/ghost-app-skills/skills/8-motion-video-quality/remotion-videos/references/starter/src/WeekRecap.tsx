import { Audio } from "@remotion/media";
import { AbsoluteFill, Sequence, staticFile } from "remotion";
import { Captions } from "./Captions";
import { BEAT, plan, type Recap } from "./data";
import { Days, End, goesOut, People, Title } from "./scenes";

export const WeekRecap = (data: Recap) => {
  const { title, days, people, end, total } = plan(data);
  return (
    <AbsoluteFill style={{ background: "#21140D" }}>
      <Sequence name="Title" from={title.from} durationInFrames={title.length}><Title data={data} /></Sequence>
      <Sequence name="Days" from={days.from} durationInFrames={days.length}><Days data={data} /></Sequence>
      <Sequence name="People" from={people.from} durationInFrames={people.length}><People data={data} /></Sequence>
      <Sequence name="End" from={end.from} durationInFrames={end.length}><End data={data} /></Sequence>

      <Audio src={staticFile("music.wav")} loop loopVolumeCurveBehavior="extend" volume={(f) => (data.voice ? 0.25 : 1) * goesOut(f, total)} />
      {data.litres.map((litres, i) => (                          // a drop for every bed that got water, higher when it got more
        <Sequence key={i} name={`Drop ${i + 1}`} from={days.from + BEAT + i * (BEAT / 2)} durationInFrames={BEAT}>
          {litres > 0 && <Audio src={staticFile(litres > 80 ? "drop-high.wav" : "drop-low.wav")} volume={0.45} />}
        </Sequence>
      ))}
      <Sequence name="Can stops" from={end.from + 24} durationInFrames={BEAT}><Audio src={staticFile("thud.wav")} volume={0.45} /></Sequence>
      {data.voice && <Audio src={staticFile(data.voice)} />}
      <Captions captions={data.captions} />
    </AbsoluteFill>
  );
};
