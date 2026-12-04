import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Table} from '@astryxdesign/core/Table';
import {ProgressBar} from '@astryxdesign/core/ProgressBar';
import {api, call} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {applicationStatus, companyStatus, interviewStatus, offerStatus, ROLE_LABEL, atsLevel, matchLevel, type StatusInfo} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {EmptyState, ErrorBanner, Loading} from '../../components/States';

/** One figure (StatistiquesGlobales) with its breakdown by status as bars. */
function Tile({title, counts, label}: {title: string; counts: Record<string, number>; label: (k: string) => StatusInfo}) {
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  return (
    <Card>
      <VStack gap={3}>
        <HStack justify="between" vAlign="end">
          <Text weight="semibold" color="secondary">
            {title}
          </Text>
          <Text size="3xl" weight="bold" hasTabularNumbers>
            {String(total)}
          </Text>
        </HStack>
        {total === 0 ? (
          <Text color="secondary">{t.admin.noData}</Text>
        ) : (
          Object.entries(counts)
            .sort((a, b) => b[1] - a[1])
            .map(([k, n]) => {
              const s = label(k);
              return (
                <VStack key={k} gap={1}>
                  <HStack justify="between" vAlign="center">
                    <Text size="sm" weight="medium">
                      {s.label}
                    </Text>
                    <Text size="sm" hasTabularNumbers>
                      {String(n)}
                    </Text>
                  </HStack>
                  <ProgressBar label={s.label} isLabelHidden value={n} max={total} />
                </VStack>
              );
            })
        )}
      </VStack>
    </Card>
  );
}

const TEXT_TONE = {success: 'success', warning: 'warning', error: 'error', neutral: 'secondary', info: 'secondary'} as const;

/** A headline figure: large number, and for averages the level in words in its color. */
function Figure({title, value, level}: {title: string; value: string; level?: StatusInfo}) {
  return (
    <Card>
      <VStack gap={2}>
        <Text weight="semibold" color="secondary">
          {title}
        </Text>
        <Text type="display-3" hasTabularNumbers>
          {value}
        </Text>
        {level && (
          <Text size="sm" weight="semibold" color={TEXT_TONE[level.tone]}>
            {level.label}
          </Text>
        )}
      </VStack>
    </Card>
  );
}

export default function StatisticsPage() {
  const stats = useApi(() => call(api.GET('/admin/statistiques')));
  if (stats.isLoading && !stats.data) return <Loading />;
  if (stats.error) return <ErrorBanner error={stats.error} onRetry={() => void stats.reload()} />;
  const s = stats.data!;
  const skills = s.top_competences_demandees as {competence: string; offres: number}[];
  const offers = s.offres_les_plus_demandees as {offre_id: number; titre: string; candidatures: number}[];
  const score = (v: number | null) => (v == null ? '–' : String(Math.round(v)));

  return (
    <VStack gap={5}>
      <PageHeader title={t.admin.statsTitle} description={t.admin.statsText} />
      <Grid columns={3} gap={6}>
        <Figure title={t.admin.cvsAnalysed} value={String(s.cvs_analyses)} />
        <Figure title={t.admin.avgAts} value={score(s.score_ats_moyen)} level={s.score_ats_moyen == null ? undefined : atsLevel(s.score_ats_moyen)} />
        <Figure
          title={t.admin.avgMatch}
          value={score(s.score_matching_moyen)}
          level={s.score_matching_moyen == null ? undefined : matchLevel(s.score_matching_moyen)}
        />
      </Grid>
      <Grid columns={3} gap={6} align="start">
        <Tile title={t.admin.users} counts={s.utilisateurs} label={k => ({label: ROLE_LABEL[k] ?? k, tone: 'info'})} />
        <Tile title={t.admin.companies} counts={s.entreprises} label={companyStatus} />
        <Tile title={t.admin.offers} counts={s.offres} label={offerStatus} />
        <Tile title={t.admin.applications} counts={s.candidatures} label={applicationStatus} />
        <Tile title={t.admin.interviews} counts={s.entretiens} label={interviewStatus} />
      </Grid>
      <Grid columns={2} gap={6} align="start">
        <Card>
          <VStack gap={3}>
            <Heading level={2}>{t.admin.topSkills}</Heading>
            <Table
              data={skills}
              idKey="competence"
              columns={[
                {key: 'competence', header: t.admin.skill},
                {key: 'offres', header: t.admin.offers, align: 'end' as const},
              ]}
              emptyState={<EmptyState title={t.admin.noData} />}
            />
          </VStack>
        </Card>
        <Card>
          <VStack gap={3}>
            <Heading level={2}>{t.admin.topOffers}</Heading>
            <Table
              data={offers}
              idKey="offre_id"
              columns={[
                {key: 'titre', header: t.admin.offer},
                {key: 'candidatures', header: t.admin.applications, align: 'end' as const},
              ]}
              emptyState={<EmptyState title={t.admin.noData} />}
            />
          </VStack>
        </Card>
      </Grid>
    </VStack>
  );
}
