/** CU32 Consulter les indicateurs et statistiques de réussite: global (administrateur) or for one organisme (représentant). */
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {List, ListItem} from '@astryxdesign/core/List';
import type {Schemas} from '../api/client';
import {candidatureStatut, compteStatut, entretienStatut, offreStatut, organismeStatut, propositionStatut, ROLE_LABEL, type StatusInfo} from '../lib/status';
import {t} from '../lib/i18n';

type I = Schemas['IndicateursOut'];

function Kpi({label, value}: {label: string; value: string}) {
  return (
    <Card>
      <VStack gap={1}>
        <Text type="supporting" color="secondary">
          {label}
        </Text>
        <Text type="display-3" hasTabularNumbers>
          {value}
        </Text>
      </VStack>
    </Card>
  );
}

function Counts({title, counts, label}: {title: string; counts: Record<string, number> | null | undefined; label: (k: string) => string}) {
  const entries = Object.entries(counts ?? {});
  const total = entries.reduce((s, [, n]) => s + n, 0);
  return (
    <Card>
      <VStack gap={2}>
        <HStack justify="between" vAlign="center">
          <Heading level={2}>{title}</Heading>
          <Text size="lg" weight="bold" hasTabularNumbers>
            {String(total)}
          </Text>
        </HStack>
        {entries.length ? (
          <List density="compact" hasDividers>
            {entries.map(([k, n]) => (
              <ListItem key={k} label={label(k)} endContent={<Text weight="semibold" hasTabularNumbers>{String(n)}</Text>} />
            ))}
          </List>
        ) : (
          <Text color="secondary">{t.indicators.none}</Text>
        )}
      </VStack>
    </Card>
  );
}

const lbl = (f: (v: string) => StatusInfo) => (k: string) => f(k).label;
const pct = (v: number | null | undefined) => (v == null ? '–' : `${v.toLocaleString(t.locale)} %`);

export function Indicators({data}: {data: I}) {
  return (
    <VStack gap={4}>
      <Grid columns={{minWidth: 180, max: 4}} gap={4}>
        <Kpi label={t.indicators.placed} value={String(data.etudiants_places)} />
        <Kpi label={t.indicators.acceptance} value={pct(data.taux_acceptation)} />
        <Kpi label={t.indicators.avgMatch} value={data.score_matching_moyen == null ? '–' : data.score_matching_moyen.toLocaleString(t.locale)} />
        <Kpi label={t.indicators.avgDelay} value={data.delai_moyen_decision_jours == null ? '–' : t.indicators.days(data.delai_moyen_decision_jours)} />
      </Grid>
      <Grid columns={{minWidth: 260, max: 3}} gap={4} align="start">
        {data.utilisateurs && <Counts title={t.indicators.users} counts={data.utilisateurs} label={k => ROLE_LABEL[k] ?? compteStatut(k).label} />}
        {data.organismes && <Counts title={t.indicators.organismes} counts={data.organismes} label={lbl(organismeStatut)} />}
        <Counts title={t.indicators.offers} counts={data.offres} label={lbl(offreStatut)} />
        <Counts title={t.indicators.applications} counts={data.candidatures} label={lbl(candidatureStatut)} />
        <Counts title={t.indicators.interviews} counts={data.entretiens} label={lbl(entretienStatut)} />
        <Counts title={t.indicators.proposals} counts={data.propositions} label={lbl(propositionStatut)} />
      </Grid>
      <Grid columns={{minWidth: 320, max: 2}} gap={4} align="start">
        <Card>
          <VStack gap={2}>
            <Heading level={2}>{t.indicators.topSkills}</Heading>
            <List density="compact" hasDividers listStyle="decimal">
              {(data.top_competences_demandees as {competence: string; offres: number}[]).map(s => (
                <ListItem key={s.competence} label={s.competence} endContent={<Text weight="semibold">{t.offers.count(s.offres)}</Text>} />
              ))}
            </List>
          </VStack>
        </Card>
        <Card>
          <VStack gap={2}>
            <Heading level={2}>{t.indicators.topOffers}</Heading>
            {data.offres_les_plus_demandees.length ? (
              <List density="compact" hasDividers listStyle="decimal">
                {(data.offres_les_plus_demandees as {offre_id: number; titre: string; candidatures: number}[]).map(o => (
                  <ListItem key={o.offre_id} label={o.titre} endContent={<Text weight="semibold">{t.org.count(o.candidatures)}</Text>} />
                ))}
              </List>
            ) : (
              <Text color="secondary">{t.indicators.none}</Text>
            )}
          </VStack>
        </Card>
      </Grid>
    </VStack>
  );
}
