/**
 * Graphics drawn over a live 3D shot: labels pinned to moving animals, measuring lines, place-and-date slugs, key
 * phrases, counters, titles. They follow the 3D picture frame by frame and arrive on the narrator's words.
 * Colours are the channel's own (black, white, yellow running into orange).
 */
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {clamp, ease, ramp, rnd} from './math';

export const INK = '#0a0a0a';
export const PAPER = '#F7F7F8';
export const YELLOW = '#FDE302';
export const ORANGE = '#FB9002';
export const AMBER = '#FAB903';
export const GRAD = `linear-gradient(90deg, ${YELLOW} 0%, ${ORANGE} 100%)`;
export const HEAD = 'Anton, "Arial Narrow", Impact, sans-serif';
export const BODY = 'Montserrat, Inter, "DejaVu Sans", Arial, sans-serif';

export type Anchor = {actor?: string; point?: string | [number, number, number]; world?: [number, number, number]; screen?: [number, number];
  /** a spot on the photo of a photo shot, in shares of its width and height */
  img?: [number, number];
  /** a place on a map or globe shot: [longitude, latitude] (and a height above it) */
  geo?: [number, number]; h?: number;
  /** a thing in the shot (boat, island …) by id, optionally one of its named points */
  prop?: string};
export type Spot = {x: number; y: number; ok: boolean};
export type Ctx = {t: number; dur: number; s: number; W: number; H: number; at: (a: Anchor | undefined) => Spot; time: (g: {at?: number; u?: number}) => number};

export type Gfx = {
  type: 'tag' | 'stamp' | 'line' | 'measure' | 'title' | 'chapter' | 'ring' | 'count' | 'note' | 'rows' | 'bars' | 'dim' | 'dots' | 'timeline' | 'gauge' | 'timer' | 'versus' | 'quote' | 'credit' | 'hud'
    | 'sequence' | 'depth' | 'wave' | 'catalog' | 'range' | 'icons' | 'pulses';
  at?: number; u?: number; out?: number; hold?: number;
  [k: string]: any;
};

/** How far in (0..1) and how far out (0..1) an element is. */
const life = (g: Gfx, c: Ctx, dIn = 0.55, dOut = 0.35) => {
  const t0 = c.time(g);
  const out = typeof g.out === 'number' ? g.out : typeof g.hold === 'number' ? t0 + g.hold : c.dur + 9;
  return {t0, inn: ramp(c.t, t0, dIn, 'expo'), outp: ramp(c.t, out, dOut, 'in'), on: c.t >= t0 && c.t < out + dOut};
};

/** Text that rises out of a slit (the usual way words arrive). */
const Rise: React.FC<{p: number; out?: number; delay?: number; children: React.ReactNode; style?: React.CSSProperties}> = ({p, out = 0, children, style}) => (
  <div style={{overflow: 'hidden', ...style}}>
    <div style={{transform: `translateY(${(1 - p) * 105 - out * 0}%)`, opacity: 1 - out, willChange: 'transform'}}>{children}</div>
  </div>
);

const shadow = '0 2px 14px rgba(0,0,0,0.65), 0 0 2px rgba(0,0,0,0.9)';

/** About how wide a line of the heavy capital lettering is, in design pixels (measured on rendered frames: 0.77 of its size a letter). */
const textWide = (text: unknown, size: number) => String(text ?? '').length * size * 0.77;
/** The same for the tall condensed headline face. */
const headWide = (text: unknown, size: number) => String(text ?? '').length * size * 0.46;

/* ------------------------------------------------------------------------------------------------- label */
const Tag: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {inn, outp, on, t0} = life(g, c);
  if (!on) return null;
  const a = c.at(g.anchor);
  if (!a.ok) return null;
  const s = c.s;
  const dir: string = g.dir ?? 'ne';
  const len = (g.len ?? 120) * s;
  let sx = dir.includes('w') ? -1 : 1;
  // a label that would run off the picture is drawn on the other side of its point
  const wide = Math.max(String(g.text).length * (g.size ?? 30) * 0.78, String(g.sub ?? '').length * 19 * 0.82) * s + len * 0.62 + (g.run ?? 46) * s + 24 * s;
  if (sx > 0 && a.x + wide > c.W - 40 * s && a.x - wide > 30 * s) sx = -1;
  else if (sx < 0 && a.x - wide < 40 * s && a.x + wide < c.W - 30 * s) sx = 1;
  const sy = dir.includes('n') ? -1 : dir.includes('s') ? 1 : 0;
  const ex = a.x + sx * len * (sy === 0 ? 1 : 0.62);
  // the words stay inside the picture: near the top or the bottom the line to them flattens instead of the words being cut
  const half = (g.sub ? 40 : 24) * s;
  const ey = clamp(a.y + sy * len * 0.62, 30 * s + half, c.H - 30 * s - half);
  const run = (g.run ?? 46) * s;
  // a label fades as its point nears the edge of the picture, instead of being cut by it
  const edge = clamp(Math.min(a.x - 20 * s, c.W - 20 * s - a.x, a.y - 20 * s, c.H - 20 * s - a.y) / (70 * s));
  if (edge <= 0) return null;
  const p1 = ramp(c.t, t0, 0.3, 'out');
  const p2 = ramp(c.t, t0 + 0.12, 0.35, 'out');
  const p3 = ramp(c.t, t0 + 0.3, 0.5, 'expo');
  const mx = a.x + (ex - a.x) * p2;
  const my = a.y + (ey - a.y) * p2;
  const hx = ex + sx * run * clamp(p2 * 1.6 - 0.6);
  const col = g.color ?? YELLOW;
  const o = (1 - outp) * edge;
  const pulse = 0.5 + 0.5 * Math.sin((c.t - t0) * 3.2);
  return (
    <>
      <svg width={c.W} height={c.H} style={{position: 'absolute', left: 0, top: 0, opacity: o, overflow: 'visible'}}>
        <circle cx={a.x} cy={a.y} r={(11 + 5 * pulse) * s * p1} fill="none" stroke={col} strokeWidth={1.5 * s} opacity={0.55 - 0.3 * pulse} />
        <circle cx={a.x} cy={a.y} r={4.5 * s * p1} fill={col} />
        <polyline points={`${a.x},${a.y} ${mx},${my} ${p2 > 0.62 ? hx : mx},${my}`} fill="none" stroke={PAPER} strokeWidth={2 * s} strokeLinejoin="round" style={{filter: 'drop-shadow(0 1px 3px rgba(0,0,0,0.7))'}} />
      </svg>
      <div style={{position: 'absolute', left: sx > 0 ? ex + run + 12 * s : undefined, right: sx < 0 ? c.W - (ex - run - 12 * s) : undefined, top: ey, transform: 'translateY(-50%)', opacity: o,
        textAlign: sx > 0 ? 'left' : 'right', fontFamily: BODY, color: PAPER, textShadow: shadow}}>
        <Rise p={p3}><div style={{fontWeight: 900, fontSize: (g.size ?? 30) * s, letterSpacing: '0.06em', textTransform: 'uppercase', lineHeight: 1.12, whiteSpace: 'nowrap'}}>{g.text}</div></Rise>
        {g.sub ? <Rise p={ramp(c.t, t0 + 0.42, 0.5, 'expo')}><div style={{fontWeight: 800, fontSize: 19 * s, letterSpacing: '0.12em', textTransform: 'uppercase', color: col, marginTop: 5 * s, whiteSpace: 'nowrap'}}>{g.sub}</div></Rise> : null}
      </div>
    </>
  );
};

/* ---------------------------------------------------------------------------------- place and date slug */
const Stamp: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const right = g.side === 'right';
  const bar = ramp(c.t, t0, 0.45, 'expo');
  return (
    <div style={{position: 'absolute', left: right ? undefined : 96 * s, right: right ? 96 * s : undefined, bottom: (g.y ?? 120) * s, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow, textAlign: right ? 'right' : 'left'}}>
      <div style={{height: 5 * s, width: 74 * s * bar, background: GRAD, marginBottom: 14 * s, marginLeft: right ? 'auto' : 0}} />
      <Rise p={ramp(c.t, t0 + 0.1, 0.55, 'expo')}><div style={{fontFamily: HEAD, fontSize: (g.size ?? 76) * s, lineHeight: 1.02, letterSpacing: '0.02em', textTransform: 'uppercase'}}>{g.text}</div></Rise>
      {g.sub ? <Rise p={ramp(c.t, t0 + 0.28, 0.55, 'expo')}><div style={{fontWeight: 800, fontSize: 22 * s, letterSpacing: '0.22em', textTransform: 'uppercase', marginTop: 10 * s, color: 'rgba(247,247,248,0.86)'}}>{g.sub}</div></Rise> : null}
    </div>
  );
};

