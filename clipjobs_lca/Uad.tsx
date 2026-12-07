import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, staticFile, useCurrentFrame, interpolate, Easing, continueRender, delayRender, random, spring} from 'remotion';
import plan from './uplan.json';

// "How do you beat Doctor Doom?" - Underrated-Avengers-style dialogue edit
const FPS = plan.fps, W = plan.W, H = plan.H;
const fr = (s: number) => Math.round(s * FPS);
const cl = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const BAR = 150;

const fh = delayRender('fonts');
Promise.all([
  new FontFace('Anton', `url(${staticFile('fonts/Anton-Regular.ttf')})`).load(),
  new FontFace('Inter', `url(${staticFile('fonts/inter-latin-600-normal.woff2')})`, {weight: '600'}).load(),
  new FontFace('Inter', `url(${staticFile('fonts/inter-latin-800-normal.woff2')})`, {weight: '800'}).load(),
]).then((fs) => { fs.forEach((f) => (document as any).fonts.add(f)); continueRender(fh); });

type Shot = {at: number; dur: number; whip?: number};
type Kw = {at: number; until: number; conn: string; word: string; color: string; cont: boolean};
type Fx = {k: string; at: number; d: number; c?: string};
const SH = plan.shots as Shot[];
const KW = plan.kw as Kw[];
const FX = plan.fx as Fx[];
const HD = plan.hdr as {at: number; text: string}[];
const fxK = (f: number, k: string) => { let v = 0, c = ''; FX.forEach((e) => { if (e.k !== k) return; const s = fr(e.at); if (f >= s && f < s + e.d) { v = 1 - (f - s) / e.d; c = e.c ?? ''; } }); return {v, c}; };

const shade = (hex: string, k: number) => { const n = parseInt(hex.slice(1), 16); const r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
  return `rgb(${Math.round(r * k)},${Math.round(g * k)},${Math.round(b * k)})`; };

// ---------- footage ----------
const ShotL: React.FC<{i: number; whip: boolean}> = ({i, whip}) => {
  const f = useCurrentFrame();
  const p = whip ? interpolate(f, [0, 9], [0, 1], {...cl, easing: Easing.out(Easing.cubic)}) : 1;
  const k = 1 - p, dir = i % 2 ? 1 : -1;
  return (
    <AbsoluteFill style={{transform: k ? `translateX(${dir * k * 260}px)` : undefined, filter: k > 0.01 ? `url(#wb${i})` : undefined}}>
      {whip && <svg width="0" height="0" style={{position: 'absolute'}}><filter id={`wb${i}`} x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation={`${k * 70} 0`} /></filter></svg>}
      <OffthreadVideo src={staticFile(`${plan.dir}/${String(i).padStart(2, '0')}.mp4`)} muted />
    </AbsoluteFill>
  );
};

// ---------- header bar (quoted chapter title) ----------
const Header: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  let cur = HD[0], idx = 0; HD.forEach((h, i) => { if (t >= h.at) { cur = h; idx = i; } });
  const q = interpolate(f, [fr(cur.at), fr(cur.at) + 8], [0, 1], {...cl, easing: Easing.out(Easing.cubic)});
  const first = idx === 0;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: W, height: BAR, background: '#fff', display: 'flex', alignItems: 'center', justifyContent: 'center',
      borderBottom: '2px solid #9a9a9a', boxShadow: '0 6px 20px rgba(0,0,0,.35)', overflow: 'hidden'}}>
      <div style={{fontFamily: 'Inter', fontWeight: 800, fontStyle: 'italic', fontSize: cur.text.length > 26 ? 50 : 58, color: '#0b0b0b', letterSpacing: -0.5,
        whiteSpace: 'nowrap', opacity: first ? 1 : q, transform: first ? undefined : `translateY(${(1 - q) * 40}px)`}}>
        {'“'}{cur.text}{'”'}
      </div>
    </div>
  );
};

