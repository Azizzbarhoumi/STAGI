import {Token} from '@astryxdesign/core/Token';
import {CheckIcon, PlusIcon} from '@heroicons/react/16/solid';
import {Icon} from '@astryxdesign/core/Icon';
import {t} from '../lib/i18n';

/** A skill: matched (green, check mark), missing (red, plus sign) or neutral. */
export function SkillChip({label, kind = 'neutral'}: {label: string; kind?: 'matched' | 'missing' | 'neutral'}) {
  if (kind === 'matched')
    return <Token label={label} color="green" icon={<Icon icon={CheckIcon} size="xsm" />} description={t.skills.matched} />;
  if (kind === 'missing')
    return <Token label={label} color="red" icon={<Icon icon={PlusIcon} size="xsm" />} description={t.skills.missing} />;
  return <Token label={label} />;
}
