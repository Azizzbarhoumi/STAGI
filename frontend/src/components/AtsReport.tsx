/** The ATS report of the active CV (AI extra): score with its three blocks, points lost, improvement plan, parser view. */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Badge} from '@astryxdesign/core/Badge';
import {Button} from '@astryxdesign/core/Button';
import {Divider} from '@astryxdesign/core/Divider';
import {ProgressBar} from '@astryxdesign/core/ProgressBar';
import type {Schemas} from '../api/client';
import {niveauAts} from '../lib/status';
import {t} from '../lib/i18n';

type Analyse = NonNullable<Schemas['CVOut']['analyse']>;
interface Lost {
  id: string;
  block: string;
  label: string;
  earned: number;
  max: number;
  evidence?: string | null;
  fix?: string | null;
}
interface Step {
  label: string;
  action?: string | null;
  effort?: string | null;
  points_gain: number;
  example?: {original: string; suggested: string} | null;
}
interface Plan {
  potential_score?: number;
  potential_gain?: number;
  steps?: Step[];
}
interface AtsView {
  name?: string | null;
  email?: string | null;
  phone?: string | null;
  pages?: number;
  columns?: number;
  sections_found?: string[];
  experience_count?: number;
  education_entries?: string[];
}

const TONE = {success: 'green', warning: 'yellow', error: 'red', neutral: 'neutral', info: 'neutral'} as const;
const BLOCKS = ['parsing', 'content', 'skills'];
const round = (n: number) => Math.round(n);

export function atsLayout(a: Analyse | null | undefined): string | null {
  const v = (a?.rapport as {ats_view?: AtsView} | null)?.ats_view;
  return v?.columns ? t.cv.layout(v.columns, v.pages ?? 1) : null;
}

export function AtsScoreCard({a}: {a: Analyse}) {
  const level = niveauAts(a.score_ats);
  const blocs = (a.blocs ?? {}) as Record<string, {earned: number; max: number}>;
  const plan = (a.plan ?? {}) as Plan;
  return (
    <Card>
      <VStack gap={4}>
        <Text color="secondary">{t.cv.atsScore}</Text>
        <HStack gap={2} vAlign="end" justify="between" wrap="wrap">
          <HStack gap={1} vAlign="end">
            <Text type="display-1" hasTabularNumbers>
              {String(a.score_ats ?? '–')}
            </Text>
            <Text size="lg" color="secondary">
              {t.cv.outOf}
            </Text>
          </HStack>
          <Badge label={level.label} variant={TONE[level.tone]} />
        </HStack>
        {BLOCKS.filter(b => blocs[b]).map(b => (
          <VStack key={b} gap={1}>
            <HStack justify="between">
              <Text weight="medium">{t.cv.blocks[b] ?? b}</Text>
              <Text hasTabularNumbers>{`${round(blocs[b].earned)} / ${round(blocs[b].max)}`}</Text>
            </HStack>
            <ProgressBar label={t.cv.blocks[b] ?? b} isLabelHidden value={(100 * blocs[b].earned) / blocs[b].max} variant="accent" />
          </VStack>
        ))}
        {plan.potential_score != null && plan.potential_score > (a.score_ats ?? 0) && (
          <Card variant="muted">
            <Text color="accent">{t.cv.potential(plan.potential_score)}</Text>
          </Card>
        )}
      </VStack>
    </Card>
  );
}

export function AtsViewCard({a}: {a: Analyse}) {
  const v = (a.rapport as {ats_view?: AtsView} | null)?.ats_view;
  if (!v) return null;
  const sections = (v.sections_found ?? []).map(s => t.cv.sectionNames[s] ?? s);
  const rows: [string, string][] = [
    [t.cv.fName, v.name || t.cv.notFound],
    [t.cv.fEmail, v.email ? t.cv.found : t.cv.notFound],
    [t.cv.fPhone, v.phone ? t.cv.found : t.cv.notFound],
    [t.cv.fSections, t.cv.sectionsFound(sections.length, sections.join(', '))],
    [t.cv.fEntries, t.cv.entries(v.education_entries?.length ?? 0, v.experience_count ?? 0)],
    [t.cv.fColumns, String(v.columns ?? 1)],
  ];
  return (
    <Card>
      <VStack gap={3}>
        <VStack gap={0.5}>
          <Heading level={2}>{t.cv.atsSees}</Heading>
          <Text color="secondary">{t.cv.atsSeesText}</Text>
        </VStack>
        {rows.map(([k, val]) => (
          <VStack key={k} gap={3}>
            <Divider />
            <HStack gap={4} justify="between" vAlign="start">
              <Text color="secondary">{k}</Text>
              <Text>{val}</Text>
            </HStack>
          </VStack>
        ))}
      </VStack>
    </Card>
  );
}

