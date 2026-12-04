import {ProgressBar} from '@astryxdesign/core/ProgressBar';
import {HStack} from '@astryxdesign/core/HStack';
import {VStack} from '@astryxdesign/core/VStack';
import {Text} from '@astryxdesign/core/Text';
import {scoreLevel} from '../lib/status';
import {t} from '../lib/i18n';

const VARIANT = {success: 'success', warning: 'warning', error: 'error', neutral: 'neutral', info: 'accent'} as const;

/** A 0-100 score: the number, a bar in the level's color and the level in words. */
export function ScoreGauge({
  label,
  score,
  size = 'md',
  caption,
}: {
  label: string;
  score: number | null | undefined;
  size?: 'md' | 'lg';
  caption?: string;
}) {
  const level = scoreLevel(score);
  return (
    <VStack gap={1}>
      <HStack gap={2} vAlign="end" justify="between">
        <Text type="label" color="secondary">
          {label}
        </Text>
        <HStack gap={1} vAlign="end">
          <Text size={size === 'lg' ? '3xl' : 'xl'} weight="bold" hasTabularNumbers>
            {score == null ? '–' : String(Math.round(score))}
          </Text>
          <Text color="secondary">{t.score.outOf100}</Text>
        </HStack>
      </HStack>
      <ProgressBar label={label} isLabelHidden value={score ?? 0} variant={VARIANT[level.tone]} />
      <Text type="supporting" color="secondary">
        {caption ?? level.label}
      </Text>
    </VStack>
  );
}
