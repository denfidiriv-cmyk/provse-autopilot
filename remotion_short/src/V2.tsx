// V2: новий формат шортсів (грудень 2026).
// Головне: увесь ролик на справжніх кадрах (сток-відео й фото), суцільні субтитри слово за словом
// новими шрифтами, цифри як накладки поверх кадру, а не окремі картки.
// look "vox": друкований знімок на столі, маркер-обведення, папір і плівка.
// look "punch": кадр на весь екран, різкі наїзди на склейках і ключових словах, великі цифри.
import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export type V2Stat = { big: string; label?: string; color?: string };
export type V2Scene = {
  start: number;
  end: number;
  src: string; // media/<name>/file (jpg/png або mp4)
  video?: boolean;
  from?: number; // з якої секунди кліпу брати
  move?: "in" | "out" | "left" | "right";
  focus?: [number, number]; // куди наїжджає камера, 0..1
  stat?: V2Stat;
  mark?: [number, number, number]; // vox: обвести маркером x,y,r (у пікселях кадру 1080x1920)
};
export type V2Word = { text: string; start: number; end: number };
export type V2Props = {
  audio: string;
  duration: number;
  look: "vox" | "punch";
  accent: string;
  keywords: string[];
  words: V2Word[];
  scenes: V2Scene[];
  hits?: number[]; // секунди ключових слів: наїзд камери (punch)
  outro: { start: number; top: string; acc: string };
};

