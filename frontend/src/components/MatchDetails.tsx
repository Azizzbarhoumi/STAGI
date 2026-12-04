/** The compatibility report of a CV against an offer (RapportCompatibilite): score, breakdown, skills, advice. */
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Text} from '@astryxdesign/core/Text';
import {ProgressBar} from '@astryxdesign/core/ProgressBar';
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

export function Breakdown({match}: {match: MatchData}) {
  const sem = pct(match.s_sem);
  const comp = pct(match.c_comp);
  return (
    <VStack gap={2}>
      {sem != null && (
        <ProgressBar label={t.score.meaning} value={sem} hasValueLabel formatValueLabel={v => `${v} %`} variant="neutral" />
      )}
      {comp != null && (
        <ProgressBar label={t.score.skills} value={comp} hasValueLabel formatValueLabel={v => `${v} %`} variant="neutral" />
      )}
    </VStack>
  );
}

export function SkillLists({match}: {match: MatchData}) {
  const matched = match.competences_communes ?? [];
  const missing = match.competences_manquantes ?? [];
  return (
    <VStack gap={2}>
      {matched.length > 0 && (
        <HStack gap={2} wrap="wrap" vAlign="center">
          <Text type="label" color="secondary">
            {t.skills.matchedTitle}
          </Text>
          {matched.map(s => (
            <SkillChip key={s} label={s} kind="matched" />
          ))}
        </HStack>
      )}
      {missing.length > 0 && (
        <HStack gap={2} wrap="wrap" vAlign="center">
          <Text type="label" color="secondary">
            {t.skills.missingTitle}
          </Text>
          {missing.map(s => (
            <SkillChip key={s} label={s} kind="missing" />
          ))}
        </HStack>
      )}
    </VStack>
  );
}

export function Advice({text}: {text: string | null | undefined}) {
  if (!text) return null;
  return (
    <VStack gap={1}>
      <Text type="label" color="secondary">
        {t.offers.advice}
      </Text>
      <Text>{text}</Text>
    </VStack>
  );
}
