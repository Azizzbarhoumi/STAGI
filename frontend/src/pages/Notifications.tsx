import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {List, ListItem} from '@astryxdesign/core/List';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../api/client';
import {useNotifications} from '../auth/NotificationsContext';
import {useApi} from '../lib/useApi';
import {formatDateTime} from '../lib/dates';
import {t} from '../lib/i18n';
import {PageHeader} from '../components/PageHeader';
import {EmptyState, ErrorBanner, Loading} from '../components/States';

/** Backend links point at API paths; map the ones that have a screen. */
function screenFor(link: string | null | undefined): string | undefined {
  if (!link) return undefined;
  if (link.startsWith('/etudiant/candidatures') || link.startsWith('/etudiant/entretiens')) return '/student/applications';
  const offer = link.match(/^\/etudiant\/offres\/(\d+)/);
  if (offer) return `/student/offers/${offer[1]}`;
  const cand = link.match(/^\/entreprise\/candidatures\/(\d+)/);
  if (cand) return `/company/applications/${cand[1]}`;
  if (link.startsWith('/entreprise/entretiens')) return '/company/interviews';
  if (link.startsWith('/entreprise/offres')) return '/company/offers';
  if (link.startsWith('/entreprise/profil')) return '/company/profile';
  if (link.startsWith('/admin/entreprises')) return '/admin/companies';
  return undefined;
}

export default function NotificationsPage() {
  const showToast = useToast();
  const bell = useNotifications();
  const [busy, setBusy] = useState<number | 'all' | null>(null);
  const list = useApi(() => call(api.GET('/notifications')));
  const items: Schemas['NotificationOut'][] = list.data ?? [];
  const unread = items.filter(n => !n.lue).length;

  const run = async (key: number | 'all', action: () => Promise<unknown>) => {
    setBusy(key);
    try {
      await action();
      await Promise.all([list.reload(), bell.refresh()]);
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setBusy(null);
    }
  };

  let body;
  if (list.isLoading && !list.data) body = <Loading />;
  else if (list.error) body = <ErrorBanner error={list.error} onRetry={() => void list.reload()} />;
  else if (!items.length) body = <EmptyState title={t.notifications.emptyTitle} description={t.notifications.emptyText} />;
  else
    body = (
      <Card padding={0}>
        <List hasDividers>
          {items.map(n => {
            const to = screenFor(n.lien);
            return (
              <ListItem
                key={n.id}
                align="start"
                label={<Text weight={n.lue ? 'normal' : 'semibold'}>{n.message}</Text>}
                description={<Text type="supporting" color="secondary">{formatDateTime(n.date_creation)}</Text>}
                startContent={n.lue ? undefined : <Badge label={t.notifications.unread} variant="yellow" />}
                endContent={
                  <HStack gap={2}>
                    {to && <Button label={t.notifications.open} size="sm" href={to} />}
                    {!n.lue && (
                      <Button
                        label={t.notifications.markRead}
                        size="sm"
                        variant="ghost"
                        isLoading={busy === n.id}
                        isDisabled={busy !== null && busy !== n.id}
                        onClick={() => void run(n.id, () => call(api.POST('/notifications/{notif_id}/lue', {params: {path: {notif_id: n.id}}})))}
                      />
                    )}
                  </HStack>
                }
              />
            );
          })}
        </List>
      </Card>
    );

  return (
    <VStack gap={5}>
      <PageHeader
        title={t.notifications.title}
        actions={
          unread > 0 && (
            <Button
              label={t.notifications.markAllRead}
              isLoading={busy === 'all'}
              isDisabled={busy !== null && busy !== 'all'}
              onClick={() => void run('all', () => call(api.POST('/notifications/tout-lu')))}
            />
          )
        }
      />
      {body}
    </VStack>
  );
}
