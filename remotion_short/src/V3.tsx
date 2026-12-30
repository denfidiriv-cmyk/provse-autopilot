// V3 «Документальний монтаж»: кадр завжди на весь екран, м'який рух камери, переходи внахлест,
// фразові субтитри з підсвіченим поточним словом, великі цифри без наліпок. Оформлення своє для кожного каналу.
import React from "react";
import {
  AbsoluteFill, Audio, Easing, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";
import { v2fonts } from "./V2";
import { Balls, FestiveLayer, GOLD, Ribbon, candy } from "./Festive";

export type V3Stat = { big: string; label?: string };
export type V3Scene = {
  start: number; end: number; src: string; video?: boolean;
  move?: "in" | "out" | "left" | "right"; focus?: [number, number]; stat?: V3Stat; cut?: "cut" | "wipe" | "push" | "fade";
};
export type V3Word = { text: string; start: number; end: number; brk?: boolean }; // brk: з цього слова нова фраза
export type V3Props = {
  audio: string; duration: number; theme: string; keywords: string[]; words: V3Word[]; scenes: V3Scene[];
  outro: { start: number; top: string; acc: string };
  festive?: boolean; // святковий шар: сніг, гірлянда, стрічки
};

type Theme = {
  accent: string; ink: string; num: string; numW: number; cap: string; capW: number; capSize: number; upper: boolean;
  grade: string; tint: string; mode: "color" | "box" | "line"; k: number; statAlign: "left" | "center"; fest?: boolean;
};
const T: Record<string, Theme> = {
  dim: { accent: "#ffb547", ink: "#1a1206", num: "Rub", numW: 900, cap: "Rub", capW: 900, capSize: 80, upper: false,
    grade: "contrast(1.06) saturate(1.08) brightness(1.05)", tint: "rgba(60,28,0,.16)", mode: "color", k: 0.6, statAlign: "left" },
  polityka: { accent: "#e5484d", ink: "#ffffff", num: "Play", numW: 900, cap: "Man", capW: 800, capSize: 78, upper: false,
    grade: "contrast(1.1) saturate(.78) brightness(1.01)", tint: "rgba(8,18,40,.2)", mode: "line", k: 0.62, statAlign: "left" },
  svit: { accent: "#5cc8ff", ink: "#04131d", num: "Unb", numW: 800, cap: "Man", capW: 800, capSize: 78, upper: false,
    grade: "contrast(1.08) saturate(.95) brightness(1.04)", tint: "rgba(0,24,48,.18)", mode: "color", k: 0.8, statAlign: "left" },
  sport: { accent: "#d4ff3a", ink: "#0d1400", num: "Mont", numW: 900, cap: "Mont", capW: 900, capSize: 78, upper: true,
    grade: "contrast(1.12) saturate(1.18) brightness(1.03)", tint: "rgba(0,20,10,.12)", mode: "box", k: 0.7, statAlign: "left" },
  ekonomika: { accent: "#4be3a0", ink: "#03160d", num: "Mont", numW: 800, cap: "Man", capW: 800, capSize: 78, upper: false,
    grade: "contrast(1.08) saturate(.9) brightness(1.03)", tint: "rgba(0,28,22,.18)", mode: "line", k: 0.68, statAlign: "left" },
  avto: { accent: "#ff7a2f", ink: "#170800", num: "Unb", numW: 800, cap: "Mont", capW: 800, capSize: 76, upper: false,
    grade: "contrast(1.12) saturate(.92) brightness(1.01)", tint: "rgba(10,10,20,.16)", mode: "box", k: 0.8, statAlign: "left" },
  yizha: { accent: "#ffd84d", ink: "#1a1200", num: "Play", numW: 900, cap: "Rub", capW: 900, capSize: 80, upper: false,
    grade: "contrast(1.05) saturate(1.16) brightness(1.07)", tint: "rgba(60,20,0,.08)", mode: "color", k: 0.62, statAlign: "left" },
};
const W = 1080, H = 1920, X = 84, OVER = 12;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const outE = Easing.bezier(0.22, 1, 0.36, 1);
const inOut = Easing.bezier(0.65, 0, 0.35, 1);
const norm = (s: string) => s.toLowerCase().replace(/[.,!?:;«»"()]/g, "");

const Shot: React.FC<{ s: V3Scene; dur: number; th: Theme; first: boolean; dim?: number }> = ({ s, dur, th, first, dim = 0 }) => {
  const f = useCurrentFrame();
  const t = interpolate(f, [0, dur + OVER], [0, 1], clamp);
  const mv = s.move ?? "in";
  // короткий «докат» на початку сцени, далі повільний рівномірний рух
  const settle = first ? 0 : interpolate(f, [0, 16], [0.05, 0], { ...clamp, easing: outE });
  const amp = s.video ? 0.05 : 0.11;
  const sc = (mv === "out" ? 1.02 + amp * (1 - t) : mv === "in" ? 1.02 + amp * t : 1.09) + settle;
  const dx = mv === "left" ? 40 - 80 * t : mv === "right" ? -40 + 80 * t : 0;
  const [fx, fy] = s.focus ?? [0.5, 0.5];
  const style: React.CSSProperties = {
    width: W, height: H, objectFit: "cover", objectPosition: `${fx * 100}% ${fy * 100}%`,
    transform: `translateX(${dx}px) scale(${sc})`, filter: th.grade,
  };
  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      {s.video ? <OffthreadVideo src={staticFile(s.src)} muted style={style} /> : <Img src={staticFile(s.src)} style={style} />}
      <AbsoluteFill style={{ background: th.tint }} />
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,.34) 0%, rgba(0,0,0,.08) 34%, rgba(0,0,0,.04) 50%, rgba(0,0,0,.46) 72%, rgba(0,0,0,.5) 100%)" }} />
      {dim ? <AbsoluteFill style={{ background: `rgba(0,0,0,${dim})` }} /> : null}
    </AbsoluteFill>
  );
};

