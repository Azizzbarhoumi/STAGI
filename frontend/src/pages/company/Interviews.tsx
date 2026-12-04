import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import {Button} from '@astryxdesign/core/Button';
import {Table} from '@astryxdesign/core/Table';
import {AlertDialog} from '@astryxdesign/core/AlertDialog';
import {Dialog, DialogHeader} from '@astryxdesign/core/Dialog';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {formatDateTime, tunisInputToIso} from '../../lib/dates';
import {interviewStatus, INTERVIEW_MODE} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {draftFrom, InterviewFields, type InterviewDraft} from '../../components/InterviewForm';
import {EmptyState, ErrorBanner, Loading} from '../../components/States';

type Interview = Schemas['EntretienOut'];

export default function CompanyInterviewsPage() {
  const showToast = useToast();
  const list = useApi(() => call(api.GET('/entreprise/entretiens')));
  const [busy, setBusy] = useState<string | null>(null);
  const [toCancel, setToCancel] = useState<Interview | null>(null);
  const [editing, setEditing] = useState<Interview | null>(null);
  const [draft, setDraft] = useState<InterviewDraft | null>(null);

  const run = async (key: string, action: () => Promise<unknown>, done: string) => {
    setBusy(key);
    try {
      await action();
      showToast({body: done});
      setToCancel(null);
      setEditing(null);
      await list.reload();
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setBusy(null);
    }
  };
  const path = (e: Interview) => ({params: {path: {ent_id: e.id}}});
  const isOpen = (e: Interview) => e.statut === 'propose' || e.statut === 'confirme';

  const columns = [
    {
      key: 'student',
      header: t.company.student,
      renderCell: (e: Interview) => (
        <VStack gap={0.5}>
          <Link href={`/company/applications/${e.candidature_id}`} weight="semibold">
            {e.etudiant_nom ?? `#${e.candidature_id}`}
          </Link>
          <Text type="supporting" color="secondary">
            {e.offre_titre ?? ''}
          </Text>
        </VStack>
      ),
    },
    {
      key: 'date_heure',
      header: t.company.when,
      renderCell: (e: Interview) => (
        <VStack gap={0.5}>
          <Text weight="medium">{formatDateTime(e.date_heure)}</Text>
          <Text type="supporting" color="secondary">
            {[INTERVIEW_MODE[e.mode] ?? e.mode, e.lieu].filter(Boolean).join(' · ')}
          </Text>
        </VStack>
      ),
    },
    {key: 'statut', header: t.company.status, renderCell: (e: Interview) => <StatusBadge status={interviewStatus(e.statut)} />},
    {
      key: 'actions',
      header: t.common.actions,
      renderCell: (e: Interview) => (
        <HStack gap={1} wrap="wrap">
          {e.statut === 'confirme' && (
            <Button
              label={t.company.complete}
              size="sm"
              isLoading={busy === `done-${e.id}`}
              isDisabled={busy !== null}
              onClick={() => void run(`done-${e.id}`, () => call(api.POST('/entreprise/entretiens/{ent_id}/terminer', path(e))), t.company.completed)}
            />
          )}
          {isOpen(e) && (
            <>
              <Button
                label={t.company.reschedule}
                size="sm"
                isDisabled={busy !== null}
                onClick={() => {
                  setDraft(draftFrom(e));
                  setEditing(e);
                }}
              />
              <Button label={t.company.cancelInterview} size="sm" variant="ghost" isDisabled={busy !== null} onClick={() => setToCancel(e)} />
            </>
          )}
        </HStack>
      ),
    },
  ];

  let body;
  if (list.isLoading && !list.data) body = <Loading />;
  else if (list.error) body = <ErrorBanner error={list.error} onRetry={() => void list.reload()} />;
  else
    body = (
      <Card padding={0}>
        <Table
          data={list.data ?? []}
          columns={columns}
          idKey="id"
          hasHover
          emptyState={<EmptyState title={t.company.noInterviewsTitle} description={t.company.noInterviewsText} />}
        />
      </Card>
    );

  return (
    <VStack gap={5}>
      <PageHeader title={t.company.interviewsTitle} description={t.company.interviewsText} />
      {body}
      <AlertDialog
        isOpen={toCancel !== null}
        onOpenChange={o => !o && setToCancel(null)}
        title={t.company.cancelInterviewTitle}
        description={t.company.cancelInterviewText}
        actionLabel={t.company.cancelInterview}
        cancelLabel={t.common.close}
        isActionLoading={busy === 'cancel'}
        onAction={() => {
          if (!toCancel) return;
          const e = toCancel;
          void run('cancel', () => call(api.POST('/entreprise/entretiens/{ent_id}/annuler', path(e))), t.applications.interviewCancelled);
        }}
      />
      <Dialog isOpen={editing !== null} onOpenChange={o => !o && setEditing(null)} width={640} purpose="form">
        <DialogHeader
          title={t.company.rescheduleTitle}
          subtitle={editing ? `${editing.etudiant_nom ?? ''} · ${editing.offre_titre ?? ''}` : undefined}
          onOpenChange={o => !o && setEditing(null)}
        />
        <VStack gap={4} padding={4}>
          {draft && <InterviewFields value={draft} onChange={setDraft} />}
          <HStack gap={2} justify="end">
            <Button label={t.common.cancel} onClick={() => setEditing(null)} />
            <Button
              label={t.common.save}
              variant="primary"
              isLoading={busy === 'edit'}
              isDisabled={!draft?.when}
              onClick={() => {
                if (!editing || !draft?.when) return;
                const e = editing;
                const d = draft;
                void run(
                  'edit',
                  () =>
                    call(
                      api.PATCH('/entreprise/entretiens/{ent_id}', {
                        ...path(e),
                        body: {date_heure: tunisInputToIso(d.when!), mode: d.mode, lieu: d.place.trim() || null, commentaire: d.note.trim() || null},
                      }),
                    ),
                  t.company.rescheduled,
                );
              }}
            />
          </HStack>
        </VStack>
      </Dialog>
    </VStack>
  );
}
