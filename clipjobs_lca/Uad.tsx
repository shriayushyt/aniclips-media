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
  new FontFace('Mont', `url(${staticFile('fonts/montserrat-latin-800-normal.woff2')})`, {weight: '800'}).load(),
  new FontFace('Mont', `url(${staticFile('fonts/montserrat-latin-900-italic.woff2')})`, {weight: '900', style: 'italic'}).load(),
  new FontFace('Mont', `url(${staticFile('fonts/montserrat-latin-900-normal.woff2')})`, {weight: '900'}).load(),
  new FontFace('Orb', `url(${staticFile('fonts/orbitron-latin-900-normal.woff2')})`, {weight: '900'}).load(),
  new FontFace('Marker', `url(${staticFile('fonts/permanent-marker-latin-400-normal.woff2')})`).load(),
  new FontFace('RCond', `url(${staticFile('fonts/roboto-condensed-latin-300-normal.woff2')})`, {weight: '300'}).load(),
  new FontFace('Bebas', `url(${staticFile('fonts/bebas-neue-latin-400-normal.woff2')})`).load(),
]).then((fs) => { fs.forEach((f) => (document as any).fonts.add(f)); continueRender(fh); });

type Shot = {at: number; dur: number; whip?: number};
type Kw = {at: number; until: number; conn: string; word: string; color: string; cont: boolean; style?: string};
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
      {(SH[i] as any).win ? (
        <div style={{position: 'absolute', left: 0, top: (SH[i] as any).win[0], width: W, height: (SH[i] as any).win[1] - (SH[i] as any).win[0], overflow: 'hidden',
          boxShadow: '0 0 0 3px rgba(255,255,255,.9), 0 20px 60px rgba(0,0,0,.8)'}}>
          <OffthreadVideo src={staticFile(`${plan.dir}/${String(i).padStart(2, '0')}.mp4`)} muted style={{width: '100%', height: '100%'}} />
        </div>
      ) : <OffthreadVideo src={staticFile(`${plan.dir}/${String(i).padStart(2, '0')}.mp4`)} muted />}
    </AbsoluteFill>
  );
};

// ---------- header bar (quoted chapter title) ----------
const Header: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  let cur = HD[0], idx = 0; HD.forEach((h, i) => { if (t >= h.at) { cur = h; idx = i; } });
  const q = interpolate(f, [fr(cur.at), fr(cur.at) + 8], [0, 1], {...cl, easing: Easing.out(Easing.cubic)});
  const first = cur.at === 0;
  if (!cur.text) return null;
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

// ---------- reference caption styles ----------
// neon  = small white boxed label + wide italic techno word, neon outline + glow + underline bar
// typer = condensed gold-orange letters revealed one by one in random order + caret + watermark
// fire  = small wide white caps over big black-italic word with orange->yellow fire gradient + glow
// foil  = gold-foil textured heavy condensed text, left-aligned lower-left
// chev  = small white line, then big yellow italic word with >> chevrons and dotted underline, left-aligned
const pop = (lf: number) => spring({frame: lf, fps: FPS, durationInFrames: 9, config: {mass: 0.5, stiffness: 260, damping: 15}});
const fitFs = (t: string, maxW: number, k: number, cap: number) => Math.min(cap, Math.floor(maxW / (Math.max(...t.split('\n').map((l) => l.length)) * k)));
const Caret: React.FC<{f: number; h: number; c?: string}> = ({f, h, c = '#fff'}) => (
  <span style={{display: 'inline-block', width: Math.max(4, h * 0.06), height: h, background: c, marginLeft: h * 0.08, opacity: Math.floor(f / 9) % 2 ? 0 : 1, verticalAlign: 'middle'}} />
);

