/** CU30 Modérer les comptes: suspend (the account is signed out at once) or reactivate. */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {ResponsiveTable} from '../../components/ResponsiveTable';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {compteStatut, ROLE_LABEL} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {Loaded} from '../../components/States';

type U = Schemas['UtilisateurOut'];

export default function UtilisateursPage() {
  const [role, setRole] = useState('');
  const list = useApi(() => call(api.GET('/admin/utilisateurs', {params: {query: {role: role || undefined}}})), [role]);
  const {run, isPending} = useRun();
  const act = async (u: U, kind: 'suspendre' | 'reactiver') => {
    const path = {params: {path: {user_id: u.id}}};
    await run(
      `${kind}${u.id}`,
      (): Promise<unknown> =>
        kind === 'suspendre' ? call(api.POST('/admin/utilisateurs/{user_id}/suspendre', path)) : call(api.POST('/admin/utilisateurs/{user_id}/reactiver', path)),
      kind === 'suspendre' ? t.admin.suspended : t.admin.reactivated,
    );
    await list.reload();
  };
  const columns = [
    {
      key: 'nom',
      header: t.admin.name,
      renderCell: (u: U) => (
        <VStack gap={0.5}>
          <Text weight="semibold">{u.nom}</Text>
          <Text type="supporting" color="secondary">
            {[u.email, u.organisme].filter(Boolean).join(' · ')}
          </Text>
        </VStack>
      ),
    },
    {key: 'role', header: t.admin.role, renderCell: (u: U) => ROLE_LABEL[u.role] ?? u.role},
    {key: 'date', header: t.admin.created, renderCell: (u: U) => formatDate(u.date_inscription)},
    {key: 'statut', header: t.org.status, renderCell: (u: U) => <StatusBadge status={compteStatut(u.statut)} />},
    {
      key: 'actions',
      header: '',
      renderCell: (u: U) =>
        u.role === 'administrateur' ? null : u.statut === 'SUSPENDU' ? (
          <Button label={t.admin.reactivate} size="sm" isLoading={isPending(`reactiver${u.id}`)} onClick={() => void act(u, 'reactiver')} />
        ) : (
          <Button label={t.admin.suspend} size="sm" variant="secondary" isLoading={isPending(`suspendre${u.id}`)} onClick={() => void act(u, 'suspendre')} />
        ),
    },
  ];
  return (
    <VStack gap={5}>
      <PageHeader title={t.admin.usersTitle} description={t.admin.usersText} />
      <SegmentedControl label={t.admin.role} value={role} onChange={setRole}>
        {['', 'etudiant', 'representant', 'administrateur'].map(r => (
          <SegmentedControlItem key={r || 'all'} value={r} label={r ? ROLE_LABEL[r] : t.common.all} />
        ))}
      </SegmentedControl>
      <Loaded state={list}>
        {rows => (
          <Card padding={0}>
            <ResponsiveTable data={rows} columns={columns} idKey="id" />
          </Card>
        )}
      </Loaded>
    </VStack>
  );
}