/* ------------------------------------------------------------------------------------------- key phrase */
const Line: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const words = String(g.text).split(' ');
  const hi = String(g.hi ?? '').toLowerCase().split(' ').filter(Boolean);
  return (
    <div style={{position: 'absolute', left: 0, right: 0, bottom: (g.y ?? 92) * s, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: 1 - outp, fontFamily: BODY, textShadow: shadow}}>
      <div style={{height: 4 * s, width: 64 * s * ramp(c.t, t0, 0.4, 'expo'), background: GRAD, marginBottom: 12 * s}} />
      <div style={{display: 'flex', gap: 11 * s, flexWrap: 'wrap', justifyContent: 'center', maxWidth: c.W * 0.8}}>
        {words.map((w, i) => {
          const p = ramp(c.t, t0 + 0.08 + i * 0.045, 0.45, 'expo');
          const on_ = hi.includes(w.toLowerCase().replace(/[^a-z0-9]/g, ''));
          return <Rise key={i} p={p}><span style={{fontWeight: 900, fontSize: (g.size ?? 34) * s, letterSpacing: '0.07em', textTransform: 'uppercase', color: on_ ? YELLOW : PAPER, whiteSpace: 'nowrap'}}>{w}</span></Rise>;
        })}
      </div>
    </div>
  );
};

/* --------------------------------------------------------------------------------------- measuring line */
const Measure: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const a = c.at(g.from);
  const b = c.at(g.to);
  if (!a.ok || !b.ok) return null;
  const s = c.s;
  const off = (g.off ?? 70) * s;
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const L = Math.hypot(dx, dy) || 1;
  const nx = -dy / L;
  const ny = dx / L;
  const ax = a.x + nx * off;
  const ay = a.y + ny * off;
  const bx = b.x + nx * off;
  const by = b.y + ny * off;
  const p = ramp(c.t, t0, g.d ?? 1.1, 'inOut');
  const mx = ax + (bx - ax) * 0.5;
  const my = ay + (by - ay) * 0.5;
  const ex = ax + (bx - ax) * p;
  const ey = ay + (by - ay) * p;
  const val = (g.value ?? 0) * p;
  const txt = `${val.toFixed(g.decimals ?? 1)}${g.unit ?? ''}`;
  const tick = 13 * s;
  return (
    <>
      <svg width={c.W} height={c.H} style={{position: 'absolute', left: 0, top: 0, opacity: 1 - outp, overflow: 'visible', filter: 'drop-shadow(0 1px 4px rgba(0,0,0,0.8))'}}>
        <line x1={a.x} y1={a.y} x2={ax} y2={ay} stroke={PAPER} strokeWidth={1.2 * s} strokeDasharray={`${4 * s} ${5 * s}`} opacity={0.6 * clamp(p * 4)} />
        <line x1={b.x} y1={b.y} x2={bx} y2={by} stroke={PAPER} strokeWidth={1.2 * s} strokeDasharray={`${4 * s} ${5 * s}`} opacity={0.6 * clamp(p * 4 - 3)} />
        <line x1={ax} y1={ay} x2={ex} y2={ey} stroke={YELLOW} strokeWidth={3 * s} />
        <line x1={ax - nx * tick} y1={ay - ny * tick} x2={ax + nx * tick} y2={ay + ny * tick} stroke={YELLOW} strokeWidth={3 * s} />
        <line x1={ex - nx * tick} y1={ey - ny * tick} x2={ex + nx * tick} y2={ey + ny * tick} stroke={YELLOW} strokeWidth={3 * s} />
      </svg>
      <div style={{position: 'absolute', left: mx, top: my, transform: `translate(-50%, ${ny >= 0 ? 18 * s : -118 * s}px)`, opacity: (1 - outp) * clamp(p * 5), textAlign: 'center', fontFamily: HEAD, color: PAPER, textShadow: shadow, whiteSpace: 'nowrap'}}>
        <div style={{fontSize: (g.size ?? 82) * s, lineHeight: 1, fontVariantNumeric: 'tabular-nums'}}>{txt}</div>
        {g.label ? <div style={{fontFamily: BODY, fontWeight: 800, fontSize: 19 * s, letterSpacing: '0.2em', textTransform: 'uppercase', color: YELLOW, marginTop: 6 * s}}>{g.label}</div> : null}
      </div>
    </>
  );
};

/* ------------------------------------------------------------------------------------------------ title */
const Title: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c, 0.6, 0.45);
  if (!on) return null;
  const s = c.s;
  const lines: (string | {text: string; accent?: boolean; size?: number})[] = g.lines ?? [g.text];
  const align = g.align ?? 'center';
  return (
    <AbsoluteFill style={{justifyContent: g.v === 'top' ? 'flex-start' : g.v === 'bottom' ? 'flex-end' : 'center', alignItems: align === 'left' ? 'flex-start' : align === 'right' ? 'flex-end' : 'center',
      padding: `${(g.pad ?? 120) * s}px ${110 * s}px`, opacity: 1 - outp, fontFamily: HEAD, color: PAPER, textAlign: align}}>
      {g.kicker ? <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: BODY, fontWeight: 800, fontSize: 24 * s, letterSpacing: '0.34em', textTransform: 'uppercase', color: YELLOW, marginBottom: 18 * s, textShadow: shadow}}>{g.kicker}</div></Rise> : null}
      {lines.map((ln, i) => {
        const l = typeof ln === 'string' ? {text: ln} : ln;
        const p = ramp(c.t, t0 + 0.1 + i * 0.13, 0.7, 'expo');
        return (
          <Rise key={i} p={p}>
            <div style={{fontSize: (l.size ?? g.size ?? 150) * s, lineHeight: 1.04, letterSpacing: '0.015em', textTransform: 'uppercase', whiteSpace: 'nowrap',
              ...(l.accent ? {background: GRAD, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', filter: 'drop-shadow(0 3px 16px rgba(0,0,0,0.6))'} : {textShadow: '0 4px 30px rgba(0,0,0,0.7), 0 0 3px rgba(0,0,0,0.9)'})}}>{l.text}</div>
          </Rise>
        );
      })}
      {g.sub ? <Rise p={ramp(c.t, t0 + 0.2 + lines.length * 0.13, 0.6, 'expo')}><div style={{fontFamily: BODY, fontWeight: 800, fontSize: 26 * s, letterSpacing: '0.2em', textTransform: 'uppercase', marginTop: 22 * s, textShadow: shadow}}>{g.sub}</div></Rise> : null}
    </AbsoluteFill>
  );
};

/* ---------------------------------------------------------------------------------------- chapter marker */
const Chapter: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life({hold: 5.5, ...g}, c);
  if (!on) return null;
  const s = c.s;
  return (
    <div style={{position: 'absolute', left: 96 * s, top: 84 * s, display: 'flex', alignItems: 'center', gap: 20 * s, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: 64 * s, lineHeight: 1, color: YELLOW}}>{g.n}</div></Rise>
      <div style={{width: 3 * s, height: 54 * s * ramp(c.t, t0 + 0.1, 0.4, 'expo'), background: PAPER, opacity: 0.8}} />
      <Rise p={ramp(c.t, t0 + 0.18, 0.55, 'expo')}><div style={{fontWeight: 900, fontSize: 26 * s, letterSpacing: '0.24em', textTransform: 'uppercase'}}>{g.text}</div></Rise>
    </div>
  );
};

/* ----------------------------------------------------------------------------------------- target ring */
const Ring: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const a = c.at(g.anchor);
  if (!a.ok) return null;
  const s = c.s;
  const r = (g.r ?? 90) * s;
  const p = ramp(c.t, t0, 0.7, 'expo');
  const circ = 2 * Math.PI * r;
  const spin = (c.t - t0) * 22;
  const col = g.color ?? YELLOW;
  return (
    <svg width={c.W} height={c.H} style={{position: 'absolute', left: 0, top: 0, opacity: 1 - outp, overflow: 'visible', filter: 'drop-shadow(0 1px 4px rgba(0,0,0,0.7))'}}>
      <circle cx={a.x} cy={a.y} r={r * (1.35 - 0.35 * p)} fill="none" stroke={col} strokeWidth={2.5 * s} strokeDasharray={`${circ * p} ${circ}`} transform={`rotate(${-90 + spin} ${a.x} ${a.y})`} />
      <circle cx={a.x} cy={a.y} r={r * 1.16} fill="none" stroke={PAPER} strokeWidth={1.2 * s} strokeDasharray={`${3 * s} ${14 * s}`} opacity={0.5 * p} transform={`rotate(${-spin * 0.6} ${a.x} ${a.y})`} />
      {[0, 90, 180, 270].map((d) => <line key={d} x1={a.x + r * 0.86} y1={a.y} x2={a.x + r * 1.0} y2={a.y} stroke={col} strokeWidth={3 * s} opacity={p} transform={`rotate(${d + 45} ${a.x} ${a.y})`} />)}
    </svg>
  );
};

