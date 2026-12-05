import {Badge} from '@astryxdesign/core/Badge';
import type {StatusInfo, Tone} from '../lib/status';

/** Pill colors: plain statuses gray, good green, waiting amber, flagged or critical red. */
const PILL: Record<Tone, 'neutral' | 'green' | 'yellow' | 'red'> = {
  neutral: 'neutral',
  info: 'neutral',
  success: 'green',
  warning: 'yellow',
  error: 'red',
};

/** A status as a French pill: the label carries the meaning, the color only repeats it. */
export function StatusBadge({status}: {status: StatusInfo}) {
  if (!status.label) return null;
  return <Badge label={status.label} variant={PILL[status.tone]} />;
}
