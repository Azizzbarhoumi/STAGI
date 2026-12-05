/** CU23 decision: Présélectionner / Accepter / Refuser, only the ones the Candidature state machine allows. */
import {useState} from 'react';
import {HStack} from '@astryxdesign/core/HStack';
import {Button} from '@astryxdesign/core/Button';
import {api, call} from '../api/client';
import {useRun} from '../lib/useApi';
import {candidatureStatut} from '../lib/status';
import {t} from '../lib/i18n';
import {ConfirmDialog} from './ConfirmDialog';

type Decision = 'PRESELECTIONNEE' | 'ACCEPTEE' | 'REFUSEE';

export function DecisionButtons({id, actions, size = 'sm', onDone}: {id: number; actions: string[]; size?: 'sm' | 'md'; onDone: () => void}) {
  const {run, isPending} = useRun();
  const [isRefusing, setIsRefusing] = useState(false);
  const decide = async (decision: Decision, commentaire: string | null = null) => {
    await run(
      decision,
      () => call(api.POST('/organisme/candidatures/{cand_id}/decision', {params: {path: {cand_id: id}}, body: {decision, commentaire}})),
      t.org.decided(candidatureStatut(decision).label),
    );
    onDone();
  };
  return (
    <HStack gap={1} wrap="wrap">
      {actions.includes('preselectionner') && (
        <Button label={t.org.shortlist} size={size} variant="primary" isLoading={isPending('PRESELECTIONNEE')} onClick={() => void decide('PRESELECTIONNEE')} />
      )}
      {actions.includes('accepter') && <Button label={t.org.accept} size={size} variant="primary" isLoading={isPending('ACCEPTEE')} onClick={() => void decide('ACCEPTEE')} />}
      {actions.includes('refuser') && <Button label={t.org.refuse} size={size} variant="secondary" onClick={() => setIsRefusing(true)} />}
      <ConfirmDialog
        isOpen={isRefusing}
        title={t.org.refuseTitle}
        actionLabel={t.org.refuse}
        isPending={isPending('REFUSEE')}
        reason={{label: t.org.comment}}
        onCancel={() => setIsRefusing(false)}
        onConfirm={async c => {
          await decide('REFUSEE', c);
          setIsRefusing(false);
        }}
      />
    </HStack>
  );
}
