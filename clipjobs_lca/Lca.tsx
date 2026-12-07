import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, staticFile, useCurrentFrame, interpolate, Easing, continueRender, delayRender, random} from 'remotion';
import plan from './plan.json';

const FPS = plan.fps;
const W = plan.W, H = plan.H;
const T = plan.t as Record<string, number>;
const fr = (s: number) => Math.round(s * FPS);
const cl = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};

const fh = delayRender('fonts');
Promise.all([
  new FontFace('Cinzel', `url(${staticFile('fonts/cinzel-latin-700-normal.woff2')})`, {weight: '700'}).load(),
  new FontFace('Cinzel', `url(${staticFile('fonts/cinzel-latin-800-normal.woff2')})`, {weight: '800'}).load(),
  new FontFace('Cinzel', `url(${staticFile('fonts/cinzel-latin-600-normal.woff2')})`, {weight: '600'}).load(),
  new FontFace('Oswald', `url(${staticFile('fonts/oswald-latin-500-normal.woff2')})`, {weight: '500'}).load(),
  new FontFace('Oswald', `url(${staticFile('fonts/oswald-latin-300-normal.woff2')})`, {weight: '300'}).load(),
]).then((fs) => { fs.forEach((f) => (document as any).fonts.add(f)); continueRender(fh); });

const GOLD_TEXT: React.CSSProperties = {
  background: 'linear-gradient(180deg, #fff3d0 0%, #f0cf86 42%, #b9853a 78%, #8a5a22 100%)',
  WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent',
  filter: 'drop-shadow(0 0 18px rgba(255,190,90,.35)) drop-shadow(0 3px 6px rgba(0,0,0,.6))',
};
const BG = 'radial-gradient(ellipse at 50% 42%, #2a1a0b 0%, #140c05 55%, #060402 100%)';

// ---------- gold dust ----------
const Dust: React.FC<{n?: number; seed?: string; op?: number; dx?: number; rise?: number}> = ({n = 150, seed = 'd', op = 1, dx = 0, rise = 18}) => {
  const f = useCurrentFrame(); const t = f / FPS;
  return (
    <AbsoluteFill style={{opacity: op, pointerEvents: 'none'}}>
      {Array.from({length: n}).map((_, i) => {
        const r = (k: string) => random(`${seed}${i}${k}`);
        const z = 0.3 + r('z') * 0.7;
        const x = ((r('x') * (W + 200) + dx * z) % (W + 200) + (W + 200)) % (W + 200) - 100;
        const y = ((r('y') * (H + 100) - t * rise * z * 3) % (H + 100) + (H + 100)) % (H + 100) - 50;
        const s = 1.5 + r('s') * 5 * z;
        const tw = 0.35 + 0.65 * Math.abs(Math.sin(t * (1 + r('w') * 3) + r('p') * 6.28));
        return <div key={i} style={{position: 'absolute', left: x, top: y, width: s, height: s, borderRadius: '50%',
          background: 'radial-gradient(circle, #fff1c4 0%, #f2c66d 40%, rgba(242,198,109,0) 72%)',
          opacity: tw * z, boxShadow: z > 0.85 ? `0 0 ${s * 2}px rgba(255,200,110,.7)` : undefined}} />;
      })}
    </AbsoluteFill>
  );
};