/** How long a count may run from `start` so that it ends at least 0.7 s before the shot does (never under 0.35 s). */
const fitBefore = (d: number, start: number, dur: number) => Math.max(0.35, Math.min(d, dur - 0.7 - start));

/* ------------------------------------------------------------------------------------------- big number */
const Count: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  // the count always lands on its number a little before the cut, even when the cue word comes late in the shot
  const p = ramp(c.t, t0 + 0.1, fitBefore(g.d ?? 1.4, t0 + 0.1, c.dur), 'out');
  const v = (g.from ?? 0) + ((g.to ?? 0) - (g.from ?? 0)) * p;
  // `plain` writes the number without thousands commas (a year)
  const num = g.plain ? v.toFixed(g.decimals ?? 0) : v.toLocaleString('en-US', {minimumFractionDigits: g.decimals ?? 0, maximumFractionDigits: g.decimals ?? 0});
  const txt = `${g.prefix ?? ''}${num}${g.suffix ?? ''}`;
  const x = (g.x ?? 0.5) * c.W;
  const y = (g.y ?? 0.5) * c.H;
  const al = g.align ?? 'center';
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `translate(${al === 'left' ? '0' : al === 'right' ? '-100%' : '-50%'}, -50%)`, opacity: 1 - outp, textAlign: al, fontFamily: HEAD, color: PAPER, whiteSpace: 'nowrap'}}>
      {g.kicker ? <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: BODY, fontWeight: 800, fontSize: 22 * s, letterSpacing: '0.26em', textTransform: 'uppercase', color: YELLOW, marginBottom: 8 * s, textShadow: shadow}}>{g.kicker}</div></Rise> : null}
      <Rise p={ramp(c.t, t0 + 0.05, 0.6, 'expo')}><div style={{fontSize: (g.size ?? 190) * s, lineHeight: 1, fontVariantNumeric: 'tabular-nums', textShadow: '0 4px 30px rgba(0,0,0,0.7)'}}>{txt}</div></Rise>
      {g.label ? <Rise p={ramp(c.t, t0 + 0.3, 0.55, 'expo')}><div style={{fontFamily: BODY, fontWeight: 800, fontSize: 24 * s, letterSpacing: '0.2em', textTransform: 'uppercase', marginTop: 10 * s, textShadow: shadow}}>{g.label}</div></Rise> : null}
    </div>
  );
};

/* -------------------------------------------------------------------------------- small pinned note (no line) */
const Note: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const a = c.at(g.anchor);
  if (!a.ok) return null;
  const s = c.s;
  const p = ramp(c.t, t0, 0.45, 'expo');
  return (
    <div style={{position: 'absolute', left: a.x + (g.dx ?? 0) * s, top: a.y + (g.dy ?? -60) * s, transform: `translate(-50%, -50%) scale(${0.85 + 0.15 * p})`, opacity: p * (1 - outp), fontFamily: BODY}}>
      <div style={{background: g.fill ?? YELLOW, color: INK, fontWeight: 900, fontSize: (g.size ?? 22) * s, letterSpacing: '0.1em', textTransform: 'uppercase', padding: `${6 * s}px ${12 * s}px`, whiteSpace: 'nowrap', boxShadow: '0 4px 18px rgba(0,0,0,0.5)'}}>{g.text}</div>
    </div>
  );
};

/* ------------------------------------------------------------------------------ rows of facts in a panel */
const Rows: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const rows: {k: string; v?: string; at?: number; u?: number; hot?: boolean}[] = g.rows ?? [];
  const right = g.side === 'right';
  return (
    <div style={{position: 'absolute', left: right ? undefined : 96 * s, right: right ? 96 * s : undefined, top: (g.y ?? 0.3) * c.H, width: (g.w ?? 640) * s, opacity: 1 - outp, fontFamily: BODY, color: PAPER}}>
      {g.title ? <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: 54 * s, letterSpacing: '0.02em', textTransform: 'uppercase', textShadow: shadow, marginBottom: 6 * s}}>{g.title}</div></Rise> : null}
      <div style={{height: 4 * s, width: `${100 * ramp(c.t, t0 + 0.1, 0.6, 'expo')}%`, background: GRAD, marginBottom: 10 * s}} />
      {rows.map((r, i) => {
        const rt = typeof r.at === 'number' || typeof r.u === 'number' ? c.time(r) : t0 + 0.3 + i * 0.22;
        const p = ramp(c.t, rt, 0.5, 'expo');
        return (
          <div key={i} style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: 24 * s, padding: `${11 * s}px 0`, borderBottom: `${1 * s}px solid rgba(247,247,248,${0.22 * p})`, opacity: p, transform: `translateX(${(1 - p) * (right ? 30 : -30) * s}px)`, textShadow: shadow}}>
            <span style={{fontWeight: 900, fontSize: 28 * s, letterSpacing: '0.08em', textTransform: 'uppercase'}}>{r.k}</span>
            {r.v ? <span style={{fontFamily: HEAD, fontSize: 44 * s, color: r.hot ? YELLOW : PAPER, whiteSpace: 'nowrap'}}>{r.v}</span> : null}
          </div>
        );
      })}
    </div>
  );
};

