// Святковий шар для V3: гірлянда вгорі, сніг, тепле світло, іній по кутах, ялинкові кулі у фіналі. Вмикається полем "festive" у spec.
import React from "react";
import { AbsoluteFill, Easing, interpolate, random, useCurrentFrame } from "remotion";

const W = 1080, H = 1920;
export const GOLD = "#ffd27a", RED = "#d3202f", GREEN = "#1f9d57";
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

const Snow: React.FC<{ n: number; min: number; max: number; speed: number; blur: number; op: number; seed: string }> = ({ n, min, max, speed, blur, op, seed }) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill>
      <svg width={W} height={H}>
        <defs><radialGradient id="soft"><stop offset="0%" stopColor="#fff" stopOpacity={1} /><stop offset="45%" stopColor="#fff" stopOpacity={0.6} /><stop offset="100%" stopColor="#fff" stopOpacity={0} /></radialGradient></defs>
        {Array.from({ length: n }, (_, i) => {
          const r = (k: string) => random(`${seed}${i}${k}`);
          const v = speed * (0.7 + 0.6 * r("v")), size = min + (max - min) * r("s");
          const y = ((r("y") * (H + 80) + f * v) % (H + 80)) - 40;
          const x = r("x") * W + Math.sin(f / (26 + 20 * r("w")) + r("p") * 6.28) * (14 + 24 * r("a"));
          return <circle key={i} cx={x} cy={y} r={size + blur} fill={blur ? "url(#soft)" : "#fff"} opacity={op * (0.55 + 0.45 * r("o"))} />;
        })}
      </svg>
    </AbsoluteFill>
  );
};

const wire = (x: number, k: number) => { const seg = W / 3, t = ((x % seg) + seg) % seg / seg; return 62 + k * 34 + 4 * (96 + 20 * k) * t * (1 - t); };
const COL = [GOLD, "#ff5a4d", "#ffe9b8", "#4fd08a", GOLD, "#ff8a3d"];
const Garland: React.FC = () => {
  const f = useCurrentFrame();
  const pts = Array.from({ length: 109 }, (_, i) => i * 10);
  return (
    <svg width={W} height={330} style={{ position: "absolute", top: 0, left: 0 }}>
      <defs>
        {COL.map((c, i) => <radialGradient key={i} id={`g${i}`}><stop offset="0%" stopColor={c} stopOpacity={0.85} /><stop offset="35%" stopColor={c} stopOpacity={0.3} /><stop offset="100%" stopColor={c} stopOpacity={0} /></radialGradient>)}
      </defs>
      <path d={"M" + pts.map((x) => `${x} ${wire(x, 0)}`).join(" L")} fill="none" stroke="#0d2417" strokeWidth={6} />
      {Array.from({ length: 17 }, (_, i) => {
        const x = 24 + i * 65, y = wire(x, 0) + 24, c = i % COL.length;
        const on = 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(f / 7 + i * 2.1));
        const a = Math.sin(f / 22 + i) * 5;
        return (
          <g key={i} transform={`rotate(${a} ${x} ${y - 24})`}>
            <circle cx={x} cy={y + 8} r={62} fill={`url(#g${c})`} opacity={on} />
            <rect x={x - 7} y={y - 22} width={14} height={16} rx={3} fill="#17301f" />
            <path d={`M${x - 11} ${y - 6} C${x - 20} ${y + 14} ${x - 6} ${y + 30} ${x} ${y + 36} C${x + 6} ${y + 30} ${x + 20} ${y + 14} ${x + 11} ${y - 6} Z`} fill={COL[c]} opacity={0.5 + 0.5 * on} />
            <ellipse cx={x - 4} cy={y + 5} rx={3} ry={8} fill="#fff" opacity={0.7 * on} />
          </g>
        );
      })}
    </svg>
  );
};

