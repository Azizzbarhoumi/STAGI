/** The compatibility report of a CV against an offer (RapportCompatibilite): score, breakdown, skills, advice. */
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Text} from '@astryxdesign/core/Text';
import {ProgressBar} from '@astryxdesign/core/ProgressBar';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {ClampedText} from './ClampedText';
import {SkillChip} from './SkillChip';
import {t} from '../lib/i18n';

export interface MatchData {
  s_sem?: number | null;
  c_comp?: number | null;
  competences_communes?: string[];
  competences_manquantes?: string[];
  conseil?: string | null;
}

const pct = (v: number | null | undefined) => (v == null ? null : Math.round(v * 100));

/** One bar of the breakdown: label left, value right in a smaller size, thin accent bar under. */
function BreakdownBar({label, value}: {label: string; value: number}) {
  return (
    <VStack gap={1}>
      <HStack justify="between" vAlign="center">
        <Text size="sm" weight="medium">
          {label}
        </Text>
        <Text size="sm" hasTabularNumbers>{`${value} %`}</Text>
      </HStack>
      <ProgressBar label={label} isLabelHidden value={value} variant="accent" />
    </VStack>
  );
}

/** Meaning and skills side by side (two columns). */
export function Breakdown({match}: {match: MatchData}) {
  const sem = pct(match.s_sem);
  const comp = pct(match.c_comp);
  if (sem == null && comp == null) return null;
  return (
    <Grid columns={2} gap={6}>
      {sem != null && <BreakdownBar label={t.score.meaning} value={sem} />}
      {comp != null && <BreakdownBar label={t.score.skills} value={comp} />}
    </Grid>
  );
}

/** Matched skills (green pills) then missing skills (red outline pills), each after its label, on one wrapped row. */
export function SkillLists({match}: {match: MatchData}) {
  const matched = match.competences_communes ?? [];
  const missing = match.competences_manquantes ?? [];
  if (!matched.length && !missing.length) return null;
  return (
    <HStack gap={2} wrap="wrap" vAlign="center">
      {matched.length > 0 && (
        <Text size="sm" weight="semibold">
          {t.skills.matchedTitle}
        </Text>
      )}
      {matched.map(s => (
        <SkillChip key={s} label={s} kind="matched" />
      ))}
      {missing.length > 0 && (
        <Text size="sm" weight="semibold">
          {t.skills.missingTitle}
        </Text>
      )}
      {missing.map(s => (
        <SkillChip key={s} label={s} kind="missing" />
      ))}
    </HStack>
  );
}

/** The AI advice in a light gray box. Clamped to `lines` with "Show more"; 0 shows it all (detail pages). */
export function Advice({text, lines = 2}: {text: string | null | undefined; lines?: number}) {
  if (!text) return null;
  return (
    <Card variant="muted">
      {lines ? <ClampedText text={text} lines={lines} /> : <Text display="block">{text}</Text>}
    </Card>
  );
}
