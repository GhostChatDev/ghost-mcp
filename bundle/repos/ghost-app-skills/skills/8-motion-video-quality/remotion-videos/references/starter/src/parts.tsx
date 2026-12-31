import type { CSSProperties, ReactNode } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { arrive, color, FONT } from "./look";

export const type = (size: number, more: CSSProperties = {}): CSSProperties => ({
  fontFamily: FONT, fontSize: size, fontWeight: 800, fontStretch: "80%", lineHeight: 0.98, letterSpacing: "-0.02em",
  whiteSpace: "nowrap", ...more,
});

/** A line that comes up from behind its own lower edge. `at` is the frame inside the scene. */
export const Line = ({ at, children, style }: { at: number; children: ReactNode; style?: CSSProperties }) => {
  const t = arrive(useCurrentFrame(), at, 16);
  return (
    <div style={{ overflow: "hidden", paddingBottom: "0.12em", marginBottom: "-0.06em", ...style }}>
      <div style={{ transform: `translateY(${(1 - t) * 115}%)` }}>{children}</div>
    </div>
  );
};

/** Water over the whole picture up to `level` (0 empty, 1 full), with a slow swell on top. */
export const Water = ({ level }: { level: number }) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  if (level <= 0) return null;
  const top = height - level * (height + 60);
  const wave = (x: number) => top + Math.sin(x / 150 + frame / 7) * 20 + Math.sin(x / 61 - frame / 5) * 7;
  const points = Array.from({ length: 28 }, (_, i) => `${(i * width) / 27},${wave((i * width) / 27)}`);
  return (
    <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
      <polygon points={`0,${height} ${points.join(" ")} ${width},${height}`} fill={color.water} />
    </svg>
  );
};

/** The watering can, drawn around its middle. `tilt` in degrees: 0 stands, 28 pours. */
export const Can = ({ tilt, size, body = color.ink }: { tilt: number; size: number; body?: string }) => (
  <svg width={size} height={size * 0.75} viewBox="0 0 400 300" style={{ overflow: "visible", transform: `rotate(${tilt}deg)` }}>
    <path d="M118 92 C 118 10, 262 10, 262 92" fill="none" stroke={body} strokeWidth="20" />
    <path d="M108 120 C 20 112, 20 236, 108 226" fill="none" stroke={body} strokeWidth="20" />
    <path d="M104 92 H 268 L 284 262 H 88 Z" fill={body} />
    <path d="M266 224 L 352 92 L 374 104 L 280 254 Z" fill={body} />
    <path d="M330 72 L 398 110 L 386 128 L 320 92 Z" fill={body} />
  </svg>
);