const W = 1080;
const H = 1920;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const norm = (s: string) => s.toLowerCase().replace(/[.,!?:;«»"()]/g, "");

const ff = (fam: string, file: string, w: number, sub: string, range: string) =>
  `@font-face{font-family:'${fam}';font-weight:${w};src:url(${staticFile(`fonts/v2/${file}-${sub}-${w}-normal.woff2`)}) format('woff2');unicode-range:${range};}`;
const CYR = "U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116";
const LAT = "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD,U+20B4";
export const v2fonts = [
  ["Mont", "montserrat", 900],
  ["Mont", "montserrat", 800],
  ["Unb", "unbounded", 800],
  ["Unb", "unbounded", 600],
  ["Rub", "rubik", 900],
  ["Man", "manrope", 800],
  ["Play", "playfair-display", 900],
]
  .map(([fam, file, w]) => ff(fam as string, file as string, w as number, "cyrillic", CYR) + ff(fam as string, file as string, w as number, "latin", LAT))
  .join("\n");

// ---- кадр: відео або фото з рухом камери ---------------------------------
const Shot: React.FC<{ s: V2Scene; dur: number; punchIn: number; hitScale: number; blur?: number; extra?: React.CSSProperties }> = ({
  s, dur, punchIn, hitScale, blur = 0, extra,
}) => {
  const f = useCurrentFrame();
  const t = interpolate(f, [0, dur], [0, 1], clamp);
  const mv = s.move ?? "in";
  const base = mv === "out" ? interpolate(t, [0, 1], [1.22, 1.06]) : mv === "in" ? interpolate(t, [0, 1], [1.06, 1.2]) : 1.16;
  const dx = mv === "left" ? interpolate(t, [0, 1], [50, -50]) : mv === "right" ? interpolate(t, [0, 1], [-50, 50]) : 0;
  const [fx, fy] = s.focus ?? [0.5, 0.45];
  const style: React.CSSProperties = {
    width: W, height: H, objectFit: "cover",
    transform: `translateX(${dx}px) scale(${base * punchIn * hitScale})`,
    transformOrigin: `${fx * 100}% ${fy * 100}%`,
    filter: `blur(${blur}px) contrast(1.08) saturate(1.1)`,
    ...extra,
  };
  return s.video ? (
    <OffthreadVideo src={staticFile(s.src)} startFrom={Math.round((s.from ?? 0) * 30)} muted style={style} />
  ) : (
    <Img src={staticFile(s.src)} style={style} />
  );
};

const Grain: React.FC<{ seed: number; o?: number }> = ({ seed, o = 0.08 }) => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <svg width={W} height={H} style={{ position: "absolute", opacity: o, mixBlendMode: "overlay" }}>
      <filter id={`v2g${seed}`}>
        <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={seed} />
      </filter>
      <rect width={W} height={H} filter={`url(#v2g${seed})`} />
    </svg>
  </AbsoluteFill>
);

// ---- цифра-накладка -----------------------------------------------------------
const countable = (s: string) => /^[+-]?\d[\d ]*$/.test(s.trim());
const useCount = (big: string, f: number) => {
  if (!countable(big)) return big;
  const target = parseInt(big.replace(/[^\d]/g, ""), 10);
  const v = Math.round(target * interpolate(f, [0, 18], [0, 1], { ...clamp, easing: (x) => 1 - Math.pow(1 - x, 3) }));
  return (big.trim().startsWith("+") ? "+" : "") + (target >= 10000 ? v.toLocaleString("uk-UA").replace(/\s/g, " ") : String(v));
};

const StatPunch: React.FC<{ st: V2Stat; accent: string; first: boolean }> = ({ st, accent, first }) => {
  const f0 = useCurrentFrame();
  const f = first ? f0 + 25 : f0;
  const { fps } = useVideoConfig();
  const p = spring({ frame: f, fps, config: { damping: 9, stiffness: 180, mass: 0.7 } });
  const pl = spring({ frame: f - 6, fps, config: { damping: 14, stiffness: 160 } });
  const big = useCount(st.big, f);
  const size = Math.min(220, Math.floor(840 / Math.max(2.4, st.big.length * 0.8)));
  return (
    <div style={{ position: "absolute", top: 380, left: 0, width: W - 120, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div
        style={{
          fontFamily: "Unb, Mont, sans-serif", fontWeight: 800, fontSize: size, lineHeight: 1, color: st.color ?? accent, whiteSpace: "nowrap",
          WebkitTextStroke: "14px #000", paintOrder: "stroke fill", textShadow: "0 16px 40px rgba(0,0,0,.6)",
          transform: `scale(${interpolate(p, [0, 1], [2.2, 1])}) rotate(${interpolate(p, [0, 1], [-8, -2])}deg)`,
          opacity: interpolate(p, [0, 0.25], [0, 1], clamp),
        }}
      >
        {big}
      </div>
      {st.label ? (
        <div
          style={{
            marginTop: 26, fontFamily: "Mont", fontWeight: 900, fontSize: 52, color: "#000", background: "#fff", padding: "8px 22px",
            textTransform: "uppercase", transform: `translateY(${interpolate(pl, [0, 1], [50, 0])}px) rotate(-2deg)`, opacity: pl,
            maxWidth: 820, textAlign: "center", lineHeight: 1.1,
          }}
        >
          {st.label}
        </div>
      ) : null}
    </div>
  );
};

const StatVox: React.FC<{ st: V2Stat; accent: string; first: boolean; idx: number }> = ({ st, accent, first, idx }) => {
  const f0 = useCurrentFrame();
  const f = first ? f0 + 25 : f0;
  const { fps } = useVideoConfig();
  const p = spring({ frame: f - 3, fps, config: { damping: 13, stiffness: 140 } });
  const big = useCount(st.big, f);
  const size = Math.min(180, Math.floor(700 / Math.max(2.6, st.big.length * 0.74)));
  const rot = idx % 2 ? 2.5 : -2.5;
  return (
    <div
      style={{
        position: "absolute", top: 300, left: 140, width: 800, padding: "34px 40px 30px", background: "#f6f0e1",
        boxShadow: "0 30px 60px rgba(0,0,0,.45)", transform: `translateY(${interpolate(p, [0, 1], [-500, 0])}px) rotate(${rot}deg)`,
        textAlign: "center",
      }}
    >
      <div style={{ position: "absolute", top: -22, left: 330, width: 140, height: 44, background: "rgba(255,226,140,.8)", transform: "rotate(-4deg)" }} />
      <div style={{ fontFamily: "Play, Mont, sans-serif", fontWeight: 900, fontSize: size, color: "#16130f", lineHeight: 1, whiteSpace: "nowrap" }}>{big}</div>
      <div style={{ height: 10, margin: "10px auto 14px", width: `${interpolate(f, [8, 22], [0, 70], clamp)}%`, background: st.color ?? accent }} />
      {st.label ? <div style={{ fontFamily: "Man", fontWeight: 800, fontSize: 44, color: "#16130f", lineHeight: 1.15 }}>{st.label}</div> : null}
    </div>
  );
};

// маркер, що обводить деталь на знімку
const Marker: React.FC<{ m: [number, number, number]; accent: string }> = ({ m, accent }) => {
  const f = useCurrentFrame();
  const [x, y, r] = m;
  const len = 2 * Math.PI * r * 1.1;
  const d = interpolate(f, [8, 26], [len, 0], clamp);
  return (
    <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0 }}>
      <ellipse cx={x} cy={y} rx={r * 1.1} ry={r * 0.8} fill="none" stroke={accent} strokeWidth={12} strokeLinecap="round"
        strokeDasharray={len} strokeDashoffset={d} transform={`rotate(-8 ${x} ${y})`} style={{ filter: "drop-shadow(0 4px 6px rgba(0,0,0,.5))" }} />
    </svg>
  );
};

// ---- сцени двох стилів ---------------------------------------------------------
const PunchScene: React.FC<{ s: V2Scene; dur: number; idx: number; first: boolean; accent: string; hits: number[] }> = ({ s, dur, idx, first, accent, hits }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const punchIn = first ? 1 : interpolate(spring({ frame: f, fps, config: { damping: 16, stiffness: 220 } }), [0, 1], [1.3, 1]);
  // короткий наїзд на кожному ключовому слові всередині сцени
  let hitScale = 1;
  for (const h of hits) {
    const hf = Math.round((h - s.start) * fps);
    if (hf > 2 && hf < dur) {
      // різкий поштовх +9% і відкат до +4%, що лишається до кінця сцени
      hitScale *= 1 + interpolate(f - hf, [0, 3, 14], [0, 0.09, 0.04], clamp);
    }
  }
  const flash = first ? 0 : interpolate(f, [0, 3], [0.85, 0], clamp);
  const whip = first ? 0 : interpolate(f, [0, 5], [18, 0], clamp);
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      <Shot s={s} dur={dur} punchIn={punchIn} hitScale={hitScale} blur={whip} />
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.25) 0%, rgba(0,0,0,0) 30%, rgba(0,0,0,.05) 55%, rgba(0,0,0,.55) 100%)" }} />
      {s.stat ? <AbsoluteFill style={{ background: "rgba(0,0,0,.28)" }} /> : null}
      {s.stat ? <StatPunch st={s.stat} accent={accent} first={first} /> : null}
      <Grain seed={idx + 5} o={0.06} />
      <AbsoluteFill style={{ background: "#fff", opacity: flash }} />
    </AbsoluteFill>
  );
};