// ---------- intro: gold timeline of Doom's eras ----------
const SP = 1150;           // world spacing between cards
const Intro: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const cards = plan.cards as any[];
  // camera x: whip to the next card over the last 0.30 s of each segment
  let cx = 0, vel = 0;
  cards.forEach((c, i) => {
    if (i === cards.length - 1) return;
    const a = c.end - 0.30, b = c.end;
    const p = interpolate(t, [a, b], [0, 1], {...cl, easing: Easing.inOut(Easing.cubic)});
    cx += p * SP;
    if (t > a && t < b) vel = Math.sin(((t - a) / 0.30) * Math.PI);
  });
  cx += interpolate(t, [0, 7], [0, 60]);           // slow drift
  const zoom = interpolate(t, [0, 0.1], [1.25, 1], {...cl, easing: Easing.out(Easing.cubic)});
  const zblur = interpolate(t, [0, 0.1], [12, 0], cl);
  const fadeOut = interpolate(t, [T.streak - 0.18, T.streak], [1, 0], cl);
  return (
    <AbsoluteFill style={{background: BG, opacity: fadeOut}}>
      <Dust n={170} seed="i" dx={-cx * 0.25} />
      <AbsoluteFill style={{transform: `scale(${zoom})`, transformOrigin: `${W / 2}px 760px`, filter: vel > 0.02 || zblur > 0 ? `blur(${vel * 16 + zblur}px)` : undefined}}>
        <div style={{position: 'absolute', left: -cx, top: 0, width: SP * cards.length + 2000, height: H}}>
          {/* timeline */}
          <div style={{position: 'absolute', left: -1000, top: 178, width: SP * cards.length + 3000, height: 5,
            background: 'linear-gradient(90deg, rgba(240,200,120,.15), #f3cf85 20%, #fff0c0 50%, #f3cf85 80%, rgba(240,200,120,.15))',
            boxShadow: '0 0 18px rgba(255,200,110,.75), 0 0 40px rgba(255,170,60,.35)'}} />
          {cards.map((c, i) => {
            const x0 = W / 2 + i * SP;
            const on = t >= c.at - 0.1 && t < c.end + 0.1;
            const vert = !c.crop;
            const cw = vert ? 470 : 900, chh = vert ? 836 : 506;
            const ctop = vert ? 300 : 470;
            const nameIn = interpolate(t, [c.at + 0.25, c.at + 0.55], [0, 1], cl);
            return (
              <React.Fragment key={c.id}>
                <div style={{position: 'absolute', left: x0 - 17, top: 163, width: 34, height: 34, borderRadius: '50%',
                  background: 'radial-gradient(circle, #fffbe8 0%, #f6d48d 45%, #b8863c 100%)',
                  boxShadow: on ? '0 0 26px 8px rgba(255,210,120,.85)' : '0 0 10px rgba(255,210,120,.5)'}} />
                <div style={{position: 'absolute', left: x0 - 300, width: 600, top: 222, textAlign: 'center', fontFamily: 'Cinzel', fontWeight: 700,
                  fontSize: 50, letterSpacing: 10, ...GOLD_TEXT}}>{c.era}</div>
                <div style={{position: 'absolute', left: x0 - cw / 2, top: ctop, width: cw, height: chh, border: '5px solid #d9b26a',
                  boxShadow: '0 0 30px rgba(255,190,90,.45), 0 20px 60px rgba(0,0,0,.8)', overflow: 'hidden', background: '#000'}}>
                  <Sequence from={fr(Math.max(0, c.at - 0.35))} layout="none">
                    <OffthreadVideo src={staticFile(`${(plan as any).dir ?? 'shots'}/${c.id}.mp4`)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
                  </Sequence>
                  {((plan as any).alts ?? []).filter((x: any) => x.card === c.id).map((x: any) => (
                    <Sequence key={x.id} from={fr(x.at)} layout="none">
                      {(() => { const q = interpolate(t, [x.at, x.at + 0.167], [0, 1], {...cl, easing: Easing.out(Easing.cubic)}); return (<>
                      <svg width="0" height="0" style={{position: 'absolute'}}><filter id={`sw${x.id}`}><feGaussianBlur stdDeviation={`${(1 - q) * 30} 0`} /></filter></svg>
                      <AbsoluteFill style={{transform: `translateX(${(1 - q) * 100}%)`, filter: q < 1 ? `url(#sw${x.id})` : undefined}}><OffthreadVideo src={staticFile(`${(plan as any).dir ?? 'shots'}/${x.id}.mp4`)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} /></AbsoluteFill>
                      <AbsoluteFill style={{mixBlendMode: 'screen', opacity: 0.3 * Math.sin(q * Math.PI), background: 'linear-gradient(90deg, rgba(255,210,120,0) 20%, #ffe2a0 50%, rgba(255,210,120,0) 80%)', filter: 'blur(8px)'}} />
                      </>); })()}
                    </Sequence>
                  ))}
                </div>
                <div style={{position: 'absolute', left: x0 - 520, width: 1040, top: ctop + chh + 34, textAlign: 'center', fontFamily: 'Cinzel', fontWeight: 800,
                  fontSize: c.name.length > 14 ? 58 : 76, letterSpacing: 3, opacity: nameIn, ...GOLD_TEXT}}>{c.name}</div>
              </React.Fragment>
            );
          })}
        </div>
      </AbsoluteFill>
      <Hook />
    </AbsoluteFill>
  );
};

