import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Table} from '@astryxdesign/core/Table';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useNotifications} from '../../auth/NotificationsContext';
import {useApi} from '../../lib/useApi';
import {companyStatus} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ReasonDialog} from '../../components/ReasonDialog';
import {EmptyState, ErrorBanner, Loading} from '../../components/States';

type Company = Schemas['EntrepriseOut'];
const FILTERS = ['en_attente', 'validee', 'rejetee', 'all'];

export default function CompaniesPage() {
  const showToast = useToast();
  const bell = useNotifications();
  const [filter, setFilter] = useState('en_attente');
  const list = useApi(() => call(api.GET('/admin/entreprises', {params: {query: {statut: filter === 'all' ? undefined : filter}}})), [filter]);
  const [busy, setBusy] = useState<string | null>(null);
  const [toReject, setToReject] = useState<Company | null>(null);

  const run = async (key: string, action: () => Promise<unknown>, done: string) => {
    setBusy(key);
    try {
      await action();
      showToast({body: done});
      setToReject(null);
      await Promise.all([list.reload(), bell.refresh()]);
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setBusy(null);
    }
  };

  const columns = [
    {
      key: 'nom',
      header: t.admin.name,
      renderCell: (c: Company) => (
        <VStack gap={0.5}>
          <Text weight="semibold">{c.nom}</Text>
          {c.description && (
            <Text type="supporting" color="secondary" maxLines={2}>
              {c.description}
            </Text>
          )}
        </VStack>
      ),
    },
    {key: 'secteur', header: t.company.sector, renderCell: (c: Company) => c.secteur ?? t.common.notProvided},
    {key: 'ville', header: t.company.city, renderCell: (c: Company) => c.ville ?? t.common.notProvided},
    {key: 'statut', header: t.admin.status, renderCell: (c: Company) => <StatusBadge status={companyStatus(c.statut)} />},
    {
      key: 'actions',
      header: t.common.actions,
      renderCell: (c: Company) =>
        c.statut === 'en_attente' || c.statut === 'rejetee' ? (
          <HStack gap={1}>
            <Button
              label={t.admin.validate}
              size="sm"
              variant="primary"
              isLoading={busy === `ok-${c.id}`}
              isDisabled={busy !== null}
              onClick={() =>
                void run(`ok-${c.id}`, () => call(api.POST('/admin/entreprises/{ent_id}/valider', {params: {path: {ent_id: c.id}}})), t.admin.validated(c.nom))
              }
            />
            {c.statut === 'en_attente' && (
              <Button label={t.admin.reject} size="sm" isDisabled={busy !== null} onClick={() => setToReject(c)} />
            )}
          </HStack>
        ) : null,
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
          emptyState={<EmptyState title={t.admin.noPendingTitle} description={t.admin.noPendingText} />}
        />
      </Card>
    );

  return (
    <VStack gap={5}>
      <PageHeader title={t.admin.pendingTitle} description={t.admin.pendingText} />
      <HStack>
        <SegmentedControl label={t.admin.statusFilter} value={filter} onChange={setFilter}>
          {FILTERS.map(f => (
            <SegmentedControlItem key={f} value={f} label={f === 'all' ? t.admin.allCompanies : companyStatus(f).label} />
          ))}
        </SegmentedControl>
      </HStack>
      {body}
      <ReasonDialog
        isOpen={toReject !== null}
        title={toReject ? t.admin.rejectTitle(toReject.nom) : ''}
        label={t.admin.rejectReason}
        actionLabel={t.admin.reject}
        isPending={busy === 'reject'}
        onCancel={() => setToReject(null)}
        onConfirm={motif => {
          if (!toReject) return;
          const c = toReject;
          void run(
            'reject',
            () => call(api.POST('/admin/entreprises/{ent_id}/rejeter', {params: {path: {ent_id: c.id}}, body: {motif}})),
            t.admin.rejected(c.nom),
          );
        }}
      />
    </VStack>
  );
}
