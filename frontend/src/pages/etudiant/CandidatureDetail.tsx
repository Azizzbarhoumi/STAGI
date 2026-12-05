/** CU14 detail and history, CU15 Retirer, CU24 interviews, CU16 proposition, CU26 messages. */
import {useState} from 'react';
import {useParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {MetadataList, MetadataListItem} from '@astryxdesign/core/MetadataList';
import {api, call} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {candidatureStatut, niveauMatching} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ScoreCell} from '../../components/ScoreGauge';
import {History} from '../../components/History';
import {Messages} from '../../components/Messages';
import {InterviewCard} from '../../components/InterviewCard';
import {ProposalCard} from '../../components/ProposalCard';
import {ConfirmDialog} from '../../components/ConfirmDialog';
import {Loaded} from '../../components/States';

export default function CandidatureDetailPage() {
  const id = Number(useParams().id);
  const cand = useApi(() => call(api.GET('/etudiant/candidatures/{cand_id}', {params: {path: {cand_id: id}}})), [id]);
  const [isWithdrawing, setIsWithdrawing] = useState(false);
  const {run, isPending} = useRun();
  return (
    <Loaded state={cand}>
      {c => (
        <VStack gap={5}>
          <PageHeader
            title={t.applications.detailTitle(c.offre.titre)}
            description={c.offre.organisme.raison_sociale}
            actions={
              <>
                {c.actions_possibles.includes('retirer') && <Button label={t.applications.withdraw} variant="destructive" onClick={() => setIsWithdrawing(true)} />}
                <Button label={t.common.back} variant="ghost" href="/etudiant/candidatures" />
              </>
            }
          />
          <Grid columns={{minWidth: 340, max: 2}} gap={4} align="start">
            <VStack gap={4}>
              <Card>
                <VStack gap={4}>
                  <HStack gap={4} justify="between" vAlign="center" wrap="wrap">
                    <StatusBadge status={candidatureStatut(c.statut)} />
                    <ScoreCell score={c.score_matching} level={niveauMatching(c.score_matching)} />
                  </HStack>
                  <MetadataList label={{width: 150}}>
                    <MetadataListItem label={t.applications.sent}>
                      <Text>{formatDateTime(c.date_depot)}</Text>
                    </MetadataListItem>
                    <MetadataListItem label={t.applications.cvSent}>
                      <Text>{`${c.cv_nom} (${t.cv.version(c.cv_version)})`}</Text>
                    </MetadataListItem>
                  </MetadataList>
                  <VStack gap={1}>
                    <Text type="label" color="secondary">
                      {t.applications.letter}
                    </Text>
                    <Text display="block" color={c.lettre_motivation ? undefined : 'secondary'}>
                      {c.lettre_motivation || t.applications.noLetter}
                    </Text>
                  </VStack>
                  <Button label={t.offers.view} variant="secondary" href={`/etudiant/offres/${c.offre.id}`} />
                </VStack>
              </Card>
              {c.proposition && <ProposalCard p={c.proposition} onChanged={() => void cand.reload()} />}
              {c.entretiens.map(e => (
                <InterviewCard
                  key={e.id}
                  e={e}
                  title={<Text color="secondary">{t.nav.interviews}</Text>}
                  actions={
                    <>
                      {e.actions_possibles?.includes('confirmer') && (
                        <Button
                          label={t.interviews.confirm}
                          variant="primary"
                          isLoading={isPending(`c${e.id}`)}
                          onClick={async () => {
                            await run(`c${e.id}`, () => call(api.POST('/etudiant/entretiens/{ent_id}/confirmer', {params: {path: {ent_id: e.id}}})), t.interviews.confirmed);
                            await cand.reload();
                          }}
                        />
                      )}
                    </>
                  }
                />
              ))}
              <Card>
                <VStack gap={2}>
                  <Heading level={2}>{t.applications.history}</Heading>
                  <History rows={c.historique} />
                </VStack>
              </Card>
            </VStack>
            <Messages candidatureId={c.id} isClosed={c.statut === 'RETIREE'} />
          </Grid>
          <ConfirmDialog
            isOpen={isWithdrawing}
            title={t.applications.withdrawTitle}
            text={t.applications.withdrawText}
            actionLabel={t.applications.withdraw}
            isPending={isPending('withdraw')}
            onCancel={() => setIsWithdrawing(false)}
            onConfirm={async () => {
              await run('withdraw', () => call(api.POST('/etudiant/candidatures/{cand_id}/retirer', {params: {path: {cand_id: c.id}}})), t.applications.withdrawn);
              setIsWithdrawing(false);
              await cand.reload();
            }}
          />
        </VStack>
      )}
    </Loaded>
  );
}
