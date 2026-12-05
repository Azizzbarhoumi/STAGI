/** Confirm an action that cannot be undone (withdraw, close an offer, delete), with an optional reason. */
import {useEffect, useState, type ReactNode} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Button} from '@astryxdesign/core/Button';
import {Text} from '@astryxdesign/core/Text';
import {TextArea} from '@astryxdesign/core/TextArea';
import {Dialog, DialogHeader} from '@astryxdesign/core/Dialog';
import {t} from '../lib/i18n';

export function ConfirmDialog({
  isOpen,
  title,
  text,
  actionLabel,
  isPending = false,
  isDestructive = true,
  reason,
  children,
  onCancel,
  onConfirm,
}: {
  isOpen: boolean;
  title: string;
  text?: string;
  actionLabel: string;
  isPending?: boolean;
  isDestructive?: boolean;
  /** asks for a reason: its label, and whether it is required (a refusal motif) */
  reason?: {label: string; isRequired?: boolean; hint?: string};
  children?: ReactNode;
  onCancel: () => void;
  onConfirm: (reason: string | null) => void;
}) {
  const [value, setValue] = useState('');
  useEffect(() => {
    if (isOpen) setValue('');
  }, [isOpen]);
  const close = (o: boolean) => !o && !isPending && onCancel();
  const missing = !!reason?.isRequired && !value.trim();
  return (
    <Dialog isOpen={isOpen} onOpenChange={close} width={520} purpose="form">
      <DialogHeader title={title} onOpenChange={close} />
      <VStack gap={4} padding={4}>
        {text && <Text>{text}</Text>}
        {children}
        {reason && (
          <TextArea
            label={reason.label}
            description={reason.hint}
            value={value}
            onChange={setValue}
            rows={3}
            isRequired={reason.isRequired}
            isOptional={!reason.isRequired}
          />
        )}
        <HStack gap={2} justify="end">
          <Button label={t.common.cancel} isDisabled={isPending} onClick={onCancel} />
          <Button
            label={actionLabel}
            variant={isDestructive ? 'destructive' : 'primary'}
            isLoading={isPending}
            isDisabled={missing}
            onClick={() => onConfirm(value.trim() || null)}
          />
        </HStack>
      </VStack>
    </Dialog>
  );
}
