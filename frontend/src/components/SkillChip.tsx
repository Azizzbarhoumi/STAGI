import {Token} from '@astryxdesign/core/Token';
import {t} from '../lib/i18n';

/**
 * A skill as a pill: matched (green filled) or missing (red outline), shown after a "Matched" or
 * "Missing" label so the meaning never rests on color alone; neutral otherwise.
 */
export function SkillChip({label, kind = 'neutral'}: {label: string; kind?: 'matched' | 'missing' | 'neutral'}) {
  if (kind === 'matched') return <Token label={label} color="matched" description={t.skills.matched} />;
  if (kind === 'missing') return <Token label={label} color="missing" description={t.skills.missing} />;
  return <Token label={label} />;
}
