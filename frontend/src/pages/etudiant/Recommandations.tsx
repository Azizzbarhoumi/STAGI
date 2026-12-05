/** Prototype screen 1. CU11 Consulter les offres recommandées (includes CU34) + CU12 "Pourquoi ?" on each card (advice fetched on demand when not precomputed). */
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

function RecommendationCard({rec}: {rec: Schemas['RecommandationOut']}) {
  const o = rec.offre;
  return (
    <Card>
      <VStack gap={4}>
        <HStack gap={4} justify="between" vAlign="start" wrap="wrap">
          <VStack gap={1}>
            <Heading level={2}>{o.titre}</Heading>
            <Text color="secondary">{t.offers.meta(o.organisme.raison_sociale, o.ville, o.duree ? t.common.months(o.duree) : null)}</Text>
            {rec.deja_postule && (
              <HStack>
                <Badge label={t.offers.applied} variant="green" />
              </HStack>
            )}
          </VStack>
          <ScoreHero label={t.score.match} score={rec.score} level={niveauMatching(rec.score)} />
        </HStack>
        <Breakdown match={rec} />
        <SkillLists match={rec} />
        <WhyButton
          text={rec.conseil ?? undefined}
          load={() =>
            call(api.GET('/etudiant/offres/{offre_id}', {params: {path: {offre_id: o.id}}})).then(d => ({texte: d.conseil ?? null, ia: d.ia}))
          }
        />
        <HStack justify="end">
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
            <Grid columns={AI_EXTRAS ? {minWidth: 320, max: 2} : 1} gap={5} align="start">
              <VStack gap={5}>
                <AiUnavailableBanner ia={data.ia} />
                {data.recommandations.length ? (
                  data.recommandations.map(r => <RecommendationCard key={r.offre.id} rec={r} />)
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