/* ------------------------------------------------------------------------------------------------- bars */
const Bars: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const bars: {label: string; value: number; show?: string; at?: number; u?: number; hot?: boolean}[] = g.bars ?? [];
  const max = g.max ?? Math.max(...bars.map((b) => b.value), 1);
  const W = (g.w ?? 1100) * s;
  // room beside the longest bar for the longest value ("about 761,000"), so a value never wraps onto two lines
  const room = Math.max(230, 30 * Math.max(0, ...bars.map((b) => (b.show ?? Math.round(b.value).toLocaleString('en-US')).length))) * s;
  return (
    <div style={{position: 'absolute', left: (g.x ?? 0.5) * c.W - W / 2, top: (g.y ?? 0.34) * c.H, width: W, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {g.title ? <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: 58 * s, textTransform: 'uppercase', marginBottom: 26 * s}}>{g.title}</div></Rise> : null}
      {bars.map((b, i) => {
        const bt = typeof b.at === 'number' || typeof b.u === 'number' ? c.time(b) : t0 + 0.35 + i * 0.5;
        const p = ramp(c.t, bt, 1.1, 'out');
        const on_ = ramp(c.t, bt, 0.4, 'expo');
        return (
          <div key={i} style={{marginBottom: 30 * s, opacity: on_}}>
            <div style={{fontWeight: 800, fontSize: 24 * s, letterSpacing: '0.16em', textTransform: 'uppercase', marginBottom: 8 * s}}>{b.label}</div>
            <div style={{display: 'flex', alignItems: 'center', gap: 20 * s}}>
              <div style={{height: 46 * s, width: Math.max(4 * s, (W - room) * (b.value / max) * p), background: b.hot ? GRAD : 'rgba(247,247,248,0.86)'}} />
              <div style={{fontFamily: HEAD, fontSize: 60 * s, lineHeight: 1, color: b.hot ? YELLOW : PAPER, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap'}}>{b.show ?? Math.round(b.value * p).toLocaleString('en-US')}</div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

/* ---------------------------------------------------------------------------------------- field of dots */
/** A grid of dots that light up and go out: days in a logbook, sharks in a population. */
const Dots: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const n: number = g.n ?? 100;
  const cols: number = g.cols ?? 20;
  const size = (g.size ?? 16) * s;
  const gap = (g.gap ?? 9) * s;
  // lit: how many are lit, as steps in time [{at, to, d}]
  const steps: {at?: number; u?: number; to: number; d?: number}[] = g.lit ?? [{to: n}];
  let lit = g.from ?? 0;
  for (const st of steps) {
    const p = ramp(c.t, typeof st.at === 'number' || typeof st.u === 'number' ? c.time(st) : t0 + 0.3, st.d ?? 1.2, 'inOut');
    lit = lit + (st.to - lit) * p;
  }
  const W = cols * size + (cols - 1) * gap;
  const x0 = (g.x ?? 0.5) * c.W - W / 2;
  const y0 = (g.y ?? 0.42) * c.H;
  const appear = ramp(c.t, t0, 0.8, 'out');
  return (
    <div style={{position: 'absolute', left: x0, top: y0, width: W, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {g.title ? <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: (g.titleSize ?? 54) * s, textTransform: 'uppercase', marginBottom: 6 * s}}>{g.title}</div></Rise> : null}
      {g.sub ? <Rise p={ramp(c.t, t0 + 0.12, 0.5, 'expo')}><div style={{fontWeight: 800, fontSize: 21 * s, letterSpacing: '0.2em', textTransform: 'uppercase', color: YELLOW, marginBottom: 20 * s}}>{g.sub}</div></Rise> : null}
      <div style={{display: 'flex', flexWrap: 'wrap', gap, textShadow: 'none'}}>
        {Array.from({length: n}).map((_, i) => {
          const shown = clamp(appear * n * 1.15 - i * 1.0 + 1, 0, 1);
          const isLit = i < Math.round(lit);
          return <div key={i} style={{width: size, height: size, borderRadius: g.square ? 2 * s : '50%', background: isLit ? (g.color ?? YELLOW) : 'rgba(247,247,248,0.16)', opacity: shown, boxShadow: isLit ? `0 0 ${8 * s}px rgba(253,227,2,0.45)` : 'none'}} />;
        })}
      </div>
      {g.readout ? <div style={{marginTop: 18 * s, fontFamily: HEAD, fontSize: 64 * s, lineHeight: 1, fontVariantNumeric: 'tabular-nums'}}>{Math.round(lit).toLocaleString('en-US')}<span style={{fontFamily: BODY, fontWeight: 800, fontSize: 22 * s, letterSpacing: '0.18em', textTransform: 'uppercase', marginLeft: 14 * s}}>{g.readout}</span></div> : null}
    </div>
  );
};

/* ---------------------------------------------------------------------------------------------- timeline */
/** Years along a line, with marks and spans that arrive on their words. */
const Timeline: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const a: number = g.from;
  const b: number = g.to;
  const W = (g.w ?? 1500) * s;
  const x0 = (g.x ?? 0.5) * c.W - W / 2;
  const y = (g.y ?? 0.62) * c.H;
  const X = (yr: number) => x0 + ((yr - a) / (b - a)) * W;
  const draw = ramp(c.t, t0, 1.0, 'inOut');
  const every: number = g.every ?? 1;
  const marks: {year: number; label: string; sub?: string; at?: number; u?: number; hot?: boolean; up?: boolean}[] = g.marks ?? [];
  const spans: {from: number; to: number; label?: string; at?: number; u?: number; color?: string}[] = g.spans ?? [];
  const years: number[] = [];
  for (let yr = Math.ceil(a); yr <= b; yr += every) years.push(yr);
  const spanInside = (sp: {from: number; to: number; label?: string}) => !!sp.label && textWide(sp.label, 20) * s + 24 * s <= X(sp.to) - X(sp.from);
  return (
    <div style={{position: 'absolute', inset: 0, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {g.title ? <div style={{position: 'absolute', left: x0, top: y - (g.titleUp ?? 250) * s}}><Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: 58 * s, textTransform: 'uppercase'}}>{g.title}</div></Rise>
        {g.sub ? <Rise p={ramp(c.t, t0 + 0.12, 0.5, 'expo')}><div style={{fontWeight: 800, fontSize: 21 * s, letterSpacing: '0.2em', textTransform: 'uppercase', color: YELLOW, marginTop: 4 * s}}>{g.sub}</div></Rise> : null}</div> : null}
      <div style={{position: 'absolute', left: x0, top: y, width: W * draw, height: 3 * s, background: PAPER}} />
      {years.map((yr) => {
        const p = clamp((draw * W - (X(yr) - x0)) / (40 * s));
        return <div key={yr} style={{position: 'absolute', left: X(yr), top: y, opacity: p}}>
          <div style={{position: 'absolute', left: -1 * s, top: 0, width: 2 * s, height: 12 * s, background: PAPER}} />
          <div style={{position: 'absolute', left: 0, top: 20 * s, transform: 'translateX(-50%)', fontWeight: 800, fontSize: 19 * s, letterSpacing: '0.08em', opacity: 0.8}}>{yr}</div>
        </div>;
      })}
      {spans.map((sp, i) => {
        const p = ramp(c.t, c.time(sp), 0.8, 'out');
        if (p <= 0) return null;
        const xa = X(sp.from);
        const w = Math.max(6 * s, (X(sp.to) - xa) * p);
        // the span's words are written on the bar itself when they fit, and above it when they do not
        const inside = spanInside(sp);
        return <div key={i} style={{position: 'absolute', left: xa, top: y - 44 * s, width: w, height: 40 * s, background: sp.color ?? GRAD, opacity: 0.92, overflow: inside ? 'hidden' : 'visible'}}>
          {sp.label ? <div style={inside
            ? {position: 'absolute', left: 12 * s, top: 0, lineHeight: `${40 * s}px`, fontWeight: 900, fontSize: 20 * s, letterSpacing: '0.1em', textTransform: 'uppercase', whiteSpace: 'nowrap', color: INK, textShadow: 'none', opacity: clamp(p * 2 - 0.6)}
            : {position: 'absolute', left: 0, bottom: 50 * s, fontWeight: 900, fontSize: 22 * s, letterSpacing: '0.1em', textTransform: 'uppercase', whiteSpace: 'nowrap', opacity: clamp(p * 2 - 0.6)}}>{sp.label}</div> : null}
        </div>;
      })}
      {marks.map((mk, i) => {
        const p = ramp(c.t, c.time(mk), 0.5, 'expo');
        if (p <= 0) return null;
        const up = mk.up !== false;
        // a mark whose words would sit on the words above a span stands taller than them
        const mx0 = X(mk.year) + 12 * s;
        const mx1 = mx0 + textWide(mk.label, 24) * s;
        const over = up && spans.some((sp) => {
          if (!sp.label || spanInside(sp)) return false;
          const sx0 = X(sp.from);
          return mx0 < sx0 + textWide(sp.label, 22) * s + 16 * s && mx1 > sx0 - 16 * s;
        });
        const h = (up ? (over ? 124 : 86) + (i % 2) * 54 : 70) * s;
        return <div key={i} style={{position: 'absolute', left: X(mk.year), top: y}}>
          <div style={{position: 'absolute', left: -1.5 * s, top: up ? -h * p : 0, width: 3 * s, height: h * p, background: mk.hot ? YELLOW : PAPER}} />
          <div style={{position: 'absolute', left: -7 * s, top: -7 * s, width: 14 * s, height: 14 * s, borderRadius: '50%', background: mk.hot ? YELLOW : PAPER, transform: `scale(${p})`}} />
          <div style={{position: 'absolute', left: 12 * s, top: up ? -h - 8 * s : h - 20 * s, whiteSpace: 'nowrap', opacity: p}}>
            <div style={{fontWeight: 900, fontSize: 24 * s, letterSpacing: '0.08em', textTransform: 'uppercase', color: mk.hot ? YELLOW : PAPER}}>{mk.label}</div>
            {mk.sub ? <div style={{fontWeight: 800, fontSize: 17 * s, letterSpacing: '0.12em', textTransform: 'uppercase', opacity: 0.85, marginTop: 3 * s}}>{mk.sub}</div> : null}
          </div>
        </div>;
      })}
    </div>
  );
};

/* ------------------------------------------------------------------------------------------ gauge, timer */
/** A level that fills or runs down (fuel, food, a share of the body). */
const Gauge: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const p = ramp(c.t, typeof g.runAt === 'number' ? g.runAt : t0 + 0.5, g.d ?? 3, 'inOut');
  const v = (g.from ?? 1) + ((g.to ?? 0) - (g.from ?? 1)) * p;
  const W = (g.w ?? 520) * s;
  const al = g.align ?? 'left';
  const x = (g.x ?? 0.08) * c.W - (al === 'center' ? W / 2 : al === 'right' ? W : 0);
  const segs = 24;
  return (
    <div style={{position: 'absolute', left: x, top: (g.y ?? 0.76) * c.H, width: W, opacity: (1 - outp) * ramp(c.t, t0, 0.5, 'out'), fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: 10 * s, gap: 24 * s}}>
        <span style={{fontWeight: 900, fontSize: 23 * s, letterSpacing: '0.16em', textTransform: 'uppercase', whiteSpace: 'nowrap'}}>{g.label}</span>
        <span style={{fontFamily: HEAD, fontSize: 60 * s, lineHeight: 0.95, color: YELLOW, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap'}}>{g.show ?? `${Math.round(v * 100)}%`}</span>
      </div>
      <div style={{display: 'flex', gap: 4 * s}}>
        {Array.from({length: segs}).map((_, i) => <div key={i} style={{flex: 1, height: 26 * s, background: i < Math.round(v * segs) ? GRAD : 'rgba(247,247,248,0.16)'}} />)}
      </div>
    </div>
  );
};

/** A running clock (minutes:seconds, or hours with `unit`). */
const Timer: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const p = ramp(c.t, t0 + 0.2, fitBefore(g.d ?? 2.5, t0 + 0.2, c.dur), g.ease ?? 'inOut');
  const v = (g.from ?? 0) + ((g.to ?? 60) - (g.from ?? 0)) * p;
  const txt = g.unit ? `${v.toFixed(g.decimals ?? 0)}` : `${String(Math.floor(v / 60)).padStart(2, '0')}:${String(Math.floor(v % 60)).padStart(2, '0')}`;
  const al = g.align ?? 'right';
  return (
    <div style={{position: 'absolute', left: (g.x ?? 0.92) * c.W, top: (g.y ?? 0.14) * c.H, transform: `translate(${al === 'right' ? '-100%' : al === 'center' ? '-50%' : '0'}, 0)`, opacity: (1 - outp) * ramp(c.t, t0, 0.4, 'out'), textAlign: al, fontFamily: BODY, color: PAPER, textShadow: shadow, whiteSpace: 'nowrap'}}>
      {g.label ? <div style={{fontWeight: 900, fontSize: 21 * s, letterSpacing: '0.2em', textTransform: 'uppercase', color: YELLOW, marginBottom: 4 * s}}>{g.label}</div> : null}
      <div style={{fontFamily: HEAD, fontSize: (g.size ?? 110) * s, lineHeight: 1, fontVariantNumeric: 'tabular-nums'}}>{txt}{g.unit ? <span style={{fontFamily: BODY, fontWeight: 800, fontSize: 26 * s, letterSpacing: '0.14em', marginLeft: 12 * s, textTransform: 'uppercase'}}>{g.unit}</span> : null}</div>
    </div>
  );
};

/* ------------------------------------------------------------------------------- two sides, one against the other */
const Versus: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const side = (d: any, left: boolean) => {
    if (!d) return null;
    const ts = typeof d.at === 'number' || typeof d.u === 'number' ? c.time(d) : t0;
    const p = ramp(c.t, ts + 0.3, d.d ?? 1.2, 'out');
    const num = typeof d.value === 'number' ? Math.round(d.value * p).toLocaleString('en-US') : d.value;
    return (
      <div style={{flex: 1, textAlign: left ? 'right' : 'left', padding: `0 ${46 * s}px`, opacity: ramp(c.t, ts, 0.4, 'out')}}>
        <Rise p={ramp(c.t, ts, 0.5, 'expo')}><div style={{fontWeight: 900, fontSize: 25 * s, letterSpacing: '0.2em', textTransform: 'uppercase', color: d.hot ? YELLOW : PAPER}}>{d.title}</div></Rise>
        <Rise p={ramp(c.t, ts + 0.1, 0.6, 'expo')}><div style={{fontFamily: HEAD, fontSize: (g.size ?? 170) * s, lineHeight: 1.05, color: d.hot ? YELLOW : PAPER, fontVariantNumeric: 'tabular-nums'}}>{d.prefix ?? ''}{num}{d.suffix ?? ''}</div></Rise>
        {d.sub ? <Rise p={ramp(c.t, ts + 0.3, 0.5, 'expo')}><div style={{fontWeight: 800, fontSize: 21 * s, letterSpacing: '0.16em', textTransform: 'uppercase', opacity: 0.9}}>{d.sub}</div></Rise> : null}
      </div>
    );
  };
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: (g.y ?? 0.34) * c.H, display: 'flex', alignItems: 'center', opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {side(g.left, true)}
      <div style={{width: 3 * s, height: 210 * s * ramp(c.t, t0, 0.6, 'expo'), background: GRAD}} />
      {side(g.right, false)}
    </div>
  );
};

/* ---------------------------------------------------------------------------------------- words someone said */
const Quote: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const lines: string[] = g.lines ?? [g.text];
  return (
    <div style={{position: 'absolute', left: (g.x ?? 0.1) * c.W, top: (g.y ?? 0.3) * c.H, maxWidth: (g.w ?? 1100) * s, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      <div style={{fontFamily: HEAD, fontSize: 150 * s, lineHeight: 0.6, color: YELLOW, opacity: ramp(c.t, t0, 0.4, 'out')}}>“</div>
      {lines.map((l, i) => <Rise key={i} p={ramp(c.t, t0 + 0.15 + i * 0.16, 0.6, 'expo')}><div style={{fontWeight: 900, fontSize: (g.size ?? 52) * s, lineHeight: 1.18, letterSpacing: '0.01em'}}>{l}</div></Rise>)}
      {g.by ? <Rise p={ramp(c.t, t0 + 0.3 + lines.length * 0.16, 0.5, 'expo')}><div style={{fontWeight: 800, fontSize: 22 * s, letterSpacing: '0.2em', textTransform: 'uppercase', color: YELLOW, marginTop: 20 * s}}>{g.by}</div></Rise> : null}
    </div>
  );
};

/** Where a picture comes from (shown small, bottom right). */
const Credit: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  return <div style={{position: 'absolute', right: 56 * s, bottom: 40 * s, opacity: 0.8 * ramp(c.t, t0, 0.6, 'out') * (1 - outp), fontFamily: BODY, fontWeight: 800, fontSize: 17 * s, letterSpacing: '0.08em', color: PAPER, textShadow: shadow}}>{g.text}</div>;
};

/** The frame of a drone camera: corner marks, a recording light, a running clock and a height. */
const Hud: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const o = ramp(c.t, t0, 0.5, 'out') * (1 - outp);
  const m = 70 * s;
  const L = 54 * s;
  const sec = Math.floor((g.clock ?? 0) + (c.t - t0) * (g.rate ?? 1));
  const tc = `${String(Math.floor(sec / 3600)).padStart(2, '0')}:${String(Math.floor(sec / 60) % 60).padStart(2, '0')}:${String(sec % 60).padStart(2, '0')}`;
  const corner = (x: number, y: number, sx: number, sy: number) => <path d={`M ${x} ${y + sy * L} L ${x} ${y} L ${x + sx * L} ${y}`} fill="none" stroke={PAPER} strokeWidth={3 * s} />;
  return (
    <AbsoluteFill style={{opacity: o, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      <svg width={c.W} height={c.H} style={{position: 'absolute', filter: 'drop-shadow(0 1px 3px rgba(0,0,0,0.6))'}}>
        {corner(m, m, 1, 1)}{corner(c.W - m, m, -1, 1)}{corner(m, c.H - m, 1, -1)}{corner(c.W - m, c.H - m, -1, -1)}
        <line x1={c.W / 2 - 16 * s} y1={c.H / 2} x2={c.W / 2 + 16 * s} y2={c.H / 2} stroke={PAPER} strokeWidth={1.5 * s} opacity={0.6} />
        <line x1={c.W / 2} y1={c.H / 2 - 16 * s} x2={c.W / 2} y2={c.H / 2 + 16 * s} stroke={PAPER} strokeWidth={1.5 * s} opacity={0.6} />
      </svg>
      <div style={{position: 'absolute', left: m + 22 * s, top: m + 16 * s, display: 'flex', alignItems: 'center', gap: 12 * s, fontWeight: 900, fontSize: 22 * s, letterSpacing: '0.16em'}}>
        <div style={{width: 16 * s, height: 16 * s, borderRadius: '50%', background: '#ff3b30', opacity: Math.floor(c.t * 1.6) % 2 ? 1 : 0.25}} />REC<span style={{marginLeft: 14 * s, fontVariantNumeric: 'tabular-nums'}}>{tc}</span>
      </div>
      <div style={{position: 'absolute', right: m + 22 * s, top: m + 16 * s, fontWeight: 900, fontSize: 22 * s, letterSpacing: '0.16em', textAlign: 'right'}}>{g.label ?? 'DRONE'}{g.alt ? <span style={{color: YELLOW, marginLeft: 16 * s}}>ALT {g.alt} M</span> : null}</div>
      {g.note ? <div style={{position: 'absolute', left: m + 22 * s, bottom: m + 14 * s, fontWeight: 800, fontSize: 19 * s, letterSpacing: '0.14em', textTransform: 'uppercase', opacity: 0.9}}>{g.note}</div> : null}
    </AbsoluteFill>
  );
};

/* --------------------------------------------------------------------------------------------- sequence */
/** Rows of genetic code read from different animals, aligned letter by letter. `odd` rows differ from all the others at
 * the `diffs` columns (lit at `diffAt`) and miss a letter at `gap` (at `gapAt`). */
const Sequence: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const rows: number = g.rows ?? 10;
  const cols: number = g.cols ?? 30;
  const odd: number[] = g.odd ?? [];
  const diffs: number[] = g.diffs ?? [];
  const gap: number | undefined = g.gap;
  const letters = 'ACGT';
  const base = Array.from({length: cols}, (_, k) => letters[Math.floor(rnd(k * 3.7 + (g.seed ?? 1)) * 4)]);
  const td = typeof g.diffAt === 'number' ? g.diffAt : 1e9;
  const tg = typeof g.gapAt === 'number' ? g.gapAt : 1e9;
  const cw = (g.cell ?? 30) * s;
  const W = cols * cw;
  const x0 = (g.x ?? 0.5) * c.W - W / 2;
  const y0 = (g.y ?? 0.26) * c.H;
  return (
    <div style={{position: 'absolute', left: x0, top: y0, width: W + 260 * s, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {g.title ? <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: 54 * s, textTransform: 'uppercase', marginBottom: 6 * s}}>{g.title}</div></Rise> : null}
      {g.sub ? <Rise p={ramp(c.t, t0 + 0.12, 0.5, 'expo')}><div style={{fontWeight: 800, fontSize: 20 * s, letterSpacing: '0.2em', textTransform: 'uppercase', color: YELLOW, marginBottom: 18 * s}}>{g.sub}</div></Rise> : null}
      {Array.from({length: rows}).map((_, r) => {
        const isOdd = odd.includes(r);
        const show = ramp(c.t, t0 + 0.2 + r * 0.06, 0.4, 'out');
        return (
          <div key={r} style={{display: 'flex', alignItems: 'center', height: cw * 1.05, opacity: show * (isOdd ? 1 : 0.55 + 0.45 * (1 - ramp(c.t, td, 0.6, 'out')))}}>
            {base.map((ch, k) => {
              const d = isOdd && diffs.includes(k);
              const gp = isOdd && k === gap;
              const lit = d ? ramp(c.t, td + diffs.indexOf(k) * 0.15, 0.35, 'out') : gp ? ramp(c.t, tg, 0.35, 'out') : 0;
              const shown = d ? letters[(letters.indexOf(ch) + 1 + (k % 3)) % 4] : ch;
              const txt = gp && lit > 0.5 ? '–' : (d && lit > 0.5 ? shown : ch);
              return <div key={k} style={{width: cw, textAlign: 'center', fontFamily: '"DejaVu Sans Mono", monospace', fontWeight: 700, fontSize: cw * 0.62,
                color: lit > 0.05 ? (gp ? ORANGE : INK) : 'rgba(247,247,248,0.9)', background: lit > 0.05 ? (gp ? 'rgba(251,144,2,0.18)' : YELLOW) : 'transparent',
                borderRadius: 3 * s, textShadow: lit > 0.05 ? 'none' : shadow, transform: `scale(${1 + 0.15 * lit * (1 - lit) * 4})`}}>{txt}</div>;
            })}
            {isOdd && g.oddLabel ? <div style={{marginLeft: 18 * s, fontWeight: 900, fontSize: 20 * s, letterSpacing: '0.16em', textTransform: 'uppercase', color: YELLOW, opacity: ramp(c.t, td, 0.5, 'out'), whiteSpace: 'nowrap'}}>{g.oddLabel}</div> : null}
          </div>
        );
      })}
    </div>
  );
};

/* ---------------------------------------------------------------------------------------------- depth */
/** A depth scale down one side of the picture, with marks (seafloor depths, a median) that drop in on their words. */
const Depth: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const max: number = g.max ?? 5000;
  const H = (g.h ?? 0.72) * c.H;
  const x = (g.x ?? 0.84) * c.W;
  const y0 = (g.y ?? 0.14) * c.H;
  const draw = ramp(c.t, t0, 1.0, 'inOut');
  const ticks = g.ticks ?? [0, 1000, 2000, 3000, 4000, 5000];
  const marks: {v: number; label: string; sub?: string; at?: number; u?: number; hot?: boolean}[] = g.marks ?? [];
  const Y = (v: number) => y0 + (v / max) * H;
  return (
    <div style={{position: 'absolute', inset: 0, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {g.title ? <div style={{position: 'absolute', left: x + 30 * s, top: y0 - 118 * s, transform: 'translateX(-100%)', textAlign: 'right'}}><Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: 46 * s, textTransform: 'uppercase', whiteSpace: 'nowrap'}}>{g.title}</div></Rise></div> : null}
      <div style={{position: 'absolute', left: x, top: y0, width: 4 * s, height: H * draw, background: `linear-gradient(180deg, ${PAPER}, rgba(247,247,248,0.35))`}} />
      {ticks.map((v: number) => <div key={v} style={{position: 'absolute', left: x + 8 * s, top: Y(v), transform: 'translateY(-50%)', opacity: clamp((draw * H - (Y(v) - y0)) / (30 * s)), fontWeight: 800, fontSize: 18 * s, letterSpacing: '0.08em'}}>
        <span style={{display: 'inline-block', width: 14 * s, height: 2 * s, background: PAPER, verticalAlign: 'middle', marginRight: 8 * s}} />{v.toLocaleString('en-US')} m</div>)}
      {marks.map((m, i) => {
        const p = ramp(c.t, typeof m.at === 'number' || typeof m.u === 'number' ? c.time(m) : t0 + 1 + i * 0.6, 0.6, 'expo');
        if (p <= 0) return null;
        return <div key={i} style={{position: 'absolute', left: x - 18 * s, top: Y(m.v), transform: `translate(-100%, -50%) translateX(${(1 - p) * -20 * s}px)`, opacity: p, textAlign: 'right', whiteSpace: 'nowrap'}}>
          <div style={{fontFamily: HEAD, fontSize: 52 * s, lineHeight: 1, color: m.hot ? YELLOW : PAPER}}>{m.label}</div>
          {m.sub ? <div style={{fontWeight: 800, fontSize: 18 * s, letterSpacing: '0.16em', textTransform: 'uppercase', marginTop: 4 * s}}>{m.sub}</div> : null}
          <div style={{position: 'absolute', right: -18 * s, top: '50%', width: 16 * s, height: 16 * s, marginTop: -8 * s, borderRadius: '50%', background: m.hot ? YELLOW : PAPER, transform: `translateX(50%) scale(${p})`}} />
        </div>;
      })}
    </div>
  );
};

/* ------------------------------------------------------------------------------------------------ wave */
/** One click of sound as an oscilloscope trace, with a bracket that measures how long it lasts. */
const Wave: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const W = (g.w ?? 760) * s, H = (g.h ?? 220) * s;
  const x0 = (g.x ?? 0.5) * c.W - W / 2, y0 = (g.y ?? 0.62) * c.H;
  const draw = ramp(c.t, t0 + 0.1, 1.2, 'inOut');
  const N = 240;
  const pts: string[] = [];
  for (let i = 0; i <= N * draw; i++) {
    const u = i / N;
    const env = Math.exp(-Math.pow((u - 0.5) / 0.075, 2));
    const y = Math.sin(u * 2 * Math.PI * 14) * env * 0.46 + (rnd(i * 1.7) - 0.5) * 0.02;
    pts.push(`${(u * W).toFixed(1)},${(H / 2 - y * H).toFixed(1)}`);
  }
  const br = ramp(c.t, typeof g.measureAt === 'number' ? g.measureAt : t0 + 1.2, 0.5, 'expo');
  const a = 0.38 * W, b = 0.62 * W;
  return (
    <div style={{position: 'absolute', left: x0, top: y0, width: W, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {g.title ? <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: 46 * s, textTransform: 'uppercase', marginBottom: 8 * s}}>{g.title}</div></Rise> : null}
      <svg width={W} height={H + 70 * s} style={{overflow: 'visible'}}>
        <line x1={0} y1={H / 2} x2={W} y2={H / 2} stroke="rgba(247,247,248,0.25)" strokeWidth={1.5 * s} />
        <polyline points={pts.join(' ')} fill="none" stroke={YELLOW} strokeWidth={3 * s} strokeLinejoin="round" style={{filter: 'drop-shadow(0 0 6px rgba(253,227,2,0.6))'}} />
        <g opacity={br}>
          <line x1={a} y1={H + 18 * s} x2={a + (b - a) * br} y2={H + 18 * s} stroke={PAPER} strokeWidth={2.5 * s} />
          <line x1={a} y1={H + 8 * s} x2={a} y2={H + 28 * s} stroke={PAPER} strokeWidth={2.5 * s} />
          <line x1={b} y1={H + 8 * s} x2={b} y2={H + 28 * s} stroke={PAPER} strokeWidth={2.5 * s} />
        </g>
      </svg>
      {g.label ? <div style={{position: 'absolute', left: (a + b) / 2, top: H + 34 * s, transform: 'translateX(-50%)', opacity: br, textAlign: 'center', whiteSpace: 'nowrap'}}>
        <div style={{fontFamily: HEAD, fontSize: 52 * s, lineHeight: 1}}>{g.label}</div>
        {g.sub ? <div style={{fontWeight: 800, fontSize: 18 * s, letterSpacing: '0.16em', textTransform: 'uppercase', color: YELLOW, marginTop: 4 * s}}>{g.sub}</div> : null}
      </div> : null}
    </div>
  );
};

/* --------------------------------------------------------------------------------------------- catalog */
/** A photo-identification catalogue: dorsal fins, each with its own nicks, filling a grid as the count runs up. */
const Catalog: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const cols: number = g.cols ?? 20, rows: number = g.rows ?? 10;
  const n = cols * rows;
  const total: number = g.n ?? n;
  const p = ramp(c.t, typeof g.fillAt === 'number' ? g.fillAt : t0 + 0.3, g.d ?? 2.6, 'inOut');
  const cell = (g.cell ?? 40) * s;
  const W = cols * cell;
  const x0 = (g.x ?? 0.5) * c.W - W / 2, y0 = (g.y ?? 0.2) * c.H;
  const fin = (k: number) => {
    // a curved dorsal fin; a few random notches cut into its trailing edge
    const nick = (j: number) => rnd(k * 7.3 + j) > 0.62 ? 0.16 * rnd(k * 2.1 + j) : 0;
    return `M 0.08 0.95 C 0.25 0.6, 0.42 0.22, 0.86 0.06 L ${0.7 - nick(1)} 0.3 L ${0.62 - nick(2)} 0.52 L ${0.6 - nick(3)} 0.74 L 0.64 0.95 Z`;
  };
  const shown = Math.round(n * p);
  return (
    <div style={{position: 'absolute', left: x0, top: y0, width: W, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {g.title ? <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: 54 * s, textTransform: 'uppercase', marginBottom: 4 * s}}>{g.title}</div></Rise> : null}
      {g.sub ? <Rise p={ramp(c.t, t0 + 0.12, 0.5, 'expo')}><div style={{fontWeight: 800, fontSize: 20 * s, letterSpacing: '0.2em', textTransform: 'uppercase', color: YELLOW, marginBottom: 14 * s}}>{g.sub}</div></Rise> : null}
      <div style={{display: 'flex', flexWrap: 'wrap', width: W}}>
        {Array.from({length: n}).map((_, k) => <svg key={k} width={cell} height={cell} viewBox="0 0 1 1" style={{opacity: k < shown ? 1 : 0.08}}>
          <path d={fin(k)} fill={k === g.hot ? YELLOW : PAPER} opacity={k === g.hot ? 1 : 0.85} />
        </svg>)}
      </div>
      <div style={{marginTop: 14 * s, fontFamily: HEAD, fontSize: 70 * s, lineHeight: 1, fontVariantNumeric: 'tabular-nums'}}>{(g.prefix ?? '') + Math.round(total * p).toLocaleString('en-US')}
        <span style={{fontFamily: BODY, fontWeight: 800, fontSize: 22 * s, letterSpacing: '0.18em', textTransform: 'uppercase', marginLeft: 14 * s}}>{g.unit ?? 'individuals'}</span></div>
    </div>
  );
};