const Hook: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const a = (d: number) => interpolate(t, [d, d + 0.3], [0, 1], {...cl, easing: Easing.out(Easing.cubic)});
  const shine = interpolate(t, [0.6, 2.0], [-30, 130], cl);
  return (
    <div style={{position: 'absolute', top: 1450, left: 0, width: W, display: 'flex', flexDirection: 'column', alignItems: 'center', fontFamily: 'Cinzel'}}>
      <div style={{fontWeight: 700, fontSize: 46, letterSpacing: 14, opacity: a(0.05), ...GOLD_TEXT}}>THE ERAS OF</div>
      <div style={{position: 'relative', fontWeight: 800, fontSize: 100, letterSpacing: 4, lineHeight: 1.05, opacity: a(0.15),
        transform: `translateY(${(1 - a(0.15)) * 20}px)`, ...GOLD_TEXT,
        backgroundImage: `linear-gradient(105deg, rgba(255,255,255,0) ${shine - 12}%, rgba(255,255,240,.95) ${shine}%, rgba(255,255,255,0) ${shine + 12}%), linear-gradient(180deg, #fff3d0 0%, #f0cf86 42%, #b9853a 78%, #8a5a22 100%)`}}>DOCTOR DOOM</div>
      <div style={{fontWeight: 700, fontSize: 52, letterSpacing: 16, opacity: a(0.3), ...GOLD_TEXT}}>IN MCOC</div>
    </div>
  );
};

// ---------- light streak -> LIGHTS -> CAMERA (viewfinder + clapper) ----------
const Streak: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS - T.streak;
  const w = interpolate(t, [0, 0.35], [W, 8], {...cl, easing: Easing.in(Easing.cubic)});
  const op = interpolate(t, [0.25, 0.42], [1, 0], cl);
  return (
    <AbsoluteFill style={{background: '#030201'}}>
      <div style={{position: 'absolute', left: W / 2 - w / 2, top: H / 2 - 3, width: w, height: 6, borderRadius: 3, opacity: op,
        background: 'linear-gradient(90deg, rgba(255,200,120,0), #ffe2a8 20%, #fffaf0 50%, #ffe2a8 80%, rgba(255,200,120,0))',
        boxShadow: '0 0 24px 6px rgba(255,190,100,.8), 0 0 80px 20px rgba(255,150,50,.35)'}} />
    </AbsoluteFill>
  );
};

const Spot: React.FC<{k?: number}> = ({k = 1}) => (
  <AbsoluteFill>
    <div style={{position: 'absolute', left: W / 2 - 520, top: -40, width: 1040, height: 1500, opacity: 0.9 * k,
      clipPath: 'polygon(42% 0, 58% 0, 100% 100%, 0 100%)',
      background: 'linear-gradient(180deg, rgba(255,226,170,.55) 0%, rgba(255,200,130,.18) 55%, rgba(255,190,120,0) 100%)', filter: 'blur(26px)'}} />
    <div style={{position: 'absolute', left: W / 2 - 480, top: 1240, width: 960, height: 240, borderRadius: '50%', opacity: k,
      background: 'radial-gradient(ellipse, rgba(255,210,150,.33) 0%, rgba(255,190,120,0) 70%)'}} />
  </AbsoluteFill>
);

