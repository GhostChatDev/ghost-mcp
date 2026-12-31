import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { BEAT, type Recap } from "./data";
import { arrive, color, EDGE, fit, leave, pour, SAFE } from "./look";
import { Can, Line, type, Water } from "./parts";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const sum = (list: number[]) => list.reduce((a, b) => a + b, 0);
const page = { position: "absolute", left: EDGE, right: EDGE } as const;

/** The number first: it is the reason to go on watching. */
export const Title = ({ data }: { data: Recap }) => {
  const frame = useCurrentFrame();
  const { fps, width } = useVideoConfig();
  const tilt = spring({ frame: frame - 14, fps, config: { stiffness: 120, damping: 13, mass: 1 } }) * 28;
  const total = Math.round(sum(data.litres) * arrive(frame, -4, 40));
  const number = Math.min(620, Math.floor((width - 2 * EDGE) / (Math.max(3, String(sum(data.litres)).length) * 0.46)));
  const mouth = { x: width / 2 + 226, y: 1462 };       // where the water leaves the can
  return (
    <AbsoluteFill style={{ background: color.can, color: color.ink }}>
      <div style={{ ...page, top: SAFE.top }}>
        <Line at={-8}><div style={type(fit(data.garden, 116, width - 2 * EDGE))}>{data.garden}</div></Line>
        <Line at={-4}><div style={type(116)}>drank</div></Line>
        <div style={type(number, { fontVariantNumeric: "tabular-nums", letterSpacing: 0, lineHeight: 0.9, margin: "14px 0 18px -14px" })}>{total}</div>
        <Line at={8}><div style={type(116)}>litres in week {data.week}</div></Line>
      </div>
      {frame > 20 && Array.from({ length: 60 }, (_, i) => {
        const age = (frame - 20 - i) / fps;              // seconds since this drop left the can
        if (age < 0) return null;
        const side = ((i * 7) % 5) - 2;
        return <div key={i} style={{ position: "absolute", left: mouth.x + side * 13 + age * (90 + side * 34), top: mouth.y + side * 20 + 420 * age + 1500 * age * age,
          width: 18, height: 30 + age * 40, borderRadius: 14, background: color.water }} />;
      })}
      <div style={{ position: "absolute", left: width / 2 - 340, top: 1270, transform: `translateX(${(1 - arrive(frame, -6, 20)) * -900}px)` }}>
        <Can tilt={tilt} size={520} />
      </div>
      <Water level={pour(frame, 3 * BEAT + 2, 24)} />
    </AbsoluteFill>
  );
};

/** Seven beds. The earth gets dark as far as the water reached, and a dry day stays pale. */
export const Days = ({ data }: { data: Recap }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const most = Math.max(...data.litres, 1);
  const top = 420, step = (height - SAFE.bottom - top) / 7, start = BEAT;
  return (
    <AbsoluteFill style={{ background: color.dry, color: color.ink }}>
      <div style={{ ...page, top: SAFE.top }}><Line at={start - 6}><div style={type(116)}>Day by day</div></Line></div>
      {data.litres.map((litres, i) => {
        const at = start + i * (BEAT / 2);
        const full = 420 + (width - 420 - 230) * (litres / most), reach = full * arrive(frame, at, 26);
        const y = top + i * step, sprouts = litres ? Math.floor((full - 330) / 86) : 0; // as many as fit on the dark earth, for 9 litres and for 900
        return (
          <div key={i} style={{ position: "absolute", top: y, left: 0, right: 0, height: step - 14 }}>
            {litres > 0 && <div style={{ position: "absolute", inset: "0 auto 0 0", width: reach, background: color.wet, borderRadius: "0 80px 80px 0" }} />}
            {litres === 0 && <div style={{ position: "absolute", inset: 0, borderTop: `4px dashed ${color.wet}`, borderBottom: `4px dashed ${color.wet}`, opacity: 0.45 * arrive(frame, at, 10) }} />}
            <div style={{ ...type(76, { lineHeight: `${step - 14}px` }), position: "absolute", left: EDGE, color: litres ? color.white : color.wet, opacity: arrive(frame, at, 8) }}>{DAYS[i]}</div>
            {Array.from({ length: sprouts }, (_, n) => {
              const grow = spring({ frame: frame - at - 14 - n * 3, fps, config: { stiffness: 190, damping: 12, mass: 0.7 } });
              return <Sprout key={n} x={300 + n * 86} y={(step - 14) / 2 + 30} grow={grow} />;
            })}
            <div style={{ ...type(76, { lineHeight: `${step - 14}px`, fontVariantNumeric: "tabular-nums" }), position: "absolute", left: litres ? reach + 26 : 300, opacity: arrive(frame, at + 8, 10) }}>
              {litres ? Math.round(litres * arrive(frame, at, 26)) : "nobody came"}
            </div>
          </div>
        );
      })}
      <div style={{ position: "absolute", right: EDGE, bottom: 40 }}><Can tilt={0} size={320} /></div>
      <Water level={1 - pour(frame, 4, 24)} />
    </AbsoluteFill>
  );
};