const Neon: React.FC<{k: Kw; lf: number; clf: number; out: number}> = ({k, lf, clf, out}) => {
  const e = pop(lf), lq = pop(clf);
  const fs = fitFs(k.word, W - 120, 0.82, 150);
  const g = k.color;
  return (
    <div style={{position: 'absolute', left: 0, width: W, top: (k as any).y ?? 1040, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: 1 - out}}>
      {k.conn && <div style={{fontFamily: 'Mont', fontWeight: 800, fontSize: 40, letterSpacing: 6, color: '#0b0b0b', background: '#fff', padding: '6px 18px 4px', textTransform: 'uppercase',
        transform: `scaleX(${lq})`, marginBottom: 18, boxShadow: '0 0 18px rgba(255,255,255,.35)'}}>{k.conn}</div>}
      {k.word && <div style={{position: 'relative', transform: `skewX(-10deg) scale(${interpolate(e, [0, 1], [1.35, 1])})`, opacity: e}}>
        <div style={{fontFamily: 'Orb', fontWeight: 900, fontSize: fs, lineHeight: 1, letterSpacing: 4, whiteSpace: 'pre', textAlign: 'center',
          color: 'rgba(8,14,6,.55)', WebkitTextStroke: `${fs * 0.035}px ${g}`,
          filter: `drop-shadow(0 0 6px ${g}) drop-shadow(0 0 22px ${g}) drop-shadow(0 0 48px ${g}88)`}}>{k.word}</div>
        <div style={{height: 12, marginTop: 14, background: g, width: `${interpolate(lf, [3, 13], [0, 100], cl)}%`, boxShadow: `0 0 18px ${g}, 0 0 40px ${g}`, marginLeft: 'auto', marginRight: 'auto'}} />
      </div>}
    </div>
  );
};

const Typer: React.FC<{k: Kw; lf: number; clf: number; out: number; f: number}> = ({k, lf, clf, out, f}) => {
  const word = k.word.toUpperCase();
  const fs = fitFs(word, W - 140, 0.46, 260);
  const order = word.split('').map((_, j) => j).sort((a, b) => random(word + a) - random(word + b));
  const shown = new Set(order.slice(0, Math.floor(lf / 1.5) + 1));
  const cn = k.conn.toUpperCase(), cshown = Math.min(cn.length, Math.floor(clf / 1.2) + 1);
  return (
    <div style={{position: 'absolute', left: 0, width: W, top: (k as any).y ?? 980, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: 1 - out}}>
      {k.conn && <div style={{fontFamily: 'Bebas', fontSize: 96, letterSpacing: 4, color: '#fff', textShadow: '0 3px 10px rgba(0,0,0,.9)', whiteSpace: 'pre'}}>
        {cn.slice(0, cshown)}{!k.word && <Caret f={f} h={78} />}</div>}
      {k.word && <div style={{fontFamily: 'Bebas', fontSize: fs, lineHeight: 0.92, letterSpacing: 2, whiteSpace: 'pre', textAlign: 'center',
        backgroundImage: 'linear-gradient(180deg,#fff3b0 0%,#ffc43a 40%,#ff7a12 100%)', WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent',
        filter: 'drop-shadow(0 4px 0 #5a2200) drop-shadow(0 0 20px rgba(255,140,20,.55))'}}>
        {word.split('').map((ch, j) => <span key={j} style={{opacity: shown.has(j) || ch === ' ' ? 1 : 0}}>{ch}</span>)}
        <span style={{WebkitTextFillColor: '#fff'}}><Caret f={f} h={fs * 0.7} /></span></div>}
      <div style={{marginTop: 18, fontFamily: 'Mont', fontWeight: 800, fontSize: 30, letterSpacing: 6, color: 'rgba(255,255,255,.85)', textShadow: '0 2px 6px #000'}}>| #MCOC</div>
    </div>
  );
};

const Fire: React.FC<{k: Kw; lf: number; clf: number; out: number}> = ({k, lf, clf, out}) => {
  const e = pop(lf), cq = interpolate(clf, [0, 6], [0, 1], {...cl, easing: Easing.out(Easing.cubic)});
  const fs = fitFs(k.word, W - 110, 0.78, 200);
  const burst = interpolate(lf, [0, 4, 12], [1.7, 1.7, 1], cl);
  return (
    <div style={{position: 'absolute', left: 0, width: W, top: (k as any).y ?? 1010, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: 1 - out}}>
      {k.conn && <div style={{fontFamily: 'Mont', fontWeight: 800, fontSize: 46, letterSpacing: 9, color: '#fff', textTransform: 'uppercase', opacity: cq,
        transform: `translateY(${(1 - cq) * 16}px)`, textShadow: '0 2px 8px rgba(0,0,0,.95)', marginBottom: 6}}>{k.conn}</div>}
      {k.word && <div style={{fontFamily: 'Mont', fontWeight: 900, fontStyle: 'italic', fontSize: fs, lineHeight: 1.0, letterSpacing: -2, whiteSpace: 'pre', textAlign: 'center',
        backgroundImage: 'linear-gradient(180deg,#fff6a8 0%,#ffd21f 30%,#ff8a00 62%,#e02b00 100%)', WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent',
        WebkitTextStroke: '3px #1a0500', transform: `scale(${interpolate(e, [0, 1], [0.7, 1])})`, opacity: interpolate(lf, [-1, 1], [0, 1], cl),
        filter: `drop-shadow(0 6px 0 #2a0800) drop-shadow(0 0 ${16 * burst}px rgba(255,120,0,.8)) drop-shadow(0 0 ${40 * burst}px rgba(255,60,0,.45))`}}>{k.word}</div>}
    </div>
  );
};