/* ----------------------------------------------------------------------------------------------- range */
/** An estimate with its margin of error: the number, and a wide pale band around it. No bounds are printed unless given. */
const Range: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const W = (g.w ?? 900) * s;
  const x0 = (g.x ?? 0.5) * c.W - W / 2, y0 = (g.y ?? 0.4) * c.H;
  const p = ramp(c.t, t0 + 0.2, 0.9, 'out');
  const band = ramp(c.t, typeof g.bandAt === 'number' ? g.bandAt : t0 + 1.0, 1.0, 'inOut');
  const lo = g.lo ?? 0.18, hi = g.hi ?? 0.86, mid = g.mid ?? 0.42;
  return (
    <div style={{position: 'absolute', left: x0, top: y0, width: W, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {g.title ? <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: 54 * s, textTransform: 'uppercase', marginBottom: 96 * s, textAlign: 'center'}}>{g.title}</div></Rise> : null}
      <div style={{position: 'relative', height: 120 * s}}>
        <div style={{position: 'absolute', left: 0, right: 0, top: 58 * s, height: 3 * s, background: 'rgba(247,247,248,0.35)'}} />
        <div style={{position: 'absolute', left: W * (mid - (mid - lo) * band), width: W * (hi - lo) * band, top: 40 * s, height: 40 * s, background: 'rgba(251,144,2,0.28)', border: `2px solid rgba(251,144,2,${0.8 * band})`, borderRadius: 4 * s}} />
        <div style={{position: 'absolute', left: W * mid, top: 22 * s, width: 6 * s, height: 76 * s, marginLeft: -3 * s, background: YELLOW, transform: `scaleY(${p})`}} />
        <div style={{position: 'absolute', left: W * mid, top: -62 * s, transform: 'translateX(-50%)', fontFamily: HEAD, fontSize: 84 * s, lineHeight: 1, color: YELLOW, opacity: p, fontVariantNumeric: 'tabular-nums'}}>{g.value}</div>
      </div>
      {g.label ? <div style={{marginTop: 6 * s, fontWeight: 800, fontSize: 21 * s, letterSpacing: '0.18em', textTransform: 'uppercase', textAlign: 'center', opacity: band}}>{g.label}</div> : null}
    </div>
  );
};

