/** Prototype screen 1. CU11 Consulter les offres recommandées (includes CU34) + CU12 "Pourquoi ?". */
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {Divider} from '@astryxdesign/core/Divider';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {AI_EXTRAS} from '../../lib/env';
import {niveauMatching} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ScoreHero} from '../../components/ScoreGauge';
import {ClampedText} from '../../components/ClampedText';
import {Breakdown, SkillLists} from '../../components/MatchDetails';
import {WhyButton} from '../../components/WhyButton';
import {AiUnavailableBanner, EmptyState, Loaded} from '../../components/States';

function RecommendationCard({rec, rank}: {rec: Schemas['RecommandationOut']; rank: number}) {
  const o = rec.offre;
  return (
    <Card>
      <VStack gap={4}>
        <HStack gap={4} justify="between" vAlign="start" wrap="wrap">
          <VStack gap={1}>
            <HStack gap={2} vAlign="center" wrap="wrap">
              <Badge label={t.reco.rank(rank)} />
              {rec.deja_postule && <Badge label={t.offers.applied} variant="green" />}
            </HStack>
            <Heading level={2}>{o.titre}</Heading>
            <Text color="secondary">{t.offers.meta(o.organisme.raison_sociale, o.ville, o.duree ? t.common.months(o.duree) : null)}</Text>
          </VStack>
          <ScoreHero label={t.score.match} score={rec.score} level={niveauMatching(rec.score)} />
        </HStack>
        <Breakdown match={rec} />
        <SkillLists match={rec} />
        <HStack gap={2} justify="between" vAlign="start" wrap="wrap">
          <VStack width="100%" maxWidth={560}>
            <WhyButton text={rec.conseil ?? null} />
          </VStack>
          <Button label={t.offers.view} variant={rec.deja_postule ? 'secondary' : 'primary'} href={`/etudiant/offres/${o.id}`} />
        </HStack>
      </VStack>
    </Card>
  );
}

interface Gap {
  skill: string;
  offers_affected: number;
  score_gain: number;
  how_to_learn?: string | null;
}

/** AI extras (FEATURE_AI_EXTRAS): the skills that would open the most offers. Outside the use cases. */
function SkillGaps() {
  const gaps = useApi(() => call(api.GET('/etudiant/competences-a-travailler')));
  return (
    <Card>
      <VStack gap={4}>
        <VStack gap={1}>
          <Heading level={2}>{t.reco.gapsTitle}</Heading>
          <Text color="secondary">{t.reco.gapsText}</Text>
        </VStack>
        <Loaded state={gaps}>
          {data => (
            <>
              <AiUnavailableBanner ia={data.ia} />
              {((data.lacunes as {gaps?: Gap[]} | null)?.gaps ?? []).slice(0, 6).map(g => (
                <VStack key={g.skill} gap={2}>
                  <Divider />
                  <HStack gap={3} justify="between" vAlign="center">
                    <Text size="lg" weight="bold">
                      {g.skill}
                    </Text>
                    <Badge label={t.reco.gapGain(g.score_gain)} variant="green" />
                  </HStack>
                  <Text weight="semibold">{t.reco.gapOffers(g.offers_affected)}</Text>
                  {g.how_to_learn && <ClampedText text={g.how_to_learn} lines={3} color="secondary" charsPerLine={40} />}
                </VStack>
              ))}
            </>
          )}
        </Loaded>
      </VStack>
    </Card>
  );
}

export default function RecommandationsPage() {
  const recos = useApi(() => call(api.GET('/etudiant/recommandations')));
  return (
    <VStack gap={5}>
      <PageHeader title={t.reco.title} description={`${t.reco.text} ${t.reco.formula}`} />
      <Loaded state={recos}>
        {data =>
          data.cv_id == null ? (
            <EmptyState title={t.reco.noCvTitle} description={t.reco.noCvText} actions={<Button label={t.reco.goToCv} variant="primary" href="/etudiant/cv" />} />
          ) : (
            <Grid columns={AI_EXTRAS ? {minWidth: 360, max: 2} : 1} gap={6} align="start">
              <VStack gap={5}>
                <AiUnavailableBanner ia={data.ia} />
                {data.recommandations.length ? (
                  data.recommandations.map((r, i) => <RecommendationCard key={r.offre.id} rec={r} rank={i + 1} />)
                ) : (
                  <EmptyState title={t.reco.noneTitle} description={t.reco.noneText} actions={<Button label={t.nav.searchOffers} href="/etudiant/offres" />} />
                )}
              </VStack>
              {AI_EXTRAS && <SkillGaps />}
            </Grid>
          )
        }
      </Loaded>
    </VStack>
  );
}