// ---------- huge extruded keyword + small white connector ----------
const Word: React.FC<{text: string; color: string; lf: number; dur: number; exit: boolean}> = ({text, color, lf, dur, exit}) => {
  const e = spring({frame: lf, fps: FPS, durationInFrames: 10, config: {mass: 0.55, stiffness: 240, damping: 14}});
  const x = exit ? interpolate(lf, [dur - 6, dur], [0, 1], cl) : 0;
  const op = interpolate(lf, [-2, 0], [0, 1], cl) * (1 - x);
  const sc = interpolate(e, [0, 1], [0.72, 1.0]) * (1 - 0.06 * x);
  const y = interpolate(e, [0, 1], [54, 0]) + x * 14;
  const burst = interpolate(lf, [0, 3, 10], [1.8, 1.8, 1], cl);
  const lines = text.split('\n'); const longest = Math.max(...lines.map((l) => l.length));
  const fs = longest > 9 ? 150 : longest > 6 ? 175 : 200;
  const base: React.CSSProperties = {fontFamily: 'Anton', fontSize: fs, lineHeight: 0.86, letterSpacing: '-0.01em', textAlign: 'center', whiteSpace: 'pre', margin: 0, textTransform: 'uppercase'};
  const D = 8;
  return (
    <div style={{position: 'relative', opacity: op, transform: `translateY(${y}px) scale(${sc})`}}>
      <div style={{...base, position: 'absolute', inset: 0, color, opacity: 0.35 * burst, filter: 'blur(18px)', transform: 'scale(1.03)'}}>{text}</div>
      <div style={{...base, position: 'absolute', inset: 0, color, opacity: 0.14 * burst, filter: 'blur(42px)'}}>{text}</div>
      {Array.from({length: D}, (_, j) => D - j).map((d) => (
        <div key={d} style={{...base, position: 'absolute', left: d * 1.6, top: d * 1.8, color: shade(color, d > 6 ? 0.16 : 0.34), WebkitTextStroke: `2px ${shade(color, 0.08)}`}}>{text}</div>
      ))}
      <div style={{...base, position: 'relative', color, WebkitTextStroke: '3px #0d120c',
        backgroundImage: `linear-gradient(180deg, #ffffff 0%, ${color} 38%, ${shade(color, 0.78)} 100%)`, WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent',
        filter: `drop-shadow(0 0 ${14 * burst}px ${color})`}}>{text}</div>
    </div>
  );
};

const Keywords: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const i = KW.findIndex((k) => t >= k.at && t < k.until); if (i < 0) return null;
  const k = KW[i], lf = f - fr(k.at), dur = fr(k.until) - fr(k.at);
  if (!k.word && !k.conn) return null;
  const nxt = KW[i + 1]; const exit = !(nxt && nxt.cont && Math.abs(nxt.at - k.until) < 0.01) && !(nxt && nxt.word && !k.word);
  // connector: animates only when it first appears
  let c0 = i; while (c0 > 0 && KW[c0].cont) c0--;
  const clf = f - fr(KW[c0].at);
  const cq = interpolate(clf, [0, 5], [0, 1], {...cl, easing: Easing.out(Easing.cubic)});
  const cx = exit ? interpolate(lf, [dur - 6, dur], [0, 1], cl) : 0;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 0, width: W, top: 1000, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
        {k.conn && (
          <div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 56, color: '#fff', marginBottom: 12, letterSpacing: 0.5,
            textShadow: '0 2px 6px rgba(0,0,0,.9), 0 0 18px rgba(0,0,0,.6)', opacity: cq * (1 - cx), transform: `translateY(${(1 - cq) * 18}px)`}}>{k.conn}</div>
        )}
        {k.word && <Word key={i} text={k.word} color={k.color} lf={lf} dur={dur} exit={exit} />}
      </div>
    </AbsoluteFill>
  );
};

