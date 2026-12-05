/** One interview (CU24): date in Tunis time, place or link, status, and the actions allowed by its state machine. */
import type {ReactNode} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Link} from '@astryxdesign/core/Link';
import type {Schemas} from '../api/client';
import {formatDateTime} from '../lib/dates';
import {entretienStatut} from '../lib/status';
import {t} from '../lib/i18n';
import {StatusBadge} from './StatusBadge';

export function InterviewCard({e, title, actions}: {e: Schemas['EntretienOut']; title: ReactNode; actions?: ReactNode}) {
  return (
    <Card>
      <VStack gap={2}>
        <HStack gap={3} justify="between" vAlign="start" wrap="wrap">
          <VStack gap={0.5}>
            <Text size="lg" weight="bold">
              {formatDateTime(e.date_heure)}
            </Text>
            {title}
          </VStack>
          <StatusBadge status={entretienStatut(e.statut)} />
        </HStack>
        {e.lieu && <Text>{`${t.interviews.place} : ${e.lieu}`}</Text>}
        {e.lien && (
          <Link href={e.lien} target="_blank">
            {e.lien}
          </Link>
        )}
        {e.commentaire && <Text color="secondary">{e.commentaire}</Text>}
        {e.statut === 'ANNULE' && <Text color="secondary">{t.interviews.cancelledBy(e.annule_par)}</Text>}
        {actions && (
          <HStack gap={2} justify="end" wrap="wrap">
            {actions}
          </HStack>
        )}
      </VStack>
    </Card>
  );
}
