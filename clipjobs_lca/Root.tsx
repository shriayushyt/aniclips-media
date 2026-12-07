import React from 'react';
import {Composition} from 'remotion';
import {Lca} from './Lca';
import {Uad} from './Uad';
import plan from './plan.json';
import uplan from './uplan.json';
export const Root: React.FC = () => (<>
  <Composition id="Lca" component={Lca} durationInFrames={Math.round(plan.end * plan.fps)} fps={plan.fps} width={plan.W} height={plan.H} />
  <Composition id="Uad" component={Uad} durationInFrames={Math.round(uplan.end * uplan.fps)} fps={uplan.fps} width={uplan.W} height={uplan.H} />
</>);
