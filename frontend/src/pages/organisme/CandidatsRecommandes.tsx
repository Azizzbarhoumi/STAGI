/** CU22 Consulter les candidats recommandés (includes CU34) + CU36 "Pourquoi ?" for each candidate. */
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Badge} from '@astryxdesign/core/Badge';
import {Button} from '@astryxdesign/core/Button';
import {api, call} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {niveauMatching} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ScoreHero} from '../../components/ScoreGauge';
import {Breakdown, SkillLists} from '../../components/MatchDetails';
import {WhyButton} from '../../components/WhyButton';
import {Loaded} from '../../components/States';

export default function CandidatsRecommandesPage() {
  const id = Number(useParams().id);
  const path = {params: {path: {offre_id: id}}};
  const offre = useApi(() => call(api.GET('/organisme/offres/{offre_id}', path)), [id]);
  const list = useApi(() => call(api.GET('/organisme/offres/{offre_id}/candidats-recommandes', path)), [id]);
  return (
    <VStack gap={5}>
      <PageHeader
        title={offre.data ? t.org.recommendedTitle(offre.data.titre) : t.org.recommended}
        description={t.org.recommendedText}
        actions={<Button label={t.common.back} variant="ghost" href="/organisme/offres" />}
      />
      <Loaded state={list} empty={{when: d => !d.length, title: t.org.noRecommendedTitle, description: t.org.noRecommendedText}}>
        {rows => (
          <VStack gap={4}>
            {rows.map((r, i) => (
              <Card key={r.etudiant.id}>
                <VStack gap={3}>
                  <HStack gap={4} justify="between" vAlign="start" wrap="wrap">
                    <VStack gap={1}>
                      <HStack gap={2} vAlign="center" wrap="wrap">
                        <Badge label={t.reco.rank(i + 1)} />
                        {r.candidature_id && <Badge label={t.org.hasApplied} variant="green" />}
                      </HStack>
                      <Heading level={2}>{`${r.etudiant.prenom} ${r.etudiant.nom}`}</Heading>
                      <Text color="secondary">{[r.etudiant.etablissement, r.etudiant.niveau, r.etudiant.filiere, r.etudiant.ville].filter(Boolean).join(' · ')}</Text>
                    </VStack>
                    <ScoreHero label={t.score.match} score={r.score} level={niveauMatching(r.score)} size="md" />
                  </HStack>
                  <Breakdown match={r} />
                  <SkillLists match={r} />
                  <HStack gap={2} justify="between" vAlign="start" wrap="wrap">
                    <VStack width="100%" maxWidth={560}>
                      <WhyButton
                        load={() =>
                          call(
                            api.GET('/organisme/offres/{offre_id}/candidats-recommandes/{etudiant_id}/explication', {
                              params: {path: {offre_id: id, etudiant_id: r.etudiant.id}},
                            }),
                          )
                        }
                      />
                    </VStack>
                    {r.candidature_id && <Button label={t.org.openApplication} href={`/organisme/candidatures/${r.candidature_id}`} />}
                  </HStack>
                </VStack>
              </Card>
            ))}
          </VStack>
        )}
      </Loaded>
    </VStack>
  );
}