export function LostPointsCard({a}: {a: Analyse}) {
  const lost = a.points_perdus as unknown as Lost[];
  const [isAll, setIsAll] = useState(false);
  if (!lost.length) return null;
  const shown = isAll ? lost : lost.slice(0, 4);
  return (
    <Card>
      <VStack gap={3}>
        <HStack gap={2} justify="between" vAlign="center" wrap="wrap">
          <Heading level={2}>{t.cv.lostPoints}</Heading>
          {lost.length > 4 && <Button label={isAll ? t.cv.showLess : t.cv.showAll(lost.length)} size="sm" onClick={() => setIsAll(!isAll)} />}
        </HStack>
        {shown.map(p => (
          <VStack key={p.id} gap={3}>
            <Divider />
            <HStack gap={3} vAlign="start">
              <Badge label={`-${Math.round((p.max - p.earned) * 10) / 10}`} variant="red" />
              <VStack gap={0.5}>
                <HStack gap={2} vAlign="center" wrap="wrap">
                  <Text weight="semibold">{p.label}</Text>
                  <Badge label={t.cv.blocks[p.block] ?? p.block} />
                </HStack>
                {p.evidence && (
                  <Text size="sm" color="secondary">
                    {p.evidence}
                  </Text>
                )}
                {p.fix && (
                  <Text size="sm">
                    <Text size="sm" weight="semibold">
                      {t.cv.fix}
                    </Text>{' '}
                    {p.fix}
                  </Text>
                )}
              </VStack>
            </HStack>
          </VStack>
        ))}
      </VStack>
    </Card>
  );
}

export function PlanCard({a}: {a: Analyse}) {
  const plan = (a.plan ?? {}) as Plan;
  const steps = plan.steps ?? [];
  if (!steps.length) return null;
  const withExample = steps.findIndex(s => s.example);
  return (
    <Card>
      <VStack gap={3}>
        <HStack gap={2} justify="between" vAlign="start" wrap="wrap">
          <VStack gap={0.5}>
            <Heading level={2}>{t.cv.plan}</Heading>
            <Text color="secondary">{t.cv.planText}</Text>
          </VStack>
          {plan.potential_gain != null && (
            <Text size="lg" weight="bold" color="success">
              {t.cv.planGain(Math.round(plan.potential_gain))}
            </Text>
          )}
        </HStack>
        {steps.map((s, i) => (
          <VStack key={i} gap={3}>
            <Divider />
            <HStack gap={3} justify="between" vAlign="start">
              <VStack gap={0.5}>
                <Text weight="semibold">{`${i + 1}. ${s.label}`}</Text>
                {s.action && (
                  <Text size="sm" color="secondary">
                    {s.action}
                  </Text>
                )}
              </VStack>
              <HStack gap={2} vAlign="center">
                {s.effort && <Badge label={t.cv.effort[s.effort] ?? s.effort} />}
                <Badge label={`+${Math.round(s.points_gain)}`} variant="green" />
              </HStack>
            </HStack>
          </VStack>
        ))}
        {withExample >= 0 && steps[withExample].example && (
          <Card variant="muted">
            <VStack gap={2}>
              <Text weight="semibold">{t.cv.example(withExample + 1)}</Text>
              <Text color="secondary" hasStrikethrough>
                {steps[withExample].example!.original}
              </Text>
              <Text>{steps[withExample].example!.suggested}</Text>
            </VStack>
          </Card>
        )}
      </VStack>
    </Card>
  );
}