/* ----------------------------------------------------------------------------------------------- icons */
const ICON: Record<string, string> = {
  hook: 'M 0.62 0.08 L 0.62 0.62 C 0.62 0.86, 0.3 0.9, 0.24 0.66 L 0.36 0.6 M 0.62 0.08 m -0.06 0 l 0.12 0',
  net: 'M 0.1 0.15 L 0.9 0.15 M 0.1 0.15 L 0.1 0.88 M 0.37 0.15 L 0.37 0.88 M 0.63 0.15 L 0.63 0.88 M 0.9 0.15 L 0.9 0.88 M 0.1 0.39 L 0.9 0.39 M 0.1 0.63 L 0.9 0.63 M 0.1 0.88 L 0.9 0.88',
  harpoon: 'M 0.08 0.92 L 0.82 0.18 M 0.82 0.18 L 0.66 0.22 M 0.82 0.18 L 0.78 0.34 M 0.7 0.3 L 0.58 0.3 M 0.7 0.3 L 0.7 0.42',
  tank: 'M 0.08 0.3 L 0.08 0.88 L 0.92 0.88 L 0.92 0.3 M 0.08 0.48 C 0.25 0.42, 0.4 0.54, 0.55 0.48 C 0.7 0.42, 0.8 0.52, 0.92 0.48',
  boat: 'M 0.06 0.62 L 0.94 0.62 L 0.8 0.84 L 0.18 0.84 Z M 0.3 0.62 L 0.3 0.38 L 0.62 0.38 L 0.62 0.62 M 0.46 0.38 L 0.46 0.16',
  bullet: 'M 0.3 0.84 L 0.3 0.42 C 0.3 0.24, 0.5 0.1, 0.5 0.1 C 0.5 0.1, 0.7 0.24, 0.7 0.42 L 0.7 0.84 Z M 0.3 0.66 L 0.7 0.66',
  person: 'M 0.5 0.26 m -0.11 0 a 0.11 0.11 0 1 0 0.22 0 a 0.11 0.11 0 1 0 -0.22 0 M 0.5 0.38 L 0.5 0.68 M 0.28 0.48 L 0.72 0.48 M 0.5 0.68 L 0.34 0.92 M 0.5 0.68 L 0.66 0.92',
  noattack: 'M 0.5 0.26 m -0.11 0 a 0.11 0.11 0 1 0 0.22 0 a 0.11 0.11 0 1 0 -0.22 0 M 0.5 0.38 L 0.5 0.68 M 0.28 0.48 L 0.72 0.48 M 0.5 0.68 L 0.34 0.92 M 0.5 0.68 L 0.66 0.92 M 0.1 0.1 L 0.9 0.9',
};