const VoxScene: React.FC<{ s: V2Scene; dur: number; idx: number; first: boolean; accent: string }> = ({ s, dur, idx, first, accent }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pin = first ? 1 : spring({ frame: f, fps, config: { damping: 15, stiffness: 120 } });
  const rot = (idx % 2 ? 1.6 : -1.4) * interpolate(pin, [0, 1], [3, 1]);
  const slide = interpolate(pin, [0, 1], [idx % 2 ? 1200 : -1200, 0]);
  const fullBleed = !!s.video;
  return (
    <AbsoluteFill style={{ background: "#1b1712", overflow: "hidden" }}>
      {/* розмита копія як фон, «стіл» */}
      <Shot s={s} dur={dur} punchIn={1.15} hitScale={1} blur={fullBleed ? 0 : 28} extra={{ filter: fullBleed ? "contrast(1.05) saturate(.9) sepia(.12)" : "blur(28px) brightness(.45) saturate(.7)" }} />
      {fullBleed ? (
        <AbsoluteFill style={{ boxShadow: "inset 0 0 0 28px #f6f0e1, inset 0 0 120px 40px rgba(0,0,0,.55)" }} />
      ) : (
        <div
          style={{
            position: "absolute", left: 60, top: 260, width: 960, height: 1240, background: "#f6f0e1", padding: 22,
            boxShadow: "0 40px 80px rgba(0,0,0,.6)", transform: `translateX(${slide}px) rotate(${rot}deg)`, overflow: "hidden",
          }}
        >
          <div style={{ width: 916, height: 1196, overflow: "hidden", position: "relative" }}>
            <div style={{ position: "absolute", left: -82, top: -362 }}>
              <Shot s={s} dur={dur} punchIn={1} hitScale={1} />
            </div>
          </div>
        </div>
      )}
      {s.mark ? <Marker m={s.mark} accent={accent} /> : null}
      {s.stat ? <StatVox st={s.stat} accent={accent} first={first} idx={idx} /> : null}
      <Grain seed={idx + 21} o={0.12} />
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,.45) 100%)" }} />
    </AbsoluteFill>
  );
};