// лічильник лише для сум і відсотків: дати й рахунок не «прокручуємо»
const numeric = (s: string) => /^[^\d]*\d[\d ]*\s?[₴€$%]$/.test(s.trim());
const Stat: React.FC<{ st: V3Stat; th: Theme; first: boolean; dur: number; still?: boolean }> = ({ st, th, first, dur, still }) => {
  const f0 = useCurrentFrame();
  const f = still ? 200 : first ? f0 + 14 : f0 - 3;
  const p = interpolate(f, [0, 16], [0, 1], { ...clamp, easing: outE });
  const pl = interpolate(f, [7, 22], [0, 1], { ...clamp, easing: outE });
  const ln = interpolate(f, [2, 20], [0, 1], { ...clamp, easing: outE });
  const off = still ? 1 : interpolate(f0, [dur - 7, dur], [1, 0], clamp);
  let big = st.big;
  if (!first && !still && numeric(big) && /\d{2,}/.test(big)) {
    const digits = big.match(/\d[\d ]*\d/)![0];
    const n = parseInt(digits.replace(/ /g, ""), 10);
    const v = Math.round(n * interpolate(f, [0, 20], [0.55, 1], { ...clamp, easing: outE }));
    big = big.replace(digits, n < 10000 ? String(v) : String(v).replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0"));
  }
  const size = Math.min(230, Math.floor(860 / Math.max(3, st.big.length * th.k)));
  return (
    <>
    <AbsoluteFill style={{ opacity: off * (still || first ? 1 : p), background: "radial-gradient(ellipse 900px 520px at 34% 23%, rgba(0,0,0,.5) 0%, rgba(0,0,0,.3) 50%, rgba(0,0,0,0) 100%)" }} />
    <div style={{ position: "absolute", left: X, top: 300, width: W - X - 130, opacity: off }}>
      <div style={{ width: 120 * ln, height: th.fest ? 16 : 12, borderRadius: th.fest ? 8 : 0, background: th.fest ? candy : th.accent, marginBottom: 26 }} />
      <div style={{ overflow: "hidden", paddingBottom: 14, marginBottom: -4 }}>
        <div style={{ fontFamily: `${th.num}, Mont, sans-serif`, fontWeight: th.numW, fontSize: size, lineHeight: 1.06, color: "#fff", whiteSpace: "nowrap",
          letterSpacing: "-0.02em", fontVariantNumeric: "lining-nums tabular-nums", textShadow: "0 6px 40px rgba(0,0,0,.45)", transform: `translateY(${(1 - p) * 110}%)` }}>{big}</div>
      </div>
      {st.label ? (
        <div style={{ fontFamily: "Man", fontWeight: 800, fontSize: 50, lineHeight: 1.18, color: "#fff", opacity: pl, transform: `translateY(${(1 - pl) * 22}px)`,
          textShadow: "0 2px 18px rgba(0,0,0,.75)", maxWidth: 780 }}>{st.label}</div>
      ) : null}
    </div>
    </>
  );
};

const Scene: React.FC<{ s: V3Scene; i: number; dur: number; th: Theme; first: boolean; still?: boolean }> = ({ s, i, dur, th, first, still }) => {
  const f = useCurrentFrame();
  const kind = first ? "cut" : s.cut ?? "cut";
  const p = interpolate(f, [0, OVER - 1], [0, 1], { ...clamp, easing: inOut });
  const st: React.CSSProperties = {};
  if (kind === "wipe") st.clipPath = `inset(0 0 0 ${(1 - p) * 100}%)`;
  if (kind === "push") st.transform = `translateY(${(1 - p) * 100}%)`;
  if (kind === "fade") st.opacity = p;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={st}><Shot s={s} dur={dur} th={th} first={first} /></AbsoluteFill>
      {kind === "wipe" && p < 1 && th.fest ? <Ribbon x={(1 - p) * W} /> : kind === "wipe" && p < 1 ? <div style={{ position: "absolute", top: 0, bottom: 0, left: (1 - p) * W - 8, width: 16, background: th.accent }} /> : null}
      {s.stat && f < dur ? <Stat st={s.stat} th={th} first={first} dur={dur} still={still} /> : null}
    </AbsoluteFill>
  );
};