export const FestiveLayer: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(255,170,70,.16) 0%, rgba(255,140,60,.05) 40%, rgba(120,20,20,.10) 100%)" }} />
      {Array.from({ length: 7 }, (_, i) => {
        const r = (k: string) => random(`bk${i}${k}`), s = 150 + 170 * r("s");
        return <div key={i} style={{ position: "absolute", left: r("x") * W - s / 2, top: 250 + r("y") * 1300 + Math.sin(f / 50 + i) * 30, width: s, height: s, borderRadius: "50%",
          background: `radial-gradient(circle, ${[GOLD, "#ff7a4d", "#ffe3a0"][i % 3]} 0 88%, transparent 100%)`, opacity: 0.05 + 0.05 * Math.sin(f / 18 + i * 1.7) }} />;
      })}
      <AbsoluteFill style={{ background: "radial-gradient(circle 520px at 0% 100%, rgba(235,246,255,.42), rgba(235,246,255,0) 70%), radial-gradient(circle 560px at 100% 100%, rgba(235,246,255,.46), rgba(235,246,255,0) 70%), radial-gradient(circle 420px at 100% 0%, rgba(235,246,255,.22), rgba(235,246,255,0) 70%), radial-gradient(circle 420px at 0% 0%, rgba(235,246,255,.2), rgba(235,246,255,0) 70%)" }} />
      <Snow n={70} min={2} max={5} speed={4.2} blur={0} op={0.8} seed="a" />
      <Snow n={16} min={9} max={18} speed={7.5} blur={5} op={0.5} seed="b" />
      <Garland />
    </AbsoluteFill>
  );
};

// смугаста «карамельна» риска замість однотонної
export const candy = `repeating-linear-gradient(115deg, ${RED} 0 14px, #fff 14px 28px)`;

// червона стрічка із золотими краями для переходу wipe
export const Ribbon: React.FC<{ x: number }> = ({ x }) => (
  <div style={{ position: "absolute", top: 0, bottom: 0, left: x - 34, width: 68, background: `linear-gradient(90deg, #8f0f1c, ${RED} 45%, #a51322)`, borderLeft: `7px solid ${GOLD}`, borderRight: `7px solid ${GOLD}`, boxSizing: "border-box", boxShadow: "0 0 40px rgba(0,0,0,.45)" }} />
);

const Ball: React.FC<{ x: number; y: number; r: number; c: string; d: number; i: number }> = ({ x, y, r, c, d, i }) => {
  const f = useCurrentFrame();
  const p = interpolate(f, [d, d + 22], [0, 1], { ...clamp, easing: Easing.out(Easing.back(1.4)) });
  const a = Math.sin((f - d) / 14) * 6 * Math.exp(-(f - d) / 50) + Math.sin(f / 30 + i) * 1.5;
  return (
    <g transform={`translate(0 ${(p - 1) * (y + r + 60)}) rotate(${a} ${x} 0)`}>
      <line x1={x} y1={0} x2={x} y2={y - r - 14} stroke={GOLD} strokeWidth={4} />
      <rect x={x - 16} y={y - r - 20} width={32} height={26} rx={6} fill={GOLD} />
      <circle cx={x} cy={y} r={r} fill={c} />
      <circle cx={x} cy={y} r={r} fill="url(#shade)" />
      <path d={`M${x - r * 0.98} ${y - 14} Q${x} ${y + 22} ${x + r * 0.98} ${y - 14} L${x + r * 0.98} ${y + 16} Q${x} ${y + 52} ${x - r * 0.98} ${y + 16} Z`} fill={GOLD} opacity={0.85} />
      <ellipse cx={x - r * 0.38} cy={y - r * 0.42} rx={r * 0.2} ry={r * 0.3} fill="#fff" opacity={0.55} transform={`rotate(35 ${x - r * 0.38} ${y - r * 0.42})`} />
    </g>
  );
};
export const Balls: React.FC = () => (
  <svg width={W} height={760} style={{ position: "absolute", top: 0, left: 0 }}>
    <defs><radialGradient id="shade" cx="35%" cy="30%" r="80%"><stop offset="0%" stopColor="#fff" stopOpacity={0.25} /><stop offset="55%" stopColor="#000" stopOpacity={0} /><stop offset="100%" stopColor="#000" stopOpacity={0.5} /></radialGradient></defs>
    <Ball x={210} y={400} r={84} c={RED} d={2} i={0} />
    <Ball x={470} y={540} r={104} c="#12633a" d={7} i={1} />
    <Ball x={760} y={430} r={92} c="#b3172a" d={12} i={2} />
  </svg>
);
