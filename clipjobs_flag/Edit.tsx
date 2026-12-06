import React from 'react';
import {AbsoluteFill, Audio, OffthreadVideo, Sequence, staticFile, useCurrentFrame, interpolate, Easing, continueRender, delayRender} from 'remotion';
import plan from './plan.json';

const FPS = plan.fps;
const ACC = '#8dff6a';
const fontHandle = delayRender('font');
const ff = new FontFace('Anton', `url(${staticFile('fonts/Anton-Regular.ttf')})`);
ff.load().then((f) => { (document as any).fonts.add(f); continueRender(fontHandle); });

type Word = [string, number, number, string];
type Blk = {lines: Word[][]; end: number; x: number; y: number; align: string; kind: string};

const WordEl: React.FC<{w: Word; f: number}> = ({w, f}) => {
  const [txt, t, size, flags] = w;
  const since = f - Math.round(t * FPS);
  if (since < 0) return <span style={{fontSize: size, visibility: 'hidden', marginRight: size * 0.16}}>{txt}</span>;
  const p = interpolate(since, [0, Math.round(0.13 * FPS)], [0, 1], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const acc = flags.includes('acc');
  const col = acc ? ACC : '#ffffff';
  const glow = acc ? `0 0 ${size * 0.16}px rgba(141,255,106,.55)` : `0 0 ${size * 0.13}px rgba(255,255,255,.28)`;
  return (
    <span style={{display: 'inline-block', fontSize: size, color: col, marginRight: size * 0.16,
      transform: `scale(${1.14 - 0.14 * p}) translateY(${(1 - p) * size * 0.06}px)`,
      filter: `blur(${(1 - p) * 5}px)`,
      textShadow: `${glow}, 0 ${size * 0.03}px ${size * 0.12}px rgba(0,0,0,.6)`}}>{txt}</span>
  );
};

const Block: React.FC<{b: Blk}> = ({b}) => {
  const f = useCurrentFrame();
  const t0 = Math.round(((b as any).start ?? b.lines[0][0][1]) * FPS) - 1;
  const t1 = Math.round(b.end * FPS);
  if (f < t0 || f > t1) return null;
  const out = interpolate(f, [t1 - Math.round(0.08 * FPS), t1], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{opacity: out}}>
      {b.kind === 'shade' && (
        <AbsoluteFill style={{background: 'linear-gradient(to bottom, rgba(0,0,0,0) 50%, rgba(0,0,0,.72) 64%, rgba(0,0,0,.72) 80%, rgba(0,0,0,0) 95%)'}} />
      )}
      {b.kind === 'card' && (
        <AbsoluteFill style={{background: 'linear-gradient(to bottom, rgba(0,0,0,0) 47%, rgba(4,8,6,.985) 58.5%, rgba(4,8,6,1) 100%)'}} />
      )}
      <div style={{position: 'absolute', top: b.y * plan.H, transform: 'translateY(-50%)',
        ...(b.align === 'left' ? {left: b.x * plan.W, alignItems: 'flex-start'} : b.align === 'right' ? {right: (1 - b.x) * plan.W, alignItems: 'flex-end'} : {left: 0, width: plan.W, alignItems: 'center'}),
        display: 'flex', flexDirection: 'column', fontFamily: 'Anton', lineHeight: 0.9, letterSpacing: 1}}>
        {b.lines.map((ln, i) => (
          <div key={i} style={{marginTop: ((b as any).gap?.[i] ?? 0), display: 'flex', alignItems: 'baseline', justifyContent: b.align === 'left' ? 'flex-start' : b.align === 'right' ? 'flex-end' : 'center', transform: 'skewX(-9deg)', whiteSpace: 'nowrap'}}>
            {ln.map((w, j) => <WordEl key={j} w={w as Word} f={f} />)}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

const BLEND = Math.round(0.1 * FPS);  // smooth cut: next shot blends in over 0.1 s with a motion-blur fade
const ShotLayer: React.FC<{i: number; card: boolean; first: boolean; expo: number}> = ({i, card, first, expo}) => {
  const lf = useCurrentFrame();
  const p = first ? 1 : interpolate(lf, [0, BLEND], [0, 1], {extrapolateRight: 'clamp', easing: Easing.inOut(Easing.quad)});
  return (
    <AbsoluteFill style={{opacity: p, filter: `${p < 1 ? `blur(${(1 - p) * 14}px) ` : ''}brightness(${expo})`}}>
      <OffthreadVideo src={staticFile(`shots/${String(i).padStart(2, '0')}.mp4`)} muted />
      {card && <AbsoluteFill style={{background: 'linear-gradient(to bottom, rgba(0,0,0,0) 47%, rgba(4,8,6,.985) 58.5%, rgba(4,8,6,1) 100%)'}} />}
    </AbsoluteFill>
  );
};

export const Edit: React.FC = () => {
  const f = useCurrentFrame();
  const flash = plan.flash.some((t: number) => f >= Math.round(t * FPS) && f < Math.round(t * FPS) + 2);
  const endPic = Math.round(plan.end_pic * FPS);
  return (
    <AbsoluteFill style={{backgroundColor: 'black'}}>
      <AbsoluteFill style={{filter: flash ? 'invert(1) contrast(1.2)' : undefined}}>
        {plan.shots.map((s: any, i: number) => (
          <Sequence key={i} from={Math.round(s.at * FPS)} durationInFrames={Math.round((s.at + s.dur) * FPS) - Math.round(s.at * FPS) + (i < plan.shots.length - 1 ? BLEND : 0)}>
            <ShotLayer i={i} card={!!s.card} first={i === 0} expo={s.expo ?? 1} />
          </Sequence>
        ))}
        {(plan.caps as any[]).filter((b) => b.kind === 'behind').map((b, i) => <Block key={'b' + i} b={b as Blk} />)}
        {(plan.fg as number[]).map((i) => {
          const s: any = plan.shots[i];
          return (
            <Sequence key={'fg' + i} from={Math.round(s.at * FPS)} durationInFrames={Math.round((s.at + s.dur) * FPS) - Math.round(s.at * FPS)}>
              <OffthreadVideo src={staticFile(`fg/${String(i).padStart(2, '0')}.webm`)} transparent muted />
            </Sequence>
          );
        })}
        {(plan.caps as any[]).filter((b) => b.kind !== 'behind').map((b, i) => <Block key={i} b={b as Blk} />)}
      </AbsoluteFill>
      {f >= endPic && (
        <AbsoluteFill style={{backgroundColor: 'black', justifyContent: 'center', alignItems: 'center'}}>
          <div style={{display: 'flex', flexDirection: 'column', alignItems: 'center', fontFamily: 'Anton',
            opacity: interpolate(f, [endPic, endPic + Math.round(0.15 * FPS)], [0, 1], {extrapolateRight: 'clamp'})}}>
            <div style={{color: '#ffffff', fontSize: 150, letterSpacing: 14, transform: 'skewX(-9deg)', textShadow: '0 0 30px rgba(141,255,106,.35)'}}>MCOC</div>
            <div style={{color: ACC, fontSize: 40, letterSpacing: 6, marginTop: 6}}>MARVEL CONTEST OF CHAMPIONS</div>
          </div>
        </AbsoluteFill>
      )}
      <Audio src={staticFile('mix.wav')} />
    </AbsoluteFill>
  );
};