// ---------- end card ----------
const EndCard: React.FC = () => {
  const f = useCurrentFrame(); const lf = f - fr(plan.end_pic);
  const q = interpolate(lf, [0, 12], [0, 1], {...cl, easing: Easing.out(Easing.cubic)});
  return (
    <AbsoluteFill style={{background: `rgba(0,0,0,${0.62 * q})`}}>
      <div style={{position: 'absolute', left: 0, width: W, top: 760, display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
        <div style={{fontFamily: 'Inter', fontWeight: 600, fontSize: 46, color: '#fff', marginBottom: 14, opacity: q, textShadow: '0 2px 8px #000'}}>Doctor Doom (Doomsday)</div>
        <Word text={'ENTERS THE\nCONTEST'} color="#FFD16D" lf={lf} dur={999} exit={false} />
        <div style={{marginTop: 70, fontFamily: 'Anton', fontSize: 64, letterSpacing: 14, color: '#d9ffb0', opacity: interpolate(lf, [14, 26], [0, 0.9], cl)}}>#MCOC</div>
      </div>
    </AbsoluteFill>
  );
};

const Streak: React.FC = () => {
  const f = useCurrentFrame(); const [a, b] = (plan as any).streak as number[];
  if (f < fr(a) - 3 || f >= fr(b)) return null;
  if (f < fr(a)) return <AbsoluteFill style={{background: '#fff', opacity: 0.55}} />;
  const q = (f - fr(a)) / (fr(b) - fr(a));
  const w = interpolate(q, [0, 0.15, 1], [W * 1.1, W * 0.95, 30], {...cl, easing: Easing.in(Easing.cubic)});
  const op = interpolate(q, [0, 0.8, 1], [1, 1, 0], cl);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <div style={{position: 'absolute', left: W / 2 - w / 2, top: H / 2 - 4, width: w, height: 8, borderRadius: 4, opacity: op,
        background: 'linear-gradient(90deg, rgba(255,240,200,0), #fff6dc 18%, #ffffff 50%, #fff6dc 82%, rgba(255,240,200,0))',
        boxShadow: '0 0 26px 8px rgba(255,236,190,.85), 0 0 90px 26px rgba(255,200,120,.35)'}} />
    </AbsoluteFill>
  );
};
const Lower: React.FC = () => {
  const f = useCurrentFrame(); const L = (plan as any).lower as {at: number; text: string};
  if (f < fr(L.at)) return null;
  const q = interpolate(f - fr(L.at), [0, 10], [0, 1], {...cl, easing: Easing.out(Easing.cubic)});
  return (
    <div style={{position: 'absolute', left: 0, width: W, top: 1560, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: q, transform: `translateY(${(1 - q) * 24}px)`}}>
      <div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 40, color: '#fff', textShadow: '0 2px 10px rgba(0,0,0,.95)'}}>{L.text}</div>
      <div style={{width: 520 * q, height: 4, marginTop: 14, background: '#A7F13A', boxShadow: '0 0 16px #A7F13A'}} />
      <div style={{marginTop: 14, fontFamily: 'Anton', fontSize: 50, letterSpacing: 12, color: '#d9ffb0', textShadow: '0 0 14px rgba(167,241,58,.6)'}}>#MCOC</div>
    </div>
  );
};
const Grain: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'overlay', opacity: 0.07}}>
      <svg width={W} height={H}><filter id="ugr"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={f % 97} /><feColorMatrix type="saturate" values="0" /></filter>
        <rect width={W} height={H} filter="url(#ugr)" /></svg>
    </AbsoluteFill>
  );
};

export const Uad: React.FC = () => {
  const f = useCurrentFrame();
  const endPic = fr(plan.end_pic);
  const sh = fxK(f, 'shake').v, rgb = fxK(f, 'rgb').v, fl = fxK(f, 'flash'), zm = fxK(f, 'zoom').v;
  const sx = sh ? (random('x' + f) - 0.5) * 30 * sh : 0, sy = sh ? (random('y' + f) - 0.5) * 30 * sh : 0, sr = sh ? (random('r' + f) - 0.5) * 1.2 * sh : 0;
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <AbsoluteFill style={{transform: sh || zm ? `translate(${sx}px,${sy}px) rotate(${sr}deg) scale(${1 + 0.02 * sh + 0.09 * zm * zm})` : undefined,
        filter: rgb ? `drop-shadow(${8 * rgb}px 0 0 rgba(255,0,60,.55)) drop-shadow(${-8 * rgb}px 0 0 rgba(0,255,230,.55))` : undefined}}>
        {SH.map((s, i) => (
          <Sequence key={i} from={fr(s.at)} durationInFrames={fr(s.at + s.dur) - fr(s.at)}>
            <ShotL i={i} whip={!!s.whip} />
          </Sequence>
        ))}
        <AbsoluteFill style={{pointerEvents: 'none', background: 'radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 58%, rgba(0,0,0,.42) 100%)'}} />
        {f < endPic && <Keywords />}
        {f >= endPic && <EndCard />}
        <Lower />
      </AbsoluteFill>
      
      {fl.v > 0 && <AbsoluteFill style={{background: fl.c || '#fff', opacity: 0.42 * fl.v, mixBlendMode: 'screen'}} />}
      <Streak />
      <Grain />
      <Header />
      <Audio src={staticFile(plan.mix)} />
    </AbsoluteFill>
  );
};