const Foil: React.FC<{k: Kw; lf: number; clf: number; out: number}> = ({k, lf, clf, out}) => {
  const e = pop(lf), cq = interpolate(clf, [0, 6], [0, 1], cl);
  const fs = fitFs(k.word, W - 150, 0.5, 230);
  const sweep = interpolate(lf, [0, 24], [-60, 160], cl);
  return (
    <div style={{position: 'absolute', left: 80, width: W - 140, top: (k as any).y ?? 1060, opacity: 1 - out}}>
      {k.conn && <div style={{fontFamily: 'Mont', fontWeight: 800, fontSize: 44, letterSpacing: 4, color: '#fff', textTransform: 'uppercase', opacity: cq, textShadow: '0 2px 8px #000'}}>{k.conn}</div>}
      {k.word && <div style={{fontFamily: 'Anton', fontSize: fs, lineHeight: 0.9, whiteSpace: 'pre', textTransform: 'uppercase',
        backgroundImage: `linear-gradient(100deg, transparent ${sweep - 12}%, rgba(255,255,255,.95) ${sweep}%, transparent ${sweep + 12}%), linear-gradient(180deg,#fff1b8 0%,#e8b64a 22%,#9c6a12 48%,#f6d77a 63%,#b07a1c 82%,#6b4407 100%)`,
        WebkitBackgroundClip: 'text', backgroundClip: 'text', WebkitTextFillColor: 'transparent', WebkitTextStroke: '2px #3a2402',
        transform: `translateX(${interpolate(e, [0, 1], [-80, 0])}px)`, opacity: e,
        filter: 'drop-shadow(0 5px 0 #2b1a00) drop-shadow(0 0 18px rgba(255,200,80,.35))'}}>{k.word}</div>}
    </div>
  );
};

const Chev: React.FC<{k: Kw; lf: number; clf: number; out: number}> = ({k, lf, clf, out}) => {
  const e = pop(lf), cq = interpolate(clf, [0, 6], [0, 1], cl);
  const fs = fitFs(k.word, W - 260, 0.74, 170);
  return (
    <div style={{position: 'absolute', left: 70, width: W - 120, top: (k as any).y ?? 1040, opacity: 1 - out}}>
      {k.conn && <div style={{fontFamily: 'Mont', fontWeight: 800, fontSize: 50, color: '#fff', opacity: cq, transform: `translateX(${(1 - cq) * -30}px)`, textShadow: '0 2px 8px #000', marginBottom: 4}}>{k.conn}</div>}
      {k.word && <div style={{display: 'flex', alignItems: 'center', opacity: e, transform: `translateX(${interpolate(e, [0, 1], [-120, 0])}px)`}}>
        <div style={{fontFamily: 'Mont', fontWeight: 900, fontStyle: 'italic', fontSize: fs * 0.62, color: '#ffd21f', marginRight: 16, letterSpacing: -12,
          opacity: 0.5 + 0.5 * Math.abs(Math.sin(lf / 4)), filter: 'drop-shadow(0 0 10px rgba(255,210,31,.7))'}}>{'>>'}</div>
        <div>
          <div style={{fontFamily: 'Mont', fontWeight: 900, fontStyle: 'italic', fontSize: fs, lineHeight: 1, letterSpacing: -2, whiteSpace: 'pre', color: '#ffd21f',
            WebkitTextStroke: '2px #1d1400', filter: 'drop-shadow(0 5px 0 #000) drop-shadow(0 0 16px rgba(255,200,0,.45))'}}>{k.word}</div>
          <div style={{height: 10, marginTop: 10, width: `${interpolate(lf, [2, 12], [0, 100], cl)}%`, backgroundImage: 'radial-gradient(circle, #ffd21f 45%, transparent 50%)', backgroundSize: '22px 10px'}} />
        </div>
      </div>}
    </div>
  );
};

