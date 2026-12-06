import React from 'react';
import {Composition} from 'remotion';
import {Edit} from './Edit';
import plan from './plan.json';
export const Root: React.FC = () => (
  <Composition id="Edit" component={Edit} durationInFrames={Math.round(plan.end * plan.fps)} fps={plan.fps} width={plan.W} height={plan.H} />
);
