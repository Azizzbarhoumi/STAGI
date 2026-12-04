/** Confirm an admin action that sends a reason to the other party (reject a company, flag an offer). */
import {useEffect, useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Button} from '@astryxdesign/core/Button';
import {TextArea} from '@astryxdesign/core/TextArea';
import {Dialog, DialogHeader} from '@astryxdesign/core/Dialog';
import {t} from '../lib/i18n';

export function ReasonDialog({
  isOpen,
  title,
  label,
  actionLabel,
  isPending,
  onCancel,
  onConfirm,
}: {
  isOpen: boolean;
  title: string;
  label: string;
  actionLabel: string;
  isPending: boolean;
  onCancel: () => void;
  onConfirm: (reason: string | null) => void;
}) {
  const [reason, setReason] = useState('');
  useEffect(() => {
    if (isOpen) setReason('');
  }, [isOpen]);
  return (
    <Dialog isOpen={isOpen} onOpenChange={o => !o && !isPending && onCancel()} width={520} purpose="form">
      <DialogHeader title={title} onOpenChange={o => !o && !isPending && onCancel()} />
      <VStack gap={4} padding={4}>
        <TextArea label={label} value={reason} onChange={setReason} rows={3} isOptional />
        <HStack gap={2} justify="end">
          <Button label={t.common.cancel} isDisabled={isPending} onClick={onCancel} />
          <Button label={actionLabel} variant="destructive" isLoading={isPending} onClick={() => onConfirm(reason.trim() || null)} />
        </HStack>
      </VStack>
    </Dialog>
  );
}