const Lights: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const inn = interpolate(t, [T.lights, T.lights + 0.16], [0, 1], cl);
  const push = interpolate(t, [T.push, T.cam], [0, 1], {...cl, easing: Easing.in(Easing.quad)});
  return (
    <AbsoluteFill style={{background: '#070402'}}>
      <AbsoluteFill style={{opacity: inn, transform: `scale(${1 + push * 1.4})`}}><Spot /></AbsoluteFill>
      <Dust n={70} seed="l" op={0.5 * inn} rise={8} />
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
        <div style={{fontFamily: 'Oswald', fontWeight: 500, fontSize: 170, letterSpacing: 46, paddingLeft: 46, opacity: inn * (1 - push),
          transform: `translateY(${(1 - inn) * 30}px) scale(${1 + push * 1.6})`, filter: `blur(${push * 6 + (1 - inn) * 6}px)`,
          background: 'linear-gradient(180deg, #f8e2b8 0%, #d6ad6c 60%, #9b6c2f 100%)', WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent',
          textShadow: '0 0 40px rgba(255,200,120,.25)'}}>LIGHTS</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

const Clapper: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const xin = interpolate(t, [T.cam, T.cam + 0.14], [-900, 0], {...cl, easing: Easing.out(Easing.cubic)});
  const xout = interpolate(t, [T.clap + 0.2, T.clap + 0.34], [0, 1100], {...cl, easing: Easing.in(Easing.cubic)});
  const ang = t < T.clap - 0.07 ? -24 : interpolate(t, [T.clap - 0.07, T.clap], [-24, 0], {...cl, easing: Easing.in(Easing.quad)});
  const blur = Math.abs(interpolate(t, [T.cam, T.cam + 0.14, T.clap + 0.2, T.clap + 0.34], [14, 0, 0, 14], cl));
  const stripes = (k: string) => (
    <div style={{display: 'flex', width: '100%', height: '100%', overflow: 'hidden'}}>
      {Array.from({length: 9}).map((_, i) => <div key={k + i} style={{flex: 1, background: i % 2 ? '#f2ead8' : '#111', transform: 'skewX(-30deg)', margin: '0 -2px'}} />)}
    </div>
  );
  const row = (a: string, b: string) => (
    <div style={{flex: 1, borderTop: '3px solid #e9e1cc', display: 'flex', alignItems: 'center', padding: '0 22px', gap: 18}}>
      <span style={{fontFamily: 'Oswald', fontWeight: 300, fontSize: 26, color: '#cfc6b0', letterSpacing: 3}}>{a}</span>
      <span style={{fontFamily: 'Cinzel', fontWeight: 700, fontSize: 40, color: '#f6efe0'}}>{b}</span>
    </div>
  );
  return (
    <div style={{position: 'absolute', left: W / 2 - 330 + xin + xout, top: 640, width: 660, filter: `blur(${blur}px)`}}>
      <div style={{height: 78, transformOrigin: '0% 100%', transform: `rotate(${ang}deg)`, border: '3px solid #e9e1cc', borderRadius: 6}}>{stripes('a')}</div>
      <div style={{height: 70, border: '3px solid #e9e1cc', borderTop: 'none'}}>{stripes('b')}</div>
      <div style={{height: 330, background: '#0d0d0d', border: '3px solid #e9e1cc', borderTop: 'none', display: 'flex', flexDirection: 'column'}}>
        <div style={{flex: 1.5, display: 'flex', justifyContent: 'center', alignItems: 'center', fontFamily: 'Cinzel', fontWeight: 800, fontSize: 84, color: '#f6efe0', letterSpacing: 10}}>MCOC</div>
        {row('SCENE', 'DOOMSDAY')}
        <div style={{flex: 1, display: 'flex'}}>{row('TAKE', 'III')}{row('ROLL', 'A1')}</div>
      </div>
    </div>
  );
};

const Hud: React.FC<{from: number; to: number}> = ({from, to}) => {
  const f = useCurrentFrame(); const t = f / FPS;
  const op = interpolate(t, [from, from + 0.06, to - 0.2, to], [0, 1, 1, 0], cl);
  const tc = Math.floor(f);
  const pad = (n: number) => String(n).padStart(2, '0');
  const tot = 7 * 60 + 40 + tc / 60;
  const code = `00:${pad(Math.floor(tot / 60))}:${pad(Math.floor(tot % 60))}:${pad(Math.floor((tc % 60) / 2.5))}`;
  const C = (s: React.CSSProperties) => <div style={{position: 'absolute', width: 70, height: 70, ...s}} />;
  const b = '4px solid rgba(240,225,195,.9)';
  const focus = interpolate(t, [T.focus, T.focus + 0.1], [0, 1], cl) * interpolate(t, [T.action + 0.25, T.action + 0.4], [1, 0], cl);
  return (
    <AbsoluteFill style={{opacity: op, fontFamily: 'Oswald', fontWeight: 500, color: '#efe3c8'}}>
      {C({left: 60, top: 220, borderLeft: b, borderTop: b})}{C({right: 60, top: 220, borderRight: b, borderTop: b})}
      {C({left: 60, bottom: 220, borderLeft: b, borderBottom: b})}{C({right: 60, bottom: 220, borderRight: b, borderBottom: b})}
      <div style={{position: 'absolute', left: 90, top: 250, fontSize: 40, display: 'flex', alignItems: 'center', gap: 14}}>
        <div style={{width: 24, height: 24, borderRadius: '50%', background: '#ff3b30', opacity: Math.floor(t * 2.5) % 2 ? 0.25 : 1, boxShadow: '0 0 12px #ff3b30'}} />REC</div>
      <div style={{position: 'absolute', right: 96, top: 254, width: 64, height: 30, border: '3px solid #efe3c8', borderRadius: 4}}>
        <div style={{position: 'absolute', left: 3, top: 3, width: 42, height: 18, background: '#efe3c8'}} /></div>
      <div style={{position: 'absolute', left: 90, bottom: 250, fontSize: 36, letterSpacing: 3}}>{code}</div>
      <div style={{position: 'absolute', right: 90, bottom: 250, fontSize: 36, letterSpacing: 3}}>MCOC 4K</div>
      <div style={{position: 'absolute', left: W / 2 - 90, top: H / 2 - 260, width: 180, height: 130, opacity: focus,
        transform: `scale(${1.3 - 0.3 * focus})`}}>
        {C({left: 0, top: 0, width: 36, height: 36, borderLeft: b, borderTop: b})}{C({right: 0, top: 0, width: 36, height: 36, borderRight: b, borderTop: b})}
        {C({left: 0, bottom: 0, width: 36, height: 36, borderLeft: b, borderBottom: b})}{C({right: 0, bottom: 0, width: 36, height: 36, borderRight: b, borderBottom: b})}
      </div>
    </AbsoluteFill>
  );
};

