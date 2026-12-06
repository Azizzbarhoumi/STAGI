/** CU41 Consulter une proposition and CU16 Répondre, for a PFE subject (student) and its status (organisme). */
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {api, call, type Schemas} from '../api/client';
import {useAuth} from '../auth/AuthContext';
import {useRun} from '../lib/useApi';
import {formatDateTime} from '../lib/dates';
import {propositionStatut} from '../lib/status';
import {t} from '../lib/i18n';
import {StatusBadge} from './StatusBadge';

export function ProposalCard({p, onChanged, showOffer = false}: {p: Schemas['PropositionOut']; onChanged?: () => void; showOffer?: boolean}) {
  const {role} = useAuth();
  const {run, isPending} = useRun();
  const answer = async (accepte: boolean) => {
    await run(
      accepte ? 'yes' : 'no',
      () => call(api.POST('/etudiant/propositions/{prop_id}/repondre', {params: {path: {prop_id: p.id}}, body: {accepte}})),
      accepte ? t.proposals.accepted : t.proposals.refused,
    );
    onChanged?.();
  };
  return (
    <Card>
      <VStack gap={3}>
        <HStack gap={3} justify="between" vAlign="start" wrap="wrap">
          <VStack gap={0.5}>
            <Heading level={2}>{t.proposals.subject}</Heading>
            {showOffer && <Text color="secondary">{`${p.offre_titre} · ${p.organisme_nom}`}</Text>}
          </VStack>
          <StatusBadge status={propositionStatut(p.statut)} />
        </HStack>
        <Text display="block">{p.sujet}</Text>
        <Text type="supporting" color="secondary">
          {p.date_reponse ? t.proposals.answered(formatDateTime(p.date_reponse)) : t.proposals.expires(formatDateTime(p.date_expiration))}
        </Text>
        {role === 'etudiant' && p.statut === 'ENVOYEE' && (
          <HStack gap={2} justify="end">
            <Button label={t.proposals.refuse} variant="secondary" isLoading={isPending('no')} onClick={() => void answer(false)} />
            <Button label={t.proposals.accept} variant="primary" isLoading={isPending('yes')} onClick={() => void answer(true)} />
          </HStack>
        )}
      </VStack>
    </Card>
  );
}
