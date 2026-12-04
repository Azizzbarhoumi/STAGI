import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {Divider} from '@astryxdesign/core/Divider';
import {TextArea} from '@astryxdesign/core/TextArea';
import {AlertDialog} from '@astryxdesign/core/AlertDialog';
import {Dialog, DialogHeader} from '@astryxdesign/core/Dialog';
import {List, ListItem} from '@astryxdesign/core/List';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useNotifications} from '../../auth/NotificationsContext';
import {useApi} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {applicationStatus, interviewStatus, INTERVIEW_MODE, matchLevel} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ScoreCell} from '../../components/ScoreGauge';
import {EmptyState, ErrorBanner, Loading} from '../../components/States';

type Application = Schemas['CandidatureEtudiantOut'];
type Interview = Schemas['EntretienOut'];
type Confirm = {kind: 'withdraw'; app: Application} | {kind: 'cancel'; interview: Interview} | null;

export default function MyApplicationsPage() {
  const showToast = useToast();
  const bell = useNotifications();
  const apps = useApi(() => call(api.GET('/etudiant/candidatures')));
  const [busy, setBusy] = useState<string | null>(null);
  const [confirm, setConfirm] = useState<Confirm>(null);
  const [editing, setEditing] = useState<Application | null>(null);
  const [message, setMessage] = useState('');

  const run = async (key: string, action: () => Promise<unknown>, done: string) => {
    setBusy(key);
    try {
      await action();
      showToast({body: done});
      setConfirm(null);
      setEditing(null);
      await Promise.all([apps.reload(), bell.refresh()]);
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setBusy(null);
    }
  };

  const interviewRow = (e: Interview) => (
    <ListItem
      key={e.id}
      align="start"
      label={<Text weight="medium">{`${t.applications.interview}: ${formatDateTime(e.date_heure)}`}</Text>}
      description={
        <VStack gap={0.5}>
          <Text type="supporting">{`${t.applications.mode}: ${INTERVIEW_MODE[e.mode] ?? e.mode}`}</Text>
          {e.lieu && <Text type="supporting">{`${t.applications.place}: ${e.lieu}`}</Text>}
          {e.commentaire && <Text type="supporting" color="secondary">{`${t.applications.note}: ${e.commentaire}`}</Text>}
        </VStack>
      }
      endContent={
        <HStack gap={2} vAlign="center">
          <StatusBadge status={interviewStatus(e.statut)} />
          {e.statut === 'propose' && (
            <Button
              label={t.applications.confirmInterview}
              variant="primary"
              size="sm"
              isLoading={busy === `confirm-${e.id}`}
              isDisabled={busy !== null}
              onClick={() =>
                void run(
                  `confirm-${e.id}`,
                  () => call(api.POST('/etudiant/entretiens/{ent_id}/confirmer', {params: {path: {ent_id: e.id}}})),
                  t.applications.interviewConfirmed,
                )
              }
            />
          )}
          {(e.statut === 'propose' || e.statut === 'confirme') && (
            <Button
              label={t.applications.cancelInterview}
              size="sm"
              isDisabled={busy !== null}
              onClick={() => setConfirm({kind: 'cancel', interview: e})}
            />
          )}
        </HStack>
      }
    />
  );

  let body;
  if (apps.isLoading && !apps.data) body = <Loading />;
  else if (apps.error) body = <ErrorBanner error={apps.error} onRetry={() => void apps.reload()} />;
  else if (!apps.data?.length)
    body = (
      <EmptyState
        title={t.applications.emptyTitle}
        description={t.applications.emptyText}
        actions={<Button label={t.nav.recommendations} variant="primary" href="/student/recommendations" />}
      />
    );
  else
    body = (
      <VStack gap={4}>
        {apps.data.map(a => {
          const canWithdraw = ['soumise', 'preselectionnee', 'entretien'].includes(a.statut);
          return (
            <Card key={a.id}>
              <VStack gap={3}>
                <HStack gap={4} justify="between" vAlign="start">
                  <VStack gap={1}>
                    <Link href={`/student/offers/${a.offre.id}`} size="lg" weight="semibold">
                      {a.offre.titre}
                    </Link>
                    <Text color="secondary">
                      {`${t.offers.meta(a.offre.entreprise.nom, a.offre.ville, t.common.months(a.offre.duree))} · ${t.applications.sent(formatDateTime(a.date_depot))}`}
                    </Text>
                  </VStack>
                  <HStack gap={4} vAlign="center">
                    {a.score_matching != null && (
                      <VStack gap={0.5} hAlign="end">
                        <Text type="supporting" color="secondary">
                          {t.score.match}
                        </Text>
                        <ScoreCell score={a.score_matching} level={matchLevel(a.score_matching)} />
                      </VStack>
                    )}
                    <StatusBadge status={applicationStatus(a.statut)} />
                  </HStack>
                </HStack>
                {a.message && <Text>{`${t.offers.message}: ${a.message}`}</Text>}
                {a.entretiens.length > 0 && (
                  <>
                    <Divider />
                    <List>{a.entretiens.map(interviewRow)}</List>
                  </>
                )}
                {(a.statut === 'soumise' || canWithdraw) && (
                  <HStack gap={2} justify="end">
                    {a.statut === 'soumise' && (
                      <Button
                        label={t.applications.editMessage}
                        size="sm"
                        isDisabled={busy !== null}
                        onClick={() => {
                          setMessage(a.message ?? '');
                          setEditing(a);
                        }}
                      />
                    )}
                    {canWithdraw && (
                      <Button
                        label={t.applications.withdraw}
                        size="sm"
                        variant="ghost"
                        isDisabled={busy !== null}
                        onClick={() => setConfirm({kind: 'withdraw', app: a})}
                      />
                    )}
                  </HStack>
                )}
              </VStack>
            </Card>
          );
        })}
      </VStack>
    );

  return (
    <VStack gap={5}>
      <PageHeader title={t.applications.title} description={t.applications.text} />
      {body}
      <AlertDialog
        isOpen={confirm?.kind === 'withdraw'}
        onOpenChange={o => !o && setConfirm(null)}
        title={t.applications.withdrawTitle}
        description={t.applications.withdrawText}
        actionLabel={t.applications.withdraw}
        cancelLabel={t.common.cancel}
        isActionLoading={busy === 'withdraw'}
        onAction={() => {
          if (confirm?.kind !== 'withdraw') return;
          const id = confirm.app.id;
          void run(
            'withdraw',
            () => call(api.POST('/etudiant/candidatures/{cand_id}/retirer', {params: {path: {cand_id: id}}})),
            t.applications.withdrawn,
          );
        }}
      />
      <AlertDialog
        isOpen={confirm?.kind === 'cancel'}
        onOpenChange={o => !o && setConfirm(null)}
        title={t.applications.cancelInterviewTitle}
        description={t.applications.cancelInterviewText}
        actionLabel={t.applications.cancelInterview}
        cancelLabel={t.common.close}
        isActionLoading={busy === 'cancel'}
        onAction={() => {
          if (confirm?.kind !== 'cancel') return;
          const id = confirm.interview.id;
          void run(
            'cancel',
            () => call(api.POST('/etudiant/entretiens/{ent_id}/annuler', {params: {path: {ent_id: id}}})),
            t.applications.interviewCancelled,
          );
        }}
      />
      <Dialog isOpen={editing !== null} onOpenChange={o => !o && setEditing(null)} width={520} purpose="form">
        <DialogHeader title={t.applications.editMessage} subtitle={editing?.offre.titre} onOpenChange={o => !o && setEditing(null)} />
        <VStack gap={4} padding={4}>
          <TextArea label={t.offers.message} value={message} onChange={setMessage} rows={4} maxLength={1000} />
          <HStack gap={2} justify="end">
            <Button label={t.common.cancel} onClick={() => setEditing(null)} />
            <Button
              label={t.common.save}
              variant="primary"
              isLoading={busy === 'message'}
              onClick={() => {
                if (!editing) return;
                const id = editing.id;
                void run(
                  'message',
                  () =>
                    call(
                      api.PATCH('/etudiant/candidatures/{cand_id}', {
                        params: {path: {cand_id: id}},
                        body: {message: message.trim() || null},
                      }),
                    ),
                  t.applications.messageSaved,
                );
              }}
            />
          </HStack>
        </VStack>
      </Dialog>
    </VStack>
  );
}