const Camera: React.FC = () => (
  <AbsoluteFill style={{background: '#070402'}}>
    <Spot k={0.85} />
    <Dust n={60} seed="c" op={0.45} rise={8} />
    <Clapper />
  </AbsoluteFill>
);

// ---------- "ca-ME-ra": hard switch to Doom, green ----------
const Green: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  if (t < T.green || t >= T.green_end) return null;
  const k = t - T.green;
  const flash = interpolate(k, [0, 0.05], [0.85, 0], cl);
  const out = interpolate(t, [T.green_end - 0.05, T.green_end], [1, 0], cl);
  return (
    <AbsoluteFill style={{opacity: out, background: '#010a03'}}>
      <Sequence from={fr(T.green)} layout="none">
        <OffthreadVideo src={staticFile(`${(plan as any).dir ?? 'shots'}/g.mp4`)} muted
          style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'hue-rotate(-28deg) saturate(1.5) contrast(1.2) brightness(1.05)'}} />
      </Sequence>
      <AbsoluteFill style={{background: '#00ff3c', mixBlendMode: 'color', opacity: 0.62}} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 42%, rgba(60,255,120,.18) 0%, rgba(0,0,0,0) 45%, rgba(0,12,4,.75) 100%)'}} />
      <AbsoluteFill style={{background: '#b8ffcf', opacity: flash}} />
    </AbsoluteFill>
  );
};

const ActionFlash: React.FC = () => {     // ACTION: the world flips to Doom green
  const f = useCurrentFrame(); const d = f / FPS - T.action;
  if (d < 0 || d > 0.25) return null;
  return <AbsoluteFill style={{pointerEvents: 'none', background: '#ffe9b0', opacity: Math.exp(-d * 22) * 0.4}} />;
};

