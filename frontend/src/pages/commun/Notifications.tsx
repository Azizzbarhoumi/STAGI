/** CU27 Consulter ses notifications (CU35 creates them at each business event). */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {Switch} from '@astryxdesign/core/Switch';
import {List, ListItem} from '@astryxdesign/core/List';
import {api, call} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {formatDateTime} from '../../lib/dates';
import {NOTIFICATION_TYPE} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {Loaded} from '../../components/States';

export default function NotificationsPage() {
  const [unreadOnly, setUnreadOnly] = useState(false);
  const list = useApi(() => call(api.GET('/notifications', {params: {query: {non_lues: unreadOnly || undefined}}})), [unreadOnly]);
  const {run, isPending} = useRun();
  const markRead = async (id: number) => {
    await run(`r${id}`, () => call(api.POST('/notifications/{notif_id}/lue', {params: {path: {notif_id: id}}})));
    await list.reload();
  };
  return (
    <VStack gap={5}>
      <PageHeader
        title={t.notifications.title}
        description={t.notifications.text}
        actions={
          <Button
            label={t.notifications.markAll}
            variant="secondary"
            isLoading={isPending('all')}
            onClick={async () => {
              await run('all', () => call(api.POST('/notifications/tout-lu')));
              await list.reload();
            }}
          />
        }
      />
      <Switch label={t.notifications.unreadOnly} value={unreadOnly} onChange={setUnreadOnly} />
      <Loaded state={list} empty={{when: d => !d.length, title: t.notifications.noneTitle, description: t.notifications.noneText}}>
        {rows => (
          <Card padding={0}>
            <List hasDividers>
              {rows.map(n => (
                <ListItem
                  key={n.id}
                  align="first-line"
                  label={<Text weight={n.lue ? 'normal' : 'semibold'}>{n.message}</Text>}
                  description={
                    <HStack gap={2} vAlign="center" wrap="wrap">
                      <Badge label={NOTIFICATION_TYPE[n.type] ?? n.type} />
                      {!n.lue && <Badge label={t.notifications.unread} variant="red" />}
                      <Text type="supporting" color="secondary">
                        {formatDateTime(n.date_envoi)}
                      </Text>
                    </HStack>
                  }
                  endContent={
                    <HStack gap={2} wrap="wrap">
                      {n.lien && (
                        <Button
                          label={t.notifications.open}
                          size="sm"
                          href={n.lien}
                          onClick={() => {
                            if (!n.lue) void markRead(n.id);
                          }}
                        />
                      )}
                      {!n.lue && <Button label={t.notifications.markRead} size="sm" variant="ghost" isLoading={isPending(`r${n.id}`)} onClick={() => void markRead(n.id)} />}
                    </HStack>
                  }
                />
              ))}
            </List>
          </Card>
        )}
      </Loaded>
    </VStack>
  );
}
