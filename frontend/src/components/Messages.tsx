/** CU26 Échanger des messages dans une candidature (student and organisme side). */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {TextArea} from '@astryxdesign/core/TextArea';
import {Button} from '@astryxdesign/core/Button';
import {api, call} from '../api/client';
import {useApi, useRun} from '../lib/useApi';
import {formatDateTime} from '../lib/dates';
import {t} from '../lib/i18n';
import {Loaded} from './States';

export function Messages({candidatureId, isClosed = false}: {candidatureId: number; isClosed?: boolean}) {
  const path = {params: {path: {cand_id: candidatureId}}};
  const msgs = useApi(() => call(api.GET('/candidatures/{cand_id}/messages', path)), [candidatureId]);
  const [text, setText] = useState('');
  const {run, isPending} = useRun();
  const send = async () => {
    if (!text.trim()) return;
    const r = await run('send', () => call(api.POST('/candidatures/{cand_id}/messages', {...path, body: {contenu: text.trim()}})));
    if (r) {
      setText('');
      await msgs.reload();
    }
  };
  return (
    <Card>
      <VStack gap={4}>
        <Heading level={2}>{t.messages.title}</Heading>
        <Loaded state={msgs}>
          {list =>
            list.length ? (
              <VStack gap={3}>
                {list.map(m => (
                  <Card key={m.id} variant={m.est_moi ? 'muted' : undefined}>
                    <VStack gap={1}>
                      <HStack gap={2} justify="between" wrap="wrap">
                        <Text weight="semibold">{m.est_moi ? t.messages.me : m.auteur_nom}</Text>
                        <Text type="supporting" color="secondary">
                          {formatDateTime(m.date_envoi)}
                        </Text>
                      </HStack>
                      <Text display="block">{m.contenu}</Text>
                    </VStack>
                  </Card>
                ))}
              </VStack>
            ) : (
              <Text color="secondary">{t.messages.none}</Text>
            )
          }
        </Loaded>
        {isClosed ? (
          <Text color="secondary">{t.messages.closed}</Text>
        ) : (
          <VStack gap={2}>
            <TextArea label={t.messages.label} value={text} onChange={setText} rows={2} maxLength={2000} />
            <HStack justify="end">
              <Button label={t.messages.send} variant="primary" isLoading={isPending('send')} isDisabled={!text.trim()} onClick={() => void send()} />
            </HStack>
          </VStack>
        )}
      </VStack>
    </Card>
  );
}