// ---------- montage ----------
const BLEND = fr(0.1);
const ShotLayer: React.FC<{i: number; first: boolean; win: boolean; expo: number; con?: number; whipl?: boolean}> = ({i, first, win, expo, con = 1, whipl = false}) => {
  const lf = useCurrentFrame();
  const n = first ? fr(0.35) : whipl ? 11 : BLEND;
  const p = interpolate(lf, [0, n], [0, 1], {...cl, easing: Easing.inOut(Easing.quad)});
  const src = staticFile(`${(plan as any).dir ?? 'shots'}/${String(i).padStart(2, '0')}.mp4`);
  // reference-style whip: directional motion smear + short slide on each cut (alternating axis)
  const hor = whipl || i % 2 === 0, k = 1 - p, sm = first ? 0 : k * (whipl ? 60 : 46);
  const slide = first ? 0 : whipl ? -k * W : k * 70 * (i % 4 < 2 ? 1 : -1);
  return (
    <AbsoluteFill style={{opacity: first ? p : whipl ? 1 : Math.min(1, p * 1.6),
      transform: slide ? (hor ? `translateX(${slide}px)` : `translateY(${slide}px)`) : undefined,
      filter: `${first && p < 1 ? `blur(${k * 26}px) ` : ''}${!first && p < 1 ? `url(#mb${i}) ` : ''}brightness(${expo}) contrast(${con})`}}>
      {!first && (
        <svg width="0" height="0" style={{position: 'absolute'}}>
          <filter id={`mb${i}`} x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation={hor ? `${sm} 0` : `0 ${sm}`} /></filter>
        </svg>
      )}
      {win ? (
        <AbsoluteFill style={{background: BG}}>
          <Dust n={90} seed={'w' + i} op={0.8} rise={12} />
          <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
            <div style={{width: W - 70, border: '5px solid #d9b26a', boxShadow: '0 0 40px rgba(255,190,90,.45), 0 30px 80px rgba(0,0,0,.85)', lineHeight: 0}}>
              <OffthreadVideo src={src} muted style={{width: '100%'}} />
            </div>
          </AbsoluteFill>
        </AbsoluteFill>
      ) : (
        <OffthreadVideo src={src} muted />
      )}
    </AbsoluteFill>
  );
};

const Subs: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  return (
    <>
      {(plan.subs as any[]).map((b, k) => {
        const t0 = b.lines[0][0][1];
        if (t < t0 - 0.3 || t > b.end + 0.2) return null;
        const out = interpolate(t, [b.end, b.end + 0.18], [1, 0], cl);
        const shade = interpolate(t, [t0 - 0.3, t0], [0, 1], cl) * out;
        return (
          <AbsoluteFill key={k}>
            <AbsoluteFill style={{opacity: shade, background: 'linear-gradient(180deg, rgba(0,0,0,0) 55%, rgba(8,4,1,.75) 78%, rgba(8,4,1,.85) 100%)'}} />
            <div style={{position: 'absolute', bottom: 170, left: 0, width: W, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: out, fontFamily: 'Cinzel', fontWeight: 800}}>
              {(b.lines as any[]).map((ln, li) => (
                <div key={li} style={{display: 'flex', gap: 24, alignItems: 'baseline', lineHeight: 1.02}}>
                  {(ln as [string, number, number][]).map(([w, wt, sz], j) => {
                    const p = interpolate(t, [wt, wt + 0.14], [0, 1], {...cl, easing: Easing.out(Easing.cubic)});
                    const big = sz > 150;
                    return <span key={j} style={{fontSize: sz, letterSpacing: big ? 10 : 3, paddingLeft: big ? 10 : 0, opacity: p, display: 'inline-block',
                      transform: `translateY(${(1 - p) * 18}px) scale(${(big ? 1.3 : 1.15) - (big ? 0.3 : 0.15) * p})`, ...GOLD_TEXT,
                      filter: `blur(${(1 - p) * 6}px) drop-shadow(0 0 ${big ? 30 : 12}px rgba(255,190,90,${big ? 0.65 : 0.3})) drop-shadow(0 4px 8px rgba(0,0,0,.85))`}}>{w}</span>;
                  })}
                </div>
              ))}
            </div>
          </AbsoluteFill>
        );
      })}
    </>
  );
};

const Burst: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  const hits = (plan.subs as any[]).flatMap((b) => (b.lines as any[]).flat().filter((w: any) => w[0] === 'DOOM').map((w: any) => w[1] as number));
  let k = 0;
  hits.forEach((h) => { const d = t - h; if (d >= 0 && d < 0.4) k = Math.max(k, Math.exp(-d * 9)); });
  if (k < 0.01) return null;
  return <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'screen', opacity: k * 0.45,
    background: 'radial-gradient(ellipse at 50% 80%, rgba(255,214,140,.95) 0%, rgba(255,170,70,.45) 35%, rgba(255,140,40,0) 70%)'}} />;
};

