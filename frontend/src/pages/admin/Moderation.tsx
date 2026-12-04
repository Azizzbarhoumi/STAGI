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
import {useApi} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {offerStatus} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ReasonDialog} from '../../components/ReasonDialog';
import {EmptyState, ErrorBanner, Loading} from '../../components/States';

type Offer = Schemas['OffreOut'];
const FILTERS = ['publiee', 'signalee', 'brouillon', 'fermee', 'all'];

export default function ModerationPage() {
  const showToast = useToast();
  const [filter, setFilter] = useState('publiee');
  const list = useApi(() => call(api.GET('/admin/offres', {params: {query: {statut: filter === 'all' ? undefined : filter}}})), [filter]);
  const [busy, setBusy] = useState<string | null>(null);
  const [toFlag, setToFlag] = useState<Offer | null>(null);

  const run = async (key: string, action: () => Promise<unknown>, done: string) => {
    setBusy(key);
    try {
      await action();
      showToast({body: done});
      setToFlag(null);
      await list.reload();
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setBusy(null);
    }
  };

  const columns = [
    {
      key: 'titre',
      header: t.company.columns.title,
      renderCell: (o: Offer) => (
        <VStack gap={0.5}>
          <Text weight="semibold">{o.titre}</Text>
          <Text type="supporting" color="secondary">
            {`${o.entreprise.nom} · ${o.ville} · ${t.common.months(o.duree)}`}
          </Text>
        </VStack>
      ),
    },
    {key: 'statut', header: t.admin.status, renderCell: (o: Offer) => <StatusBadge status={offerStatus(o.statut)} />},
    {key: 'date_publication', header: t.offers.publishedLabel, renderCell: (o: Offer) => formatDate(o.date_publication) || t.common.none},
    {key: 'motif', header: t.admin.reason, renderCell: (o: Offer) => o.motif_signalement ?? ''},
    {
      key: 'actions',
      header: t.common.actions,
      renderCell: (o: Offer) =>
        o.statut === 'signalee' ? (
          <Button
            label={t.admin.unflag}
            size="sm"
            isLoading={busy === `restore-${o.id}`}
            isDisabled={busy !== null}
            onClick={() =>
              void run(`restore-${o.id}`, () => call(api.POST('/admin/offres/{offre_id}/retablir', {params: {path: {offre_id: o.id}}})), t.admin.restoredToast)
            }
          />
        ) : o.statut === 'publiee' ? (
          <Button label={t.admin.flag} size="sm" variant="ghost" isDisabled={busy !== null} onClick={() => setToFlag(o)} />
        ) : null,
    },
  ];

  let body;
  if (list.isLoading && !list.data) body = <Loading />;
  else if (list.error) body = <ErrorBanner error={list.error} onRetry={() => void list.reload()} />;
  else
    body = (
      <Card padding={0}>
        <Table data={list.data ?? []} columns={columns} idKey="id" hasHover emptyState={<EmptyState title={t.admin.noOffersTitle} />} />
      </Card>
    );

  return (
    <VStack gap={5}>
      <PageHeader title={t.admin.moderationTitle} description={t.admin.moderationText} />
      <HStack>
        <SegmentedControl label={t.admin.statusFilter} value={filter} onChange={setFilter}>
          {FILTERS.map(f => (
            <SegmentedControlItem key={f} value={f} label={f === 'all' ? t.common.all : offerStatus(f).label} />
          ))}
        </SegmentedControl>
      </HStack>
      {body}
      <ReasonDialog
        isOpen={toFlag !== null}
        title={toFlag ? t.admin.flagTitle(toFlag.titre) : ''}
        label={t.admin.flagReason}
        actionLabel={t.admin.flag}
        isPending={busy === 'flag'}
        onCancel={() => setToFlag(null)}
        onConfirm={motif => {
          if (!toFlag) return;
          const o = toFlag;
          void run('flag', () => call(api.POST('/admin/offres/{offre_id}/signaler', {params: {path: {offre_id: o.id}}, body: {motif}})), t.admin.flaggedToast);
        }}
      />
    </VStack>
  );
}
