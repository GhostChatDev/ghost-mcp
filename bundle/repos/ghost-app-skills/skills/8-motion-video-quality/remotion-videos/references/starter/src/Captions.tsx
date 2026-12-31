// Spoken words on the picture, one short page at a time, the word that is being said in a second color.
import { type Caption, createTikTokStyleCaptions } from "@remotion/captions";
import { useMemo } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { color, EDGE } from "./look";
import { type } from "./parts";

export const Captions = ({ captions }: { captions: Caption[] }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const { pages } = useMemo(() => createTikTokStyleCaptions({ captions, combineTokensWithinMilliseconds: 1100 }), [captions]);
  const ms = (frame / fps) * 1000;
  const page = pages.find((p) => ms >= p.startMs && ms < p.startMs + p.durationMs);
  if (!page) return null;
  return (
    <div style={{ position: "absolute", left: EDGE, right: EDGE, bottom: 360, display: "flex", justifyContent: "center" }}>
      <div style={{ ...type(72, { whiteSpace: "pre-wrap", lineHeight: 1.1, letterSpacing: 0, textAlign: "center" }), background: color.white, color: color.ink, padding: "20px 34px 26px", borderRadius: 22 }}>
        {page.tokens.map((word) => (
          <span key={word.fromMs} style={{ color: ms >= word.fromMs && ms < word.toMs ? color.water : color.ink }}>{word.text}</span>
        ))}
      </div>
    </div>
  );
};