// ---- суцільні субтитри ---------------------------------------------------------
type Page = { words: V2Word[]; start: number; end: number };
const pagesOf = (ws: V2Word[]): Page[] => {
  const out: Page[] = [];
  let cur: V2Word[] = [];
  const flush = () => {
    if (cur.length) out.push({ words: cur, start: cur[0].start, end: cur[cur.length - 1].end });
    cur = [];
  };
  for (const w of ws) {
    const chars = cur.reduce((a, x) => a + x.text.length, 0);
    if (cur.length && (w.start - cur[cur.length - 1].end > 0.3 || cur.length >= 3 || chars + w.text.length > 18)) flush();
    cur.push(w);
    if (/[.,!?:;]$/.test(w.text)) flush();
  }
  flush();
  for (let i = 0; i < out.length - 1; i++) out[i].end = Math.min(out[i].end + 0.25, out[i + 1].start);
  return out;
};

const Captions: React.FC<{ pages: Page[]; look: V2Props["look"]; accent: string; kw: Set<string> }> = ({ pages, look, accent, kw }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const page = pages.find((p) => t >= p.start - 0.04 && t < p.end);
  if (!page) return null;
  const punch = look === "punch";
  return (
    <div style={{ position: "absolute", top: 1150, left: 70, width: W - 190, display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "6px 20px" }}>
      {page.words.map((w, i) => {
        if (t < w.start - 0.03) return <span key={i} style={{ visibility: "hidden", fontFamily: "Mont", fontWeight: 900, fontSize: 96 }}>{w.text}</span>;
        const p = spring({ frame: f - Math.round(w.start * fps), fps, config: { damping: 11, stiffness: 240, mass: 0.5 } });
        const active = t >= w.start && t < w.end + 0.05;
        const key = kw.has(norm(w.text));
        const txt = w.text.replace(/[,:;.]$/, "");
        if (punch) {
          return (
            <span
              key={i}
              style={{
                fontFamily: "Mont", fontWeight: 900, fontSize: 96, lineHeight: 1.08, textTransform: "uppercase",
                color: active ? "#000" : key ? accent : "#fff",
                background: active ? (key ? accent : "#ffe14d") : "transparent",
                padding: "0 14px", borderRadius: 14,
                WebkitTextStroke: active ? "0px" : "12px #000", paintOrder: "stroke fill",
                textShadow: active ? "none" : "0 8px 22px rgba(0,0,0,.55)",
                transform: `scale(${interpolate(p, [0, 1], [0.4, 1]) * (active ? 1.08 : 1)}) rotate(${active ? (i % 2 ? 2 : -2) : 0}deg)`,
                opacity: interpolate(p, [0, 0.25], [0, 1], clamp),
              }}
            >
              {txt}
            </span>
          );
        }
        return (
          <span
            key={i}
            style={{
              fontFamily: "Man, Mont, sans-serif", fontWeight: 800, fontSize: 94, lineHeight: 1.12, color: key ? "#fff" : "#fff",
              padding: "0 10px",
              backgroundImage: key || active ? `linear-gradient(transparent 58%, ${key ? accent : "rgba(255,255,255,.28)"} 58%, ${key ? accent : "rgba(255,255,255,.28)"} 92%, transparent 92%)` : undefined,
              WebkitTextStroke: "13px #16130f", paintOrder: "stroke fill",
              textShadow: "0 6px 18px rgba(0,0,0,.6)", textTransform: key ? "uppercase" : "none",
              transform: `translateY(${interpolate(p, [0, 1], [24, 0])}px)`,
              opacity: interpolate(p, [0, 0.35], [0, 1], clamp),
            }}
          >
            {txt}
          </span>
        );
      })}
    </div>
  );
};

