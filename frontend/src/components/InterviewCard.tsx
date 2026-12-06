/**
 * One interview (CU24): while PLANIFIE it shows the proposed slots (or ``choice``, the student's slot picker of
 * CU40); once a slot is chosen, that date in Tunis time. Place or link, status, and the actions its state allows.
 */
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

export function InterviewCard({
  e,
  title,
  actions,
  choice,
  isOrganisme = false,
}: {
  e: Schemas['EntretienOut'];
  title: ReactNode;
  actions?: ReactNode;
  choice?: ReactNode;
  /** the organisme's view: says when a confirmed interview can be marked as done */
  isOrganisme?: boolean;
}) {
  const isWaiting = e.statut === 'PLANIFIE';
  return (
    <Card>
      <VStack gap={2}>
        <HStack gap={3} justify="between" vAlign="start" wrap="wrap">
          <VStack gap={0.5}>
            <Text size="lg" weight="bold">
              {isWaiting ? (choice ? t.interviews.proposedSlots : t.interviews.waitingChoice) : formatDateTime(e.date_heure)}
            </Text>
            {title}
          </VStack>
          <StatusBadge status={entretienStatut(e.statut)} />
        </HStack>
        {isWaiting &&
          (choice ?? (
            <VStack gap={0.5}>
              <Text type="label" color="secondary">
                {t.interviews.proposedSlots}
              </Text>
              {e.creneaux.map(s => (
                <Text key={s}>{formatDateTime(s)}</Text>
              ))}
            </VStack>
          ))}
        {e.lieu && <Text>{`${t.interviews.place} : ${e.lieu}`}</Text>}
        {e.lien && (
          <Link href={e.lien} target="_blank">
            {e.lien}
          </Link>
        )}
        {e.commentaire && <Text color="secondary">{e.commentaire}</Text>}
        {isOrganisme && e.statut === 'CONFIRME' && !e.actions_possibles?.includes('terminer') && (
          <Text type="supporting" color="secondary">
            {t.interviews.finishAfter(formatDateTime(e.date_heure))}
          </Text>
        )}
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