// last shot burns away bottom->top into gold dust
const burnK = (t: number) => interpolate(t, [T.dissolve, plan.end_pic - 0.05], [0, 1], cl);
const BurnMask: React.FC<{children: React.ReactNode; off: number}> = ({children, off}) => {
  const f = useCurrentFrame(); const t = f / FPS + off;
  if (t < T.dissolve) return <>{children}</>;
  const e = (1 - burnK(t)) * 120 - 10;      // edge, % from top
  const m = `linear-gradient(180deg, #000 ${e - 10}%, rgba(0,0,0,.55) ${e - 3}%, rgba(0,0,0,.15) ${e + 3}%, rgba(0,0,0,0) ${e + 8}%)`;
  return <AbsoluteFill style={{WebkitMaskImage: m, maskImage: m}}>{children}</AbsoluteFill>;
};
const Dissolve: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS;
  if (t < T.dissolve || t > plan.end_pic + 0.4) return null;
  const k = burnK(t);
  const e = ((1 - k) * 120 - 10) / 100 * H;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 0, top: e - 60, width: W, height: 120, opacity: k < 0.98 ? 0.8 : 0,
        background: 'linear-gradient(180deg, rgba(255,200,110,0), rgba(255,214,140,.55) 50%, rgba(255,200,110,0))', filter: 'blur(10px)'}} />
      {Array.from({length: 900}).map((_, i) => {
        const r = (s: string) => random(`ds${i}${s}`);
        const born = r('b');                       // spawn when the edge passes its row
        const q = (k - born) / 0.28;
        if (q <= 0 || q >= 1) return null;
        const x0 = r('x') * W, y0 = ((1 - born) * 120 - 10) / 100 * H;
        const x = x0 + q * (60 + r('vx') * 260) * (r('d') > 0.5 ? 1 : -0.6), y = y0 - q * (140 + r('vy') * 520);
        const s = 2 + r('s') * 8;
        return <div key={i} style={{position: 'absolute', left: x, top: y, width: s, height: s, borderRadius: '50%', opacity: (1 - q) * 0.95,
          background: 'radial-gradient(circle, #fff3cc 0%, #f2c66d 45%, rgba(242,198,109,0) 75%)', boxShadow: '0 0 10px rgba(255,200,110,.85)'}} />;
      })}
    </AbsoluteFill>
  );
};

const EndCard: React.FC = () => {
  const f = useCurrentFrame(); const t = f / FPS - plan.end_pic;
  const a = 1;   // ref: hard cut
  const shine = interpolate(t, [0.2, 1.2], [-30, 130], cl);
  return (
    <AbsoluteFill style={{background: BG, justifyContent: 'center', alignItems: 'center'}}>
      <Dust n={120} seed="e" op={a} rise={10} />
      <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: a, transform: `scale(${1.08 - 0.08 * a})`, filter: `blur(${(1 - a) * 8}px)`}}>
        <div style={{fontFamily: 'Cinzel', fontWeight: 800, fontSize: 210, letterSpacing: 18, paddingLeft: 18, ...GOLD_TEXT,
          backgroundImage: `linear-gradient(105deg, rgba(255,255,255,0) ${shine - 12}%, rgba(255,255,240,.95) ${shine}%, rgba(255,255,255,0) ${shine + 12}%), linear-gradient(180deg, #fff3d0 0%, #f0cf86 42%, #b9853a 78%, #8a5a22 100%)`}}>MCOC</div>
        <div style={{width: 640, height: 3, margin: '10px 0 22px', background: 'linear-gradient(90deg, rgba(240,200,120,0), #f3cf85, rgba(240,200,120,0))', boxShadow: '0 0 14px rgba(255,200,110,.7)'}} />
        <div style={{fontFamily: 'Oswald', fontWeight: 300, fontSize: 40, letterSpacing: 12, paddingLeft: 12, color: '#ead7ae'}}>MARVEL CONTEST OF CHAMPIONS</div>
      </div>
    </AbsoluteFill>
  );
};