// ---- фінал -------------------------------------------------------------------
const Outro: React.FC<{ o: V2Props["outro"]; accent: string; look: V2Props["look"]; s: V2Scene; dur: number }> = ({ o, accent, look, s, dur }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: f - 4, fps, config: { damping: 10, stiffness: 160 } });
  const vox = look === "vox";
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      <Shot s={s} dur={dur} punchIn={1.1} hitScale={1} extra={{ filter: "blur(22px) brightness(.38) saturate(.8)" }} />
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "flex-start", paddingTop: 620 }}>
        <div style={{ fontFamily: vox ? "Play" : "Mont", fontWeight: 900, fontSize: 96, color: "#fff", opacity: interpolate(f, [0, 6], [0, 1], clamp) }}>{o.top}</div>
        <div
          style={{
            marginTop: 14, fontFamily: vox ? "Play" : "Unb", fontWeight: vox ? 900 : 800, fontSize: Math.min(150, Math.floor(960 / (o.acc.length * 0.8))),
            color: vox ? "#16130f" : "#000", background: accent, padding: "10px 34px", textTransform: "uppercase",
            transform: `scale(${interpolate(p, [0, 1], [0.3, 1])}) rotate(-3deg)`, opacity: p,
          }}
        >
          {o.acc}
        </div>
      </AbsoluteFill>
      <Grain seed={99} o={vox ? 0.12 : 0.06} />
    </AbsoluteFill>
  );
};

export const ShortV2: React.FC<V2Props> = (props) => {
  const { fps } = useVideoConfig();
  const fr = (x: number) => Math.round(x * fps);
  const total = fr(props.duration);
  const loopFrames = 10;
  const kw = new Set(props.keywords.map(norm));
  const pages = pagesOf(props.words.filter((w) => w.start < props.outro.start - 0.05));
  const render = (s: V2Scene, i: number, dur: number, first: boolean) =>
    props.look === "vox" ? (
      <VoxScene s={s} dur={dur} idx={i} first={first} accent={props.accent} />
    ) : (
      <PunchScene s={s} dur={dur} idx={i} first={first} accent={props.accent} hits={props.hits ?? []} />
    );
  const last = props.scenes[props.scenes.length - 1];
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <style>{v2fonts}</style>
      {props.scenes.map((s, i) => {
        const from = fr(s.start);
        const dur = Math.max(1, fr(s.end) - from);
        return (
          <Sequence key={i} from={from} durationInFrames={dur}>
            {render(s, i, dur, i === 0)}
          </Sequence>
        );
      })}
      <Sequence from={fr(props.outro.start)} durationInFrames={total - loopFrames - fr(props.outro.start)}>
        <Outro o={props.outro} accent={props.accent} look={props.look} s={last} dur={total - fr(props.outro.start)} />
      </Sequence>
      <Sequence from={total - loopFrames} durationInFrames={loopFrames}>
        {render(props.scenes[0], 0, loopFrames, true)}
      </Sequence>
      <Captions pages={pages} look={props.look} accent={props.accent} kw={kw} />
      <Audio src={staticFile(props.audio)} />
    </AbsoluteFill>
  );
};