/** A row of simple drawn icons with labels that arrive one after another (hooks, nets, harpoons, a tank …). */
const Icons: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const items: {icon: string; label: string; at?: number; u?: number; hot?: boolean}[] = g.items ?? [];
  const size = (g.size ?? 120) * s;
  const gap = (g.gap ?? 70) * s;
  // each column is as wide as its icon or its label, whichever is wider (labels never run into each other)
  const cols = items.map((it) => Math.max(size, String(it.label ?? '').length * 21 * s * 0.78 + 8 * s));
  const W = cols.reduce((a, b) => a + b, 0) + (items.length - 1) * gap;
  const x0 = (g.x ?? 0.5) * c.W - W / 2, y0 = (g.y ?? 0.36) * c.H;
  return (
    <div style={{position: 'absolute', left: x0, top: y0, display: 'flex', gap, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {items.map((it, i) => {
        const p = ramp(c.t, typeof it.at === 'number' || typeof it.u === 'number' ? c.time(it) : t0 + 0.2 + i * 0.45, 0.5, 'expo');
        const col_ = it.hot ? YELLOW : PAPER;
        return <div key={i} style={{width: cols[i], textAlign: 'center', opacity: p, transform: `translateY(${(1 - p) * 30 * s}px)`}}>
          <svg width={size} height={size} viewBox="0 0 1 1" style={{overflow: 'visible', filter: 'drop-shadow(0 2px 8px rgba(0,0,0,0.6))'}}>
            <circle cx={0.5} cy={0.5} r={0.5} fill="rgba(5,10,16,0.55)" stroke={col_} strokeWidth={0.025} />
            <g transform="translate(0.18 0.18) scale(0.64)"><path d={ICON[it.icon] ?? ''} fill="none" stroke={col_} strokeWidth={0.07} strokeLinecap="round" strokeLinejoin="round" /></g>
          </svg>
          <div style={{marginTop: 12 * s, fontWeight: 900, fontSize: 21 * s, letterSpacing: '0.14em', textTransform: 'uppercase', whiteSpace: 'nowrap', color: col_}}>{it.label}</div>
        </div>;
      })}
    </div>
  );
};

/* --------------------------------------------------------------------------------------------- pulses */
/** Patterns of clicks (a sperm whale's codas): each row a line of ticks spaced as the clicks are spaced in time, lit one
 * after another as a playhead sweeps across and starts again, like listening to them. rows: [{label, clicks: [s, …]}]. */
const Pulses: React.FC<{g: Gfx; c: Ctx}> = ({g, c}) => {
  const {outp, on, t0} = life(g, c);
  if (!on) return null;
  const s = c.s;
  const rows: {label?: string; clicks: number[]; at?: number; u?: number}[] = g.rows ?? [];
  const W = (g.w ?? 900) * s;
  const span = Math.max(0.5, ...rows.map((r) => Math.max(...r.clicks))) * 1.12;
  const period = g.period ?? span + 0.9;
  const x0 = (g.x ?? 0.5) * c.W - W / 2, y0 = (g.y ?? 0.6) * c.H;
  const gap = (g.gap ?? 92) * s;
  return (
    <div style={{position: 'absolute', left: x0, top: y0, width: W, opacity: 1 - outp, fontFamily: BODY, color: PAPER, textShadow: shadow}}>
      {g.title ? <Rise p={ramp(c.t, t0, 0.5, 'expo')}><div style={{fontFamily: HEAD, fontSize: (g.titleSize ?? 56) * s, textTransform: 'uppercase', lineHeight: 1}}>{g.title}</div></Rise> : null}
      {g.sub ? <Rise p={ramp(c.t, t0 + 0.15, 0.5, 'expo')}><div style={{fontWeight: 800, fontSize: 19 * s, letterSpacing: '0.18em', textTransform: 'uppercase', color: YELLOW, marginTop: 6 * s}}>{g.sub}</div></Rise> : null}
      {rows.map((r, i) => {
        const tr = typeof r.at === 'number' || typeof r.u === 'number' ? c.time(r) : t0 + 0.3 + i * 0.35;
        const p = ramp(c.t, tr, 0.5, 'expo');
        if (p <= 0) return null;
        const local = Math.max(0, c.t - tr - 0.4);
        const head = (local % period) / span;
        const top = 30 * s + i * gap;
        return (
          <div key={i} style={{position: 'absolute', left: 0, top: (g.title ? 70 : 0) * s + top, width: W, height: gap, opacity: p}}>
            {r.label ? <div style={{position: 'absolute', left: -24 * s, top: 0, transform: 'translateX(-100%)', fontWeight: 900, fontSize: 20 * s, letterSpacing: '0.16em', textTransform: 'uppercase', whiteSpace: 'nowrap', lineHeight: `${46 * s}px`}}>{r.label}</div> : null}
            <div style={{position: 'absolute', left: 0, top: 23 * s, width: W * p, height: 2 * s, background: 'rgba(247,247,248,0.35)'}} />
            {r.clicks.map((ck, k) => {
              const u = ck / span;
              const since = (head - u) * span;          // seconds since the playhead passed this click
              const lit = since >= 0 && since < 0.5 ? 1 - since / 0.5 : 0;
              return <div key={k} style={{position: 'absolute', left: u * W, top: (23 - 20 - 8 * lit) * s, width: 7 * s, height: (42 + 16 * lit) * s, marginLeft: -3.5 * s, borderRadius: 4 * s,
                background: lit > 0.05 ? YELLOW : PAPER, boxShadow: lit > 0.05 ? `0 0 ${18 * lit * s}px rgba(253,227,2,${0.85 * lit})` : 'none', opacity: ramp(c.t, tr + 0.1 + u * 0.4, 0.3, 'out')}} />;
            })}
            <div style={{position: 'absolute', left: Math.min(1, head) * W, top: 0, width: 2 * s, height: 46 * s, background: 'rgba(253,227,2,0.55)', opacity: head <= 1 ? 1 : 0}} />
          </div>
        );
      })}
    </div>
  );
};

const KINDS: Record<string, React.FC<{g: Gfx; c: Ctx}>> = {tag: Tag, stamp: Stamp, line: Line, measure: Measure, title: Title, chapter: Chapter, ring: Ring, count: Count, note: Note, rows: Rows, bars: Bars,
  dots: Dots, timeline: Timeline, gauge: Gauge, timer: Timer, versus: Versus, quote: Quote, credit: Credit, hud: Hud,
  sequence: Sequence, depth: Depth, wave: Wave, catalog: Catalog, range: Range, icons: Icons, pulses: Pulses};

export const GfxLayer: React.FC<{items: Gfx[]; c: Ctx}> = ({items, c}) => {
  // "dim" darkens the picture behind words that need the whole frame
  let dim = 0;
  for (const g of items) if (g.type === 'dim') { const l = life(g, c, g.d ?? 0.8, g.d ?? 0.8); dim = Math.max(dim, (g.to ?? 0.5) * ease('soft', l.inn) * (1 - l.outp)); }
  // A place-and-date slug steps aside when a key phrase arrives that would run into it: two sets of words never touch.
  const s = c.s;
  const until = (g: Gfx) => (typeof g.out === 'number' ? g.out : typeof g.hold === 'number' ? c.time(g) + g.hold : Infinity);
  const phrases = items.filter((g) => g.type === 'line');
  const shown = !phrases.length ? items : items.map((g) => {
    if (g.type !== 'stamp') return g;
    const t0 = c.time(g);
    const end = until(g);
    // the slug's lowest row of words (its small second line, or the big one when it has no second line): how high, how wide
    const low = g.y ?? 120;
    const high = low + (g.sub ? 30 : (g.size ?? 76) * 1.05);
    const wide = (96 + (g.sub ? textWide(g.sub, 22) * 1.16 : headWide(g.text, g.size ?? 76))) * s;
    let out = end;
    for (const l of phrases) {
      const l0 = c.time(l);
      const lw = Math.min(c.W * 0.8, textWide(l.text, l.size ?? 34) * s);
      const lowL = l.y ?? 92;
      const rows = low < lowL + 62 && high > lowL;
      const cols = g.side === 'right' ? c.W / 2 + lw / 2 > c.W - wide - 36 * s : c.W / 2 - lw / 2 < wide + 36 * s;
      // (a slug that has only just arrived stays: words that flash past are worse than words that sit close)
      if (rows && cols && l0 - t0 >= 1.2 && l0 < end && until(l) > t0) out = Math.min(out, l0 - 0.3);
    }
    return out < end ? {...g, out} : g;
  });
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {dim > 0 ? <AbsoluteFill style={{background: `rgba(2,6,10,${dim})`}} /> : null}
      {shown.map((g, i) => {
        const K = KINDS[g.type];
        return K ? <K key={i} g={g} c={c} /> : null;
      })}
    </AbsoluteFill>
  );
};