// ---------- reference-copied punctuation effects (plan.fx) ----------
const FXL = ((plan as any).fx ?? []) as {k: string; at: number; d: number}[];
const fxK = (f: number, k: string) => { let v = 0; FXL.forEach((e) => { if (e.k !== k) return; const s = fr(e.at); if (f >= s && f < s + e.d) v = Math.max(v, (f - s + 1) / e.d); }); return v; };
const fxFilter = (f: number) => {
  let flt = '', tf = '';
  const pop = fxK(f, 'pop'); if (pop) { const m = Math.sin(pop * Math.PI); tf = `scale(${1 + 0.08 * m})`; flt += `blur(${m * 18}px) `; }
  const burn = fxK(f, 'burn'); if (burn) { const m = Math.sin(burn * Math.PI); flt += `contrast(${1 + m * 5}) brightness(${1 - m * 0.55}) `; }
  const sil = fxK(f, 'sil'); if (sil) flt += `contrast(${1 + sil * 5}) brightness(${1 - sil * 0.92}) `;
  const fl = fxK(f, 'flick'); if (fl && fl < 0.9) flt += (Math.floor(fl * 11) % 3 === 0 ? 'contrast(1) brightness(1) ' : `contrast(5) brightness(${0.35 + fl * 0.5}) `);
  return {filter: flt, transform: tf};
};
const Wordmark: React.FC = () => {
  const f = useCurrentFrame(); const s = fr(T.wordmark ?? 99);
  if (f < s || f >= s + 40) return null;
  const q = (f - s) / 40, rev = Math.min(1, q * 2.2) * 100, op = interpolate(q, [0, 0.15, 0.75, 1], [0, 0.55, 0.55, 0], cl);
  const m = `linear-gradient(90deg, #000 ${rev - 8}%, transparent ${rev}%)`;
  return (
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', pointerEvents: 'none'}}>
      <div style={{marginTop: 120, whiteSpace: 'nowrap', fontFamily: 'Cinzel', fontWeight: 800, fontSize: 104, letterSpacing: 8, opacity: op, WebkitMaskImage: m, maskImage: m, ...GOLD_TEXT}}>DOCTOR DOOM</div>
    </AbsoluteFill>
  );
};
const Grain: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{pointerEvents: 'none', mixBlendMode: 'overlay', opacity: 0.12}}>
      <svg width={W} height={H}><filter id="gr"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed={f % 97} /><feColorMatrix type="saturate" values="0" /></filter>
        <rect width={W} height={H} filter="url(#gr)" /></svg>
    </AbsoluteFill>
  );
};

export const Lca: React.FC = () => {
  const f = useCurrentFrame();
  const shots = plan.shots as any[];
  const endPic = fr(plan.end_pic);
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <Sequence from={0} durationInFrames={fr(T.streak)}><Intro /></Sequence>
      {f >= fr(T.streak) && f < fr(T.lights) && <Streak />}
      {f >= fr(T.lights) && f < fr(T.green) && <Lights />}
      {f >= fr(T.cam) && f < fr(T.action) + fr(0.35) && <Camera />}
      <Green />
      {(() => { const fx = fxFilter(f); const tear = fxK(f, 'tear'); const montage = (<>
      {f >= fr(T.dissolve) && f < endPic && <AbsoluteFill style={{background: BG}}><Dust n={120} seed="z" rise={14} /></AbsoluteFill>}
      {shots.map((s, i) => (
        <Sequence key={i} from={fr(s.at)} durationInFrames={fr(s.at + s.dur) - fr(s.at) + (i < shots.length - 1 ? BLEND : 0)}>
          {i === shots.length - 1 ? <BurnMask off={fr(s.at) / FPS}><ShotLayer i={i} first={false} win={!!s.win} expo={s.expo ?? 1} con={s.con ?? 1} whipl={!!s.whipl} /></BurnMask> : <ShotLayer i={i} first={i === 0} win={!!s.win} expo={s.expo ?? 1} con={s.con ?? 1} />}
        </Sequence>
      ))}
      {f >= fr(T.action) && f < endPic && (
        <AbsoluteFill style={{pointerEvents: 'none', background: 'radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(10,5,0,.4) 100%)'}} />
      )}
      {f >= fr(T.action) && f < endPic && <Dust n={50} seed="m" op={0.35} rise={10} />}
      <Wordmark />
      <Burst />
      <Subs />
      <Dissolve />
      {f >= endPic && <EndCard />}
      <ActionFlash />
      </>); const base = f >= fr(T.action) ? 'hue-rotate(88deg) saturate(1.15) ' : '';
      return (<>
        <AbsoluteFill style={{filter: (base + fx.filter) || undefined, transform: fx.transform || undefined}}>{montage}</AbsoluteFill>
        {tear > 0 && <AbsoluteFill style={{filter: base || undefined, clipPath: `inset(${38 + (f % 3) * 7}% 0 ${57 - (f % 3) * 7}% 0)`, transform: `translateX(${f % 2 ? 14 : -12}px)`}}>{montage}</AbsoluteFill>}
      </>); })()}
      {f >= fr(6.917) && f < fr(6.917) + 2 && <AbsoluteFill style={{background: '#F6D27A'}} />}
      <Grain />
      <Hud from={T.green} to={T.action + 0.6} />
      <Audio src={staticFile((plan as any).mix ?? 'mix.wav')} />
    </AbsoluteFill>
  );
};
