import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Table} from '@astryxdesign/core/Table';
import {TextInput} from '@astryxdesign/core/TextInput';
import {AlertDialog} from '@astryxdesign/core/AlertDialog';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {ROLE_LABEL, userStatus} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {EmptyState, ErrorBanner, Loading} from '../../components/States';

type User = Schemas['UtilisateurOut'];
const ROLES = ['all', 'etudiant', 'entreprise', 'admin'];

export default function UsersPage() {
  const showToast = useToast();
  const [role, setRole] = useState('all');
  const [q, setQ] = useState('');
  const list = useApi(() => call(api.GET('/admin/utilisateurs', {params: {query: {role: role === 'all' ? undefined : role}}})), [role]);
  const [busy, setBusy] = useState<string | null>(null);
  const [toSuspend, setToSuspend] = useState<User | null>(null);

  const run = async (key: string, action: () => Promise<unknown>, done: string) => {
    setBusy(key);
    try {
      await action();
      showToast({body: done});
      setToSuspend(null);
      await list.reload();
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setBusy(null);
    }
  };

  const needle = q.trim().toLowerCase();
  const rows = (list.data ?? []).filter(u => !needle || u.nom.toLowerCase().includes(needle) || u.email.toLowerCase().includes(needle));

  const columns = [
    {
      key: 'nom',
      header: t.admin.name,
      renderCell: (u: User) => (
        <VStack gap={0.5}>
          <Text weight="semibold">{u.nom}</Text>
          <Text type="supporting" color="secondary">
            {u.email}
          </Text>
        </VStack>
      ),
    },
    {key: 'role', header: t.admin.role, renderCell: (u: User) => ROLE_LABEL[u.role] ?? u.role},
    {key: 'date_inscription', header: t.admin.registered, renderCell: (u: User) => formatDate(u.date_inscription)},
    {key: 'statut', header: t.admin.status, renderCell: (u: User) => <StatusBadge status={userStatus(u.statut)} />},
    {
      key: 'actions',
      header: t.common.actions,
      renderCell: (u: User) =>
        u.role === 'admin' ? null : u.statut === 'suspendu' ? (
          <Button
            label={t.admin.reactivate}
            size="sm"
            isLoading={busy === `on-${u.id}`}
            isDisabled={busy !== null}
            onClick={() =>
              void run(`on-${u.id}`, () => call(api.POST('/admin/utilisateurs/{user_id}/reactiver', {params: {path: {user_id: u.id}}})), t.admin.reactivated(u.nom))
            }
          />
        ) : (
          <Button label={t.admin.suspend} size="sm" variant="ghost" isDisabled={busy !== null} onClick={() => setToSuspend(u)} />
        ),
    },
  ];

  let body;
  if (list.isLoading && !list.data) body = <Loading />;
  else if (list.error) body = <ErrorBanner error={list.error} onRetry={() => void list.reload()} />;
  else
    body = (
      <Card padding={0}>
        <Table data={rows} columns={columns} idKey="id" hasHover emptyState={<EmptyState title={t.admin.noUsersTitle} />} />
      </Card>
    );

  return (
    <VStack gap={5}>
      <PageHeader title={t.admin.usersTitle} description={t.admin.usersText} />
      <HStack gap={4} vAlign="end" wrap="wrap">
        <SegmentedControl label={t.admin.role} value={role} onChange={setRole}>
          {ROLES.map(r => (
            <SegmentedControlItem key={r} value={r} label={r === 'all' ? t.admin.allRoles : ROLE_LABEL[r]} />
          ))}
        </SegmentedControl>
        <TextInput label={t.common.search} isLabelHidden value={q} onChange={setQ} placeholder={t.common.search} startIcon="search" hasClear width={300} />
      </HStack>
      {body}
      <AlertDialog
        isOpen={toSuspend !== null}
        onOpenChange={o => !o && setToSuspend(null)}
        title={toSuspend ? t.admin.suspendTitle(toSuspend.nom) : ''}
        description={t.admin.suspendText}
        actionLabel={t.admin.suspend}
        cancelLabel={t.common.cancel}
        isActionLoading={busy === 'suspend'}
        onAction={() => {
          if (!toSuspend) return;
          const u = toSuspend;
          void run('suspend', () => call(api.POST('/admin/utilisateurs/{user_id}/suspendre', {params: {path: {user_id: u.id}}})), t.admin.suspended(u.nom));
        }}
      />
    </VStack>
  );
}
