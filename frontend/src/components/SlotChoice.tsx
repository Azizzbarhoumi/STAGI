/**
 * CU40 Choisir un créneau (étudiant): pick one of the 2 to 5 slots the organisme proposed (PLANIFIE -> CONFIRME),
 * or decline them all (PLANIFIE -> ANNULE, the organisme is notified and can propose others). A slot already
 * past cannot be chosen.
 */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Button} from '@astryxdesign/core/Button';
import {RadioList, RadioListItem} from '@astryxdesign/core/RadioList';
import {api, call, type Schemas} from '../api/client';
import {useRun} from '../lib/useApi';
import {formatDateTime} from '../lib/dates';
import {t} from '../lib/i18n';
import {ConfirmDialog} from './ConfirmDialog';

export function SlotChoice({e, onChanged}: {e: Schemas['EntretienOut']; onChanged: () => unknown}) {
  const {run, isPending} = useRun();
  const now = Date.now();
  const open = e.creneaux.filter(s => new Date(s).getTime() > now);
  const [choice, setChoice] = useState(open.length === 1 ? open[0] : '');
  const [isDeclining, setDeclining] = useState(false);
  const path = {params: {path: {ent_id: e.id}}};
  const choose = async () => {
    const r = await run(`choose${e.id}`, () => call(api.POST('/etudiant/entretiens/{ent_id}/choisir', {...path, body: {creneau: choice}})), t.interviews.slotChosen);
    if (r) await onChanged();
  };
  const decline = async () => {
    const r = await run(`decline${e.id}`, () => call(api.POST('/etudiant/entretiens/{ent_id}/decliner', path)), t.interviews.declined);
    setDeclining(false);
    if (r) await onChanged();
  };
  return (
    <VStack gap={3} hAlign="stretch">
      <RadioList label={t.interviews.pickSlot} value={choice} onChange={setChoice} isRequired>
        {e.creneaux.map(s => (
          <RadioListItem key={s} value={s} label={formatDateTime(s)} isDisabled={new Date(s).getTime() <= now} />
        ))}
      </RadioList>
      <HStack gap={2} justify="end" wrap="wrap">
        <Button label={t.interviews.declineSlots} variant="secondary" onClick={() => setDeclining(true)} />
        <Button label={t.interviews.chooseSlot} variant="primary" isDisabled={!choice} isLoading={isPending(`choose${e.id}`)} onClick={() => void choose()} />
      </HStack>
      <ConfirmDialog
        isOpen={isDeclining}
        title={t.interviews.declineTitle}
        text={t.interviews.declineText}
        actionLabel={t.interviews.declineAction}
        isPending={isPending(`decline${e.id}`)}
        onCancel={() => setDeclining(false)}
        onConfirm={() => void decline()}
      />
    </VStack>
  );
}