const Keywords: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const i = KW.findIndex((k) => t >= k.at && t < k.until); if (i < 0) return null;
  const k = KW[i], lf = f - fr(k.at), dur = fr(k.until) - fr(k.at);
  if (!k.word && !k.conn) return null;
  const nxt = KW[i + 1]; const exit = !(nxt && nxt.cont && Math.abs(nxt.at - k.until) < 0.01) && !(nxt && nxt.word && !k.word && nxt.conn === k.conn);
  let c0 = i; while (c0 > 0 && KW[c0].cont) c0--;
  const clf = f - fr(KW[c0].at);
  const out = exit ? interpolate(lf, [dur - 5, dur], [0, 1], cl) : 0;
  const st = k.style || 'fire';
  const p = {k, lf, clf, out};
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      {st === 'neon' && <Neon {...p} />}
      {st === 'typer' && <Typer {...p} f={f} />}
      {st === 'fire' && <Fire {...p} />}
      {st === 'foil' && <Foil {...p} />}
      {st === 'chev' && <Chev {...p} />}
    </AbsoluteFill>
  );
};


// ---------- lyric-edit look (ref DgnXPjcIRnh): thin typed line + green key word, huge marker flash words ----------
type Cap = {at: number; end: number; text: string; keys: {w: string; at: number}[]};
type Mark = {at: number; w: string; d: number; inv: boolean; green: boolean};
const CAPS = ((plan as any).caps ?? []) as Cap[];
const MARKS = ((plan as any).marks ?? []) as Mark[];
const wordTimes = (c: Cap) => {
  const ws = c.text.split(' '); const anc: [number, number][] = [[0, c.at]];
  c.keys.forEach((k) => { const j = ws.findIndex((w, n) => n >= anc[anc.length - 1][0] && w.replace(/[^a-z]/g, '') === k.w); if (j > 0) anc.push([j, k.at - 0.05]); });
  anc.push([ws.length, c.end - 0.3]);
  return ws.map((_, j) => { let a = anc[0], b = anc[anc.length - 1]; for (let q = 0; q < anc.length - 1; q++) if (j >= anc[q][0] && j <= anc[q + 1][0]) { a = anc[q]; b = anc[q + 1]; break; }
    return b[0] === a[0] ? a[1] : a[1] + (b[1] - a[1]) * (j - a[0]) / (b[0] - a[0]); });
};
const Caps: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const c = CAPS.find((x) => t >= x.at && t < x.end); if (!c) return null;
  if (MARKS.some((m) => t >= m.at && t < m.at + m.d)) return null;
  const ws = c.text.split(' '); const tm = wordTimes(c);
  const keys = new Set(c.keys.map((k) => k.w));
  const out = interpolate(t, [c.end - 0.12, c.end], [1, 0], cl);
  return (
    <div style={{position: 'absolute', left: 60, width: W - 120, top: H * 0.5 - 40, textAlign: 'center', opacity: out,
      fontFamily: 'RCond', fontWeight: 300, fontSize: 56, letterSpacing: 0.3, color: '#f4f4f4',
      textShadow: '0 0 6px rgba(0,0,0,.85), 0 2px 3px rgba(0,0,0,.9)'}}>
      {ws.map((w, j) => {
        const n = Math.max(0, Math.min(w.length, Math.floor((t - tm[j]) / 0.03) + 1)); if (t < tm[j]) return null;
        const key = keys.has(w.replace(/[^a-z]/g, ''));
        return <span key={j} style={{color: key ? '#3BE05A' : undefined}}>{w.slice(0, n)}{n < w.length ? '' : ' '}</span>;
      })}
    </div>
  );
};
const Marks: React.FC = () => {
  const f = useCurrentFrame();
  const m = MARKS.find((x) => f >= fr(x.at) && f < fr(x.at + x.d)); if (!m) return null;
  const lf = f - fr(m.at); const j = MARKS.indexOf(m);
  const sc = interpolate(lf, [0, 3], [1.18, 1], {...cl, easing: Easing.out(Easing.cubic)});
  const fs = Math.min(330, Math.floor((W - 160) / (m.w.length * 0.86)));
  const col = m.inv ? '#2a2a2a' : m.green ? '#3BE05A' : '#ffffff';
  const sh = m.inv ? 'rgba(0,0,0,.35)' : m.green ? '#ffffff' : 'rgba(20,20,20,.75)';
  return (
    <AbsoluteFill style={{pointerEvents: 'none', alignItems: 'center', justifyContent: 'center', background: m.inv ? 'rgba(255,255,255,.96)' : undefined}}>
      <div style={{fontFamily: 'Marker', fontSize: fs, lineHeight: 1, color: col, transform: `rotate(${(j % 2 ? 1 : -1) * 4}deg) scale(${sc})`,
        textShadow: `${fs * 0.035}px ${fs * 0.035}px 0 ${sh}`, letterSpacing: 4}}>{m.w}</div>
    </AbsoluteFill>
  );
};