// ---- субтитри: фраза стоїть на місці, поточне слово підсвічене ----
type Page = { words: V3Word[]; start: number; end: number };
const SMALL = new Set("в у на з із до за а і й та що не це про для без під його ще від по чи як або але".split(" "));
export const pagesOf = (ws: V3Word[], max: number): Page[] => {
  const out: Page[] = [];
  if (ws.some((w) => w.brk)) {
    for (const w of ws) {
      if (!out.length || w.brk) out.push({ words: [], start: w.start, end: w.end });
      const p = out[out.length - 1]; p.words.push(w); p.end = w.end;
    }
    for (let i = 0; i < out.length - 1; i++) out[i].end = out[i + 1].start - out[i].end < 0.6 ? out[i + 1].start : out[i].end + 0.3;
    return out;
  }
  let sent: V3Word[] = [];
  const flush = () => {
    if (!sent.length) return;
    // ділимо частину речення на рівні шматки
    const len = sent.reduce((a, w) => a + w.text.length + 1, 0);
    const n = Math.max(1, Math.ceil(len / max));
    const goal = len / n;
    let cur: V3Word[] = [], c = 0;
    sent.forEach((w, i) => {
      cur.push(w); c += w.text.length + 1;
      const last = i === sent.length - 1;
      if (last || (c >= goal * 0.8 && !SMALL.has(norm(w.text)) && !/^\d/.test(w.text) && i < sent.length - 1 && len - 0 > max)) {
        out.push({ words: cur, start: cur[0].start, end: cur[cur.length - 1].end }); cur = []; c = 0;
      }
    });
    sent = [];
  };
  for (const w of ws) { sent.push(w); if (/[.,!?:;]$/.test(w.text)) flush(); }
  flush();
  // самотнє коротке слово приклеюємо до наступної фрази
  for (let i = 0; i < out.length - 1; i++) {
    const L = (p: Page) => p.words.reduce((a, w) => a + w.text.length + 1, 0);
    if (L(out[i]) < 9 && L(out[i]) + L(out[i + 1]) <= max + 8 && !/[.!?]$/.test(out[i].words[out[i].words.length - 1].text)) {
      out[i + 1] = { words: [...out[i].words, ...out[i + 1].words], start: out[i].start, end: out[i + 1].end };
      out.splice(i, 1); i--;
    }
  }
  for (let i = 0; i < out.length - 1; i++) out[i].end = out[i + 1].start - out[i].end < 0.6 ? out[i + 1].start : out[i].end + 0.3;
  return out;
};

