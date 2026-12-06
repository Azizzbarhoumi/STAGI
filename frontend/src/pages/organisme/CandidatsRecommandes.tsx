/**
 * CU22 Consulter les candidats recommandés (includes CU34), CU36 "Pourquoi ?" for each candidate, and CU51 Inviter à
 * postuler: one active invitation per candidate and offer, none to a candidate who already applied, a published offer only.
 */
import {useState} from 'react';
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Badge} from '@astryxdesign/core/Badge';
import {Button} from '@astryxdesign/core/Button';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {niveauMatching, propositionStatut} from '../../lib/status';
import {formatDate} from '../../lib/dates';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ScoreHero} from '../../components/ScoreGauge';
import {Breakdown, SkillLists} from '../../components/MatchDetails';
import {WhyButton} from '../../components/WhyButton';
import {Loaded} from '../../components/States';
import {StatusBadge} from '../../components/StatusBadge';
import {ConfirmDialog} from '../../components/ConfirmDialog';

type Row = Schemas['CandidatRecommandeOut'];

export default function CandidatsRecommandesPage() {
  const id = Number(useParams().id);
  const path = {params: {path: {offre_id: id}}};
  const offre = useApi(() => call(api.GET('/organisme/offres/{offre_id}', path)), [id]);
  const list = useApi(() => call(api.GET('/organisme/offres/{offre_id}/candidats-recommandes', path)), [id]);
  const {run, isPending} = useRun();
  const [inviting, setInviting] = useState<Row | null>(null);
  const isPublished = offre.data?.statut === 'PUBLIEE';
  const invite = async (r: Row, message: string | null) => {
    const ok = await run(
      'invite',
      () => call(api.POST('/organisme/offres/{offre_id}/invitations', {...path, body: {etudiant_id: r.etudiant.id, message}})),
      t.org.invited,
    );
    setInviting(null);
    if (ok) await list.reload();
  };  return (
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
                        {!r.candidature_id && r.invitation && (
                          <HStack gap={1} vAlign="center">
                            <Text type="supporting" color="secondary">
                              {t.org.invitation}
                            </Text>
                            <StatusBadge status={propositionStatut(r.invitation.statut)} />
                          </HStack>
                        )}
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
                    <HStack gap={2} wrap="wrap">
                      {isPublished && (
                        <Button
                          label={t.org.invite}
                          variant={r.candidature_id ? 'secondary' : 'primary'}
                          isDisabled={!!r.candidature_id || r.invitation?.statut === 'ENVOYEE'}
                          tooltip={
                            r.candidature_id
                              ? t.org.hasApplied
                              : r.invitation?.statut === 'ENVOYEE'
                                ? `${t.org.invitation} · ${propositionStatut('ENVOYEE').label} · ${formatDate(r.invitation.date_expiration)}`
                                : undefined
                          }
                          onClick={() => setInviting(r)}
                        />
                      )}
                      {r.candidature_id && <Button label={t.org.openApplication} href={`/organisme/candidatures/${r.candidature_id}`} />}
                    </HStack>
                  </HStack>
                </VStack>
              </Card>
            ))}
          </VStack>
        )}
      </Loaded>
      <ConfirmDialog
        isOpen={!!inviting}
        title={inviting ? t.org.inviteTitle(`${inviting.etudiant.prenom} ${inviting.etudiant.nom}`) : ''}
        text={t.org.inviteText}
        actionLabel={t.org.invite}
        isDestructive={false}
        isPending={isPending('invite')}
        reason={{label: t.org.inviteMessage}}
        onCancel={() => setInviting(null)}
        onConfirm={m => inviting && void invite(inviting, m)}
      />
    </VStack>
  );
}
