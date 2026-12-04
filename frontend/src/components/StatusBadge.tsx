import {Badge} from '@astryxdesign/core/Badge';
import type {StatusInfo} from '../lib/status';

/** A status as an English badge: the label carries the meaning, the color repeats it. */
export function StatusBadge({status}: {status: StatusInfo}) {
  if (!status.label) return null;
  return <Badge label={status.label} variant={status.tone} />;
}
