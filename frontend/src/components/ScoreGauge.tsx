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

const TEXT_TONE = {success: 'success', warning: 'warning', error: 'error', neutral: 'secondary', info: 'secondary'} as const;
const DISPLAY = {md: 'display-3', lg: 'display-2', xl: 'display-1'} as const;

/**
 * A score as the hero of a block: a very large number in the level's color with the level in words
 * under it (never color alone). md = 48 px (candidate detail), lg = 56 px (cards), xl = 96 px (My CV).
 */
export function ScoreHero({
  score,
  level,
  size = 'lg',
  label,
}: {
  score: number | null | undefined;
  level: {label: string; tone: keyof typeof TEXT_TONE};
  size?: keyof typeof DISPLAY;
  /** what the number is, for screen readers and as a small caption above (e.g. "Match score") */
  label: string;
}) {
  const color = TEXT_TONE[level.tone];
  return (
    <VStack gap={1} hAlign="center">
      <Text type="supporting" color="secondary" textWrap="nowrap">
        {label}
      </Text>
      <Text type={DISPLAY[size]} color={color} hasTabularNumbers aria-label={`${label}: ${score == null ? '–' : Math.round(score)} / 100, ${level.label}`}>
        {score == null ? '–' : String(Math.round(score))}
      </Text>
      <Text size="sm" weight="semibold" color={color} textWrap="nowrap">
        {level.label}
      </Text>
    </VStack>
  );
}

/** A score in a table cell: the number in bold, an optional thin accent bar, the level in words in its color. */
export function ScoreCell({
  score,
  level,
  hasBar = false,
}: {
  score: number | null | undefined;
  level: {label: string; tone: keyof typeof TEXT_TONE};
  hasBar?: boolean;
}) {
  if (score == null) return <Text color="secondary">–</Text>;
  const value = Math.round(score);
  return (
    <VStack gap={1}>
      <HStack gap={2} vAlign="center">
        <Text size="lg" weight="bold" hasTabularNumbers>
          {String(value)}
        </Text>
        {hasBar && (
          <VStack width={72}>
            <ProgressBar label={level.label} isLabelHidden value={value} />
          </VStack>
        )}
      </HStack>
      <Text type="supporting" weight="semibold" color={TEXT_TONE[level.tone]}>
        {level.label}
      </Text>
    </VStack>
  );
}