// ---------- chapter plates (cover the source's burned labels between game window and comic panel) ----------
type Plate = {at: number; until: number; sp: number; label: string; title: string};
const PLATES = ((plan as any).plates ?? []) as Plate[];
const Plates: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const i = PLATES.findIndex((p) => t >= p.at && t < p.until); if (i < 0) return null;
  const p = PLATES[i]; let j = i; while (j > 0 && PLATES[j - 1].sp === p.sp && Math.abs(PLATES[j - 1].until - PLATES[j].at) < 0.01) j--;
  const lf = f - fr(PLATES[j].at); const e = pop(lf);
  const reveal = Math.min(p.title.length, Math.floor(lf / 1.3) + 1);
  const R = '#FF2A3A';
  return (
    <div style={{position: 'absolute', left: 0, top: 776, width: W, height: 240, background: 'linear-gradient(180deg, #050505 0%, #0b0204 50%, #050505 100%)',
      borderTop: `3px solid ${R}`, borderBottom: `3px solid ${R}`, boxShadow: `0 0 30px ${R}88, 0 0 80px #000`, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
      <div style={{fontFamily: 'Mont', fontWeight: 800, fontSize: 30, letterSpacing: 7, color: '#0b0b0b', background: '#fff', padding: '5px 16px 3px', transform: `scaleX(${e})`, marginBottom: 14}}>{p.label}</div>
      <div style={{fontFamily: 'Orb', fontWeight: 900, fontSize: Math.min(64, Math.floor((W - 90) / (p.title.length * 0.86))), letterSpacing: 3, whiteSpace: 'nowrap', color: '#ff4656',
        WebkitTextStroke: '1.5px #2a0006', transform: 'skewX(-8deg)', filter: `drop-shadow(0 0 6px ${R}) drop-shadow(0 0 20px ${R})`}}>
        {p.title.slice(0, reveal)}<span style={{opacity: 0}}>{p.title.slice(reveal)}</span></div>
    </div>
  );
};


// ---------- designed background behind windowed (16:9) shots + notes under the window ----------
const BGS = ((plan as any).bgs ?? []) as {at: number; until: number; color: string; num: string}[];
const NOTES = ((plan as any).notes ?? []) as {at: number; until: number; text: string; color: string}[];
const Bg: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const b = BGS.find((x) => t >= x.at && t < x.until); if (!b) return null;
  const lf = f - fr(b.at);
  return (
    <AbsoluteFill style={{background: `radial-gradient(ellipse at 50% 48%, ${b.color}55 0%, #0a0a12 55%, #020204 100%)`}}>
      <AbsoluteFill style={{opacity: 0.18, background: `repeating-linear-gradient(115deg, transparent 0 38px, ${b.color}33 38px 40px)`, transform: `translateX(${(lf * 1.2) % 80}px)`}} />
      <div style={{position: 'absolute', left: 0, width: W, top: 1240, textAlign: 'center', fontFamily: 'Anton', fontSize: 640, lineHeight: 1, color: 'transparent',
        WebkitTextStroke: `4px ${b.color}`, opacity: 0.3, transform: `scale(${interpolate(lf, [0, 40], [1.12, 1], {...cl, easing: Easing.out(Easing.cubic)})})`}}>{b.num}</div>
      <div style={{position: 'absolute', left: 0, width: W, top: 1500, display: BGS.length > 1 ? 'flex' : 'none', justifyContent: 'center', gap: 26}}>
        {BGS.map((x, j) => { const on = x.num === b.num, done = parseInt(x.num) < parseInt(b.num);
          return <div key={j} style={{width: on ? 120 : 64, height: 64, borderRadius: 32, display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontFamily: 'Anton', fontSize: 40, color: on ? '#0a0a0a' : '#fff', background: on ? x.color : done ? `${x.color}66` : 'rgba(255,255,255,.08)',
            border: `2px solid ${x.color}`, boxShadow: on ? `0 0 24px ${x.color}` : undefined}}>{x.num}</div>; })}
      </div>
    </AbsoluteFill>
  );
};
const Notes: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const n = NOTES.find((x) => t >= x.at && t < x.until); if (!n) return null;
  const q = interpolate(f - fr(n.at), [0, 8], [0, 1], {...cl, easing: Easing.out(Easing.cubic)});
  return <div style={{position: 'absolute', left: 0, width: W, top: 1300, textAlign: 'center', fontFamily: 'Mont', fontWeight: 800, fontSize: 52, color: '#fff', opacity: q,
    transform: `translateY(${(1 - q) * 20}px)`, textShadow: `0 0 18px ${n.color}, 0 2px 6px #000`}}>{n.text}</div>;
};

