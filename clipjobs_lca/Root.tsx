import React from 'react';
import {Composition} from 'remotion';
import {Lca} from './Lca';
import plan from './plan.json';
export const Root: React.FC = () => (
  <Composition id="Lca" component={Lca} durationInFrames={Math.round(plan.end * plan.fps)} fps={plan.fps} width={plan.W} height={plan.H} />
);
