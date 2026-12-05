/** CU29 Vérifier les organismes: verify (VERIFIE) or refuse with a motif (REFUSE); the representative is notified. */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {ResponsiveTable} from '../../components/ResponsiveTable';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {organismeStatut} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ConfirmDialog} from '../../components/ConfirmDialog';
import {Loaded} from '../../components/States';

type O = Schemas['OrganismeOut'];
const FILTERS = ['EN_ATTENTE_VERIFICATION', 'VERIFIE', 'REFUSE', ''];

export default function AdminOrganismesPage() {
  const [statut, setStatut] = useState('EN_ATTENTE_VERIFICATION');
  const list = useApi(() => call(api.GET('/admin/organismes', {params: {query: {statut: statut || undefined}}})), [statut]);
  const {run, isPending} = useRun();
  const [refusing, setRefusing] = useState<O | null>(null);
  const columns = [
    {
      key: 'nom',
      header: t.signup.orgName,
      renderCell: (o: O) => (
        <VStack gap={0.5}>
          <Text weight="semibold">{o.raison_sociale}</Text>
          <Text type="supporting" color="secondary">
            {[o.secteur, o.adresse, o.site_web].filter(Boolean).join(' · ')}
          </Text>
        </VStack>
      ),
    },
    {key: 'just', header: t.admin.proof, renderCell: (o: O) => <Text color={o.justificatif ? undefined : 'secondary'}>{o.justificatif ?? t.common.notProvided}</Text>},
    {key: 'date', header: t.admin.created, renderCell: (o: O) => formatDate(o.date_creation)},
    {
      key: 'statut',
      header: t.org.status,
      renderCell: (o: O) => (
        <VStack gap={0.5}>
          <StatusBadge status={organismeStatut(o.statut)} />
          {o.motif_refus && (
            <Text type="supporting" color="secondary">
              {o.motif_refus}
            </Text>
          )}
        </VStack>
      ),
    },
    {
      key: 'actions',
      header: '',
      renderCell: (o: O) =>
        o.statut === 'EN_ATTENTE_VERIFICATION' && (
          <HStack gap={1} wrap="wrap">
            <Button
              label={t.admin.verify}
              size="sm"
              variant="primary"
              isLoading={isPending(`v${o.id}`)}
              onClick={async () => {
                await run(`v${o.id}`, () => call(api.POST('/admin/organismes/{org_id}/valider', {params: {path: {org_id: o.id}}})), t.admin.verified(o.raison_sociale));
                await list.reload();
              }}
            />
            <Button label={t.admin.refuse} size="sm" variant="secondary" onClick={() => setRefusing(o)} />
          </HStack>
        ),
    },
  ];
  return (
    <VStack gap={5}>
      <PageHeader title={t.admin.orgsTitle} description={t.admin.orgsText} />
      <SegmentedControl label={t.admin.filter} value={statut} onChange={setStatut}>
        {FILTERS.map(f => (
          <SegmentedControlItem key={f || 'all'} value={f} label={f ? organismeStatut(f).label : t.common.all} />
        ))}
      </SegmentedControl>
      <Loaded state={list} empty={{when: d => !d.length, title: t.admin.noOrgsTitle, description: t.admin.noOrgsText}}>
        {rows => (
          <Card padding={0}>
            <ResponsiveTable data={rows} columns={columns} idKey="id" />
          </Card>
        )}
      </Loaded>
      <ConfirmDialog
        isOpen={!!refusing}
        title={refusing ? t.admin.refuseTitle(refusing.raison_sociale) : ''}
        actionLabel={t.admin.refuse}
        isPending={isPending('refuse')}
        reason={{label: t.admin.refuseReason, isRequired: true}}
        onCancel={() => setRefusing(null)}
        onConfirm={async motif => {
          if (!refusing) return;
          await run('refuse', () => call(api.POST('/admin/organismes/{org_id}/refuser', {params: {path: {org_id: refusing.id}}, body: {motif: motif ?? ''}})), t.admin.refused(refusing.raison_sociale));
          setRefusing(null);
          await list.reload();
        }}
      />
    </VStack>
  );
}