// ---------- drop: radial speed-line burst + floating picture-in-picture insets ----------
const Burst: React.FC = () => {
  const f = useCurrentFrame(); const B = ((plan as any).burst ?? []) as number[][];
  const b = B.find(([a, d]) => f >= fr(a) && f < fr(a + d)); if (!b) return null;
  const q = (f - fr(b[0])) / (fr(b[0] + b[1]) - fr(b[0]));
  const op = interpolate(q, [0, 0.08, 0.7, 1], [0, 0.85, 0.6, 0], cl);
  const rays = Array.from({length: 48}, (_, j) => { const a0 = j * 7.5 + random('ray' + j) * 3; return `rgba(255,${140 + Math.round(random('c' + j) * 80)},0,.9) ${a0}deg ${a0 + 1.6 + random('w' + j) * 1.8}deg, transparent ${a0 + 3.6}deg ${a0 + 7.5}deg`; }).join(',');
  return (
    <AbsoluteFill style={{pointerEvents: 'none', opacity: op, mixBlendMode: 'screen'}}>
      <AbsoluteFill style={{background: `conic-gradient(from ${f * 2}deg at 50% 52%, ${rays})`, WebkitMaskImage: 'radial-gradient(circle at 50% 52%, transparent 16%, #000 48%)',
        transform: `scale(${1 + q * 0.25})`}} />
      <AbsoluteFill style={{background: 'radial-gradient(circle at 50% 52%, rgba(255,150,20,.0) 20%, rgba(255,90,0,.35) 75%)'}} />
    </AbsoluteFill>
  );
};
const Pip: React.FC = () => {
  const f = useCurrentFrame(); const PP = ((plan as any).pip ?? []) as {at: number; d: number; src: number; x: number; y: number; w: number; h: number}[];
  return (<>{PP.map((p, j) => {
    if (f < fr(p.at) || f >= fr(p.at + p.d)) return null;
    let si = 0; SH.forEach((s: any, n) => { if (Math.abs(s.t - p.src) < Math.abs((SH as any)[si].t - p.src)) si = n; });
    const s: any = SH[si]; const lf = f - fr(p.at); const e = pop(lf);
    const out = interpolate(lf, [fr(p.d) - 5, fr(p.d)], [0, 1], cl);
    return (
      <div key={j} style={{position: 'absolute', left: p.x, top: p.y + Math.sin(lf / 6) * 10, width: p.w, height: p.h, overflow: 'hidden', border: '6px solid #fff',
        boxShadow: '0 0 0 3px #ff8a00, 0 18px 40px rgba(0,0,0,.7)', transform: `rotate(${j ? 4 : -5}deg) scale(${e * (1 - out * 0.3)})`, opacity: 1 - out}}>
        <Sequence from={fr(p.at)} layout="none">
          <OffthreadVideo src={staticFile(`${plan.dir}/${String(si).padStart(2, '0')}.mp4`)} muted startFrom={Math.max(0, fr(p.src - s.t))}
            style={{width: p.w, height: p.w * 16 / 9, marginTop: -(p.w * 16 / 9 - p.h) / 2}} />
        </Sequence>
      </div>);
  })}</>);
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
        <Bg />
        {SH.map((s, i) => (
          <Sequence key={i} from={fr(s.at)} durationInFrames={fr(s.at + s.dur) - fr(s.at)}>
            <ShotL i={i} whip={!!s.whip} />
          </Sequence>
        ))}
        <AbsoluteFill style={{pointerEvents: 'none', background: 'radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 58%, rgba(0,0,0,.42) 100%)'}} />
        <Burst />
        <Pip />
        {f < endPic && <Keywords />}
        <Plates />
        <Notes />
        <Caps />
        <Marks />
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