const Captions: React.FC<{ pages: Page[]; th: Theme; kw: Set<string> }> = ({ pages, th, kw }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = f / fps;
  const page = pages.find((p) => t >= p.start && t < p.end);
  if (!page) return null;
  const a = page.start === 0 ? 1 : interpolate(t - page.start, [0, 0.13], [0, 1], { ...clamp, easing: outE });
  return (
    <div style={{ position: "absolute", left: X, top: 1210, width: W - X - 130, height: 330, display: "flex", flexDirection: "column", justifyContent: "center",
      opacity: a, transform: `translateY(${(1 - a) * 16}px)` }}>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "4px 20px", justifyContent: "flex-start" }}>
        {page.words.map((w, i) => {
          const next = page.words[i + 1]?.start ?? page.end;
          const on = t >= w.start - 0.02 && t < next - 0.02;
          const key = kw.has(norm(w.text));
          const said = t >= w.start - 0.02;
          const box = th.mode === "box" && on;
          return (
            <span key={i} style={{
              fontFamily: `${th.cap}, Man, sans-serif`, fontWeight: th.capW, fontSize: th.capSize, lineHeight: 1.18, letterSpacing: "-0.01em",
              textTransform: th.upper ? "uppercase" : "none", padding: th.mode === "box" ? "0 12px" : 0, margin: th.mode === "box" ? "0 -12px" : 0, borderRadius: 8,
              color: box ? th.ink : (th.mode === "color" && on) || (key && said && th.mode !== "line") ? th.accent : "#fff",
              background: box ? th.accent : th.mode === "line" && key && said ? `linear-gradient(transparent 84%, ${th.accent} 84%, ${th.accent} 94%, transparent 94%)` : "transparent",
              opacity: said ? 1 : 0.55,
              textShadow: box ? "none" : "0 2px 4px rgba(0,0,0,.7), 0 4px 26px rgba(0,0,0,.75)",
            }}>{i === page.words.length - 1 ? w.text.replace(/[,:;.]$/, "") : w.text}</span>
          );
        })}
      </div>
    </div>
  );
};

const Outro: React.FC<{ o: V3Props["outro"]; th: Theme }> = ({ o, th }) => {
  // останній кадр продовжує рухатися, поверх лягає лише затемнення й назва каналу
  const f = useCurrentFrame();
  const p = interpolate(f, [2, 20], [0, 1], { ...clamp, easing: outE });
  const p2 = interpolate(f, [8, 28], [0, 1], { ...clamp, easing: outE });
  return (
    <AbsoluteFill style={{ background: `rgba(0,0,0,${interpolate(f, [0, 14], [0, 0.6], clamp)})` }}>
      <div style={{ position: "absolute", left: X, top: 720, width: W - X - 130 }}>
        <div style={{ width: 120 * p, height: th.fest ? 16 : 12, borderRadius: th.fest ? 8 : 0, background: th.fest ? candy : th.accent, marginBottom: 30 }} />
        <div style={{ fontFamily: "Man", fontWeight: 800, fontSize: 64, color: "#fff", opacity: p, marginBottom: 6 }}>{o.top}</div>
        <div style={{ overflow: "hidden", paddingBottom: 16 }}>
          <div style={{ fontFamily: `${th.num}, Mont`, fontWeight: th.numW, fontSize: Math.min(200, Math.floor(860 / (o.acc.length * Math.max(0.66, th.k)))), lineHeight: 1.1, color: th.accent,
            whiteSpace: "nowrap", transform: `translateY(${(1 - p2) * 110}%)` }}>{o.acc}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

export const ShortV3: React.FC<V3Props> = (props) => {
  const { fps } = useVideoConfig();
  const fr = (x: number) => Math.round(x * fps);
  const base = T[props.theme] ?? T.svit;
  const th: Theme = props.festive ? { ...base, accent: GOLD, ink: "#2a1500", fest: true, grade: base.grade + " sepia(.08)" } : base;
  const total = fr(props.duration), loop = 8, o0 = fr(props.outro.start);
  const pages = pagesOf(props.words.filter((w) => w.start < props.outro.start - 0.05), th.upper ? 26 : 30);
  if (pages.length) pages[pages.length - 1].end = Math.min(pages[pages.length - 1].end, props.outro.start);
  const kw = new Set(props.keywords.map(norm));
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <style>{v2fonts}</style>
      {props.scenes.map((s, i) => {
        const from = fr(s.start), dur = Math.max(1, fr(s.end) - from);
        return (
          <Sequence key={i} from={from} durationInFrames={i < props.scenes.length - 1 ? dur + OVER : total - loop - from}>
            <Scene s={s} i={i} dur={dur} th={th} first={i === 0} />
          </Sequence>
        );
      })}
      <Sequence from={o0} durationInFrames={total - loop - o0}>
        <Outro o={props.outro} th={th} />
        {props.festive ? <Balls /> : null}
      </Sequence>
      <Sequence from={total - loop} durationInFrames={loop}>
        <Scene s={props.scenes[0]} i={0} dur={loop + 60} th={th} first still />
      </Sequence>
      {props.festive ? <FestiveLayer /> : null}
      <Captions pages={pages} th={th} kw={kw} />
      <Audio src={staticFile(props.audio)} />
    </AbsoluteFill>
  );
};
