import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid, GridSpan} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {List, ListItem} from '@astryxdesign/core/List';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {scoreLevel} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ScoreGauge} from '../../components/ScoreGauge';
import {SkillChip} from '../../components/SkillChip';
import {Advice, Breakdown, SkillLists} from '../../components/MatchDetails';
import {AiUnavailableBanner, EmptyState, ErrorBanner, Loading} from '../../components/States';

interface Gap {
  skill: string;
  priority: number;
  offers_affected: number;
  score_gain: number;
  how_to_learn?: string | null;
}

function OfferCard({rec, rank}: {rec: Schemas['RecommandationOut']; rank: number}) {
  const o = rec.offre;
  return (
    <Card>
      <VStack gap={3}>
        <HStack gap={4} justify="between" vAlign="start">
          <VStack gap={1}>
            <HStack gap={2} vAlign="center">
              <Badge label={t.offers.rank(rank)} />
              <Heading level={2}>{o.titre}</Heading>
            </HStack>
            <Text color="secondary">{t.offers.meta(o.entreprise.nom, o.ville, t.common.months(o.duree))}</Text>
          </VStack>
          <VStack width={220}>
            <ScoreGauge label={t.score.match} score={rec.score} caption={t.score.matchLevel(scoreLevel(rec.score).label)} />
          </VStack>
        </HStack>
        <Breakdown match={rec} />
        <SkillLists match={rec} />
        <Advice text={rec.conseil} />
        <HStack gap={2} justify="end" vAlign="center">
          {rec.deja_postule && <Badge label={t.offers.applied} variant="success" />}
          <Button label={t.offers.view} variant={rec.deja_postule ? 'secondary' : 'primary'} href={`/student/offers/${o.id}`} />
        </HStack>
      </VStack>
    </Card>
  );
}

function SkillsToWorkOn() {
  const gaps = useApi(() => call(api.GET('/etudiant/competences-a-travailler')));
  const list = ((gaps.data?.lacunes as {gaps?: Gap[]} | null | undefined)?.gaps ?? []).slice(0, 6);
  return (
    <Card>
      <VStack gap={3}>
        <VStack gap={1}>
          <Heading level={2}>{t.skills.toWorkOn}</Heading>
          <Text color="secondary">{t.skills.toWorkOnText}</Text>
        </VStack>
        {gaps.isLoading && !gaps.data ? (
          <Loading />
        ) : gaps.error ? (
          <ErrorBanner error={gaps.error} onRetry={() => void gaps.reload()} />
        ) : (
          <>
            <AiUnavailableBanner ia={gaps.data?.ia} />
            {list.length === 0 ? (
              <Text color="secondary">{t.skills.none}</Text>
            ) : (
              <List hasDividers>
                {list.map(g => (
                  <ListItem
                    key={g.skill}
                    align="start"
                    label={<SkillChip label={g.skill} kind="missing" />}
                    description={
                      <VStack gap={1}>
                        <Text type="supporting" color="secondary">
                          {t.skills.neededBy(g.offers_affected)}
                        </Text>
                        {g.how_to_learn && <Text type="supporting">{g.how_to_learn}</Text>}
                      </VStack>
                    }
                    endContent={<Badge label={t.skills.gain(g.score_gain)} variant="success" />}
                  />
                ))}
              </List>
            )}
          </>
        )}
      </VStack>
    </Card>
  );
}

export default function RecommendationsPage() {
  const recos = useApi(() => call(api.GET('/etudiant/recommandations')));
  const data = recos.data;

  let body;
  if (recos.isLoading && !data) body = <Loading />;
  else if (recos.error) body = <ErrorBanner error={recos.error} onRetry={() => void recos.reload()} />;
  else if (data && data.cv_id == null)
    body = (
      <EmptyState
        title={t.offers.noCvTitle}
        description={t.offers.noCvText}
        actions={<Button label={t.offers.goToCv} variant="primary" href="/student/cv" />}
      />
    );
  else
    body = (
      <Grid columns={3} gap={4} align="start">
        <GridSpan columns={2}>
          <VStack gap={4}>
            <AiUnavailableBanner ia={data?.ia} />
            {data?.recommandations.length ? (
              data.recommandations.map((r, i) => <OfferCard key={r.offre.id} rec={r} rank={i + 1} />)
            ) : (
              <EmptyState
                title={t.offers.noneTitle}
                description={t.offers.noneText}
                actions={<Button label={t.nav.allOffers} href="/student/offers" />}
              />
            )}
          </VStack>
        </GridSpan>
        <SkillsToWorkOn />
      </Grid>
    );

  return (
    <VStack gap={5}>
      <PageHeader title={t.offers.recommendedTitle} description={`${t.offers.recommendedText} ${t.score.formula}`} />
      {body}
    </VStack>
  );
}