const Sprout = ({ x, y, grow, size = 80, color: green = color.sprout }: { x: number; y: number; grow: number; size?: number; color?: string }) => (
  <svg width={size} height={size} viewBox="0 0 80 80" style={{ position: "absolute", left: x, top: y - size, transform: `scale(${Math.max(0, grow)})`, transformOrigin: "50% 100%" }}>
    <path d="M40 80 V 40" stroke={green} strokeWidth="8" />
    <path d="M40 46 C 38 18, 20 12, 4 14 C 6 36, 20 48, 40 46 Z" fill={green} />
    <path d="M40 38 C 42 12, 58 4, 76 6 C 74 28, 60 40, 40 38 Z" fill={green} />
  </svg>
);

/** The people. The one who came most often stands biggest. */
export const People = ({ data }: { data: Recap }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const open = pour(frame, 0, 20) * Math.hypot(width, height) * 1.05;   // grows out of the last bed
  const list = [...data.helpers].sort((a, b) => b.evenings - a.evenings);
  return (
    <AbsoluteFill style={{ background: color.leaf, color: color.white, clipPath: `circle(${open}px at 340px ${height - SAFE.bottom - 90}px)` }}>
      {[-60, 330, 720].map((x, i) => (                                       // picture only: no words where phones put their buttons
        <Sprout key={x} x={x} y={height + 30} size={420} color="#25834F" grow={spring({ frame: frame - 20 - i * 5, fps, config: { stiffness: 90, damping: 12, mass: 1 } })} />
      ))}
      <div style={{ ...page, top: SAFE.top }}>
        <Line at={12}><div style={type(116)}>Thanks to</div></Line>
        <div style={{ height: 60 }} />
        {list.map((person, i) => {
          const size = fit(person.name, i === 0 ? 330 : 190, width - 2 * EDGE), at = BEAT + i * BEAT;
          return (
            <div key={i} style={{ marginBottom: 44 }}>
              <Line at={at}><div style={type(size, { color: i === 0 ? color.can : color.white, marginLeft: size * -0.03 })}>{person.name}</div></Line>
              <Line at={at + 5}><div style={type(60, { fontWeight: 600, letterSpacing: 0, lineHeight: 1.15 })}>{person.evenings} {person.evenings === 1 ? "evening" : "evenings"}</div></Line>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/** One thing to do. It stands still for the last two seconds so that it can be read. */
export const End = ({ data }: { data: Recap }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const land = spring({ frame: frame - 16, fps, config: { stiffness: 170, damping: 19, mass: 1 } });
  return (
    <AbsoluteFill style={{ background: color.can, color: color.ink, transform: `translateY(${(1 - arrive(frame, 0, 20)) * height}px)` }}>
      <div style={{ ...page, top: SAFE.top }}>
        <Line at={8}><div style={type(fit(data.needsHelpOn, 250, width - 2 * EDGE))}>{data.needsHelpOn}</div></Line>
        <Line at={12}><div style={type(116)}>still needs</div></Line>
        <Line at={16}><div style={type(116)}>somebody.</div></Line>
      </div>
      <div style={{ position: "absolute", left: width / 2 - 300, top: 860, transform: `translateX(${interpolate(land, [0, 1], [-1100, 0])}px)` }}><Can tilt={0} size={560} /></div>
      <div style={{ ...page, bottom: SAFE.bottom }}>
        <Line at={26}><div style={type(76, { fontWeight: 600 })}>Take it in Beanrota</div></Line>
      </div>
    </AbsoluteFill>
  );
};
export const goesOut = (frame: number, length: number) => 1 - leave(frame, length - 10, 10); // for a sound or a picture that fades away
