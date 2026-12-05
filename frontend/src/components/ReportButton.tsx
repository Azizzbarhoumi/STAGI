/** CU28 Signaler un contenu ou un compte: a button and its dialog, on the page of the offer, organisme or account. */
import {useState} from 'react';
import {Button} from '@astryxdesign/core/Button';
import {Icon} from '@astryxdesign/core/Icon';
import {FlagIcon} from '@heroicons/react/24/outline';
import {api, call} from '../api/client';
import {useAuth} from '../auth/AuthContext';
import {useRun} from '../lib/useApi';
import {t} from '../lib/i18n';
import {ConfirmDialog} from './ConfirmDialog';

export function ReportButton({type, id, what}: {type: 'OFFRE' | 'ORGANISME' | 'UTILISATEUR'; id: number; what: string}) {
  const {me} = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const {run, isPending} = useRun();
  if (!me) return null;
  return (
    <>
      <Button label={t.reports.report} variant="ghost" size="sm" icon={<Icon icon={FlagIcon} size="sm" />} onClick={() => setIsOpen(true)} />
      <ConfirmDialog
        isOpen={isOpen}
        title={t.reports.dialogTitle(what)}
        actionLabel={t.reports.report}
        isDestructive={false}
        isPending={isPending('report')}
        reason={{label: t.reports.reason, hint: t.reports.reasonHint, isRequired: true}}
        onCancel={() => setIsOpen(false)}
        onConfirm={async motif => {
          const r = await run('report', () => call(api.POST('/signalements', {body: {cible_type: type, cible_id: id, motif: motif ?? ''}})), t.reports.sent);
          if (r) setIsOpen(false);
        }}
      />
    </>
  );
}
