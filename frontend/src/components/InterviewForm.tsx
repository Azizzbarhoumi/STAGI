/**
 * CU24 Demander et planifier un entretien: 2 to 5 slots typed in Tunis time (sent with +01:00), a place or a
 * video link, and a note. The student chooses one of the slots (CU40).
 */
import type {ComponentProps} from 'react';
import {Grid} from '@astryxdesign/core/Grid';
import {HStack} from '@astryxdesign/core/HStack';
import {VStack} from '@astryxdesign/core/VStack';
import {Button} from '@astryxdesign/core/Button';
import {Icon} from '@astryxdesign/core/Icon';
import {PlusIcon, XMarkIcon} from '@heroicons/react/24/outline';
import {DateTimeInput} from '@astryxdesign/core/DateTimeInput';
import {Text} from '@astryxdesign/core/Text';
import {TextInput} from '@astryxdesign/core/TextInput';
import {TextArea} from '@astryxdesign/core/TextArea';
import {tunisInputToIso, tunisNow} from '../lib/dates';
import {t} from '../lib/i18n';

type DateTimeValue = ComponentProps<typeof DateTimeInput>['value'];

export const MIN_SLOTS = 2;
export const MAX_SLOTS = 5;

export interface InterviewDraft {
  slots: (string | undefined)[]; // "YYYY-MM-DDTHH:MM", Tunis wall clock
  lieu: string;
  lien: string;
  note: string;
}

export const emptyInterview = (): InterviewDraft => ({slots: [undefined, undefined], lieu: '', lien: '', note: ''});

interface InterviewBody {
  creneaux: string[];
  lieu: string | null;
  lien: string | null;
  commentaire: string | null;
}

/** The request body, or the reason it cannot be sent yet (the API checks the same rules). */
export function interviewBody(d: InterviewDraft): {body?: InterviewBody; error?: string} {
  const slots = d.slots.filter((s): s is string => !!s);
  if (slots.length < MIN_SLOTS || slots.length > MAX_SLOTS) return {error: t.interviews.slotsCount};
  if (new Set(slots).size !== slots.length) return {error: t.interviews.slotsDuplicate};
  if (!d.lieu.trim() && !d.lien.trim()) return {error: t.interviews.placeOrLink};
  return {
    body: {
      creneaux: slots.map(tunisInputToIso),
      lieu: d.lieu.trim() || null,
      lien: d.lien.trim() || null,
      commentaire: d.note.trim() || null,
    },
  };
}

export function InterviewFields({value, onChange}: {value: InterviewDraft; onChange: (v: InterviewDraft) => void}) {
  const setSlot = (i: number, when: string | undefined) => onChange({...value, slots: value.slots.map((s, j) => (j === i ? when : s))});
  return (
    <VStack gap={3}>
      <VStack gap={2}>
        <VStack gap={0.5}>
          <Text weight="semibold">{t.interviews.slots}</Text>
          <Text type="supporting" color="secondary">
            {t.interviews.slotsHint}
          </Text>
        </VStack>
        {value.slots.map((slot, i) => (
          <HStack key={i} gap={2} vAlign="end">
            <DateTimeInput
              label={t.interviews.slot(i + 1)}
              value={slot as DateTimeValue}
              onChange={when => setSlot(i, when)}
              min={tunisNow() as DateTimeValue}
              hourFormat="24h"
              timeOptionInterval={15}
              weekStartsOn="mon"
              isRequired={i < MIN_SLOTS}
              isOptional={i >= MIN_SLOTS}
            />
            {value.slots.length > MIN_SLOTS && (
              <Button
                label={t.interviews.removeSlot(i + 1)}
                icon={<Icon icon={XMarkIcon} size="sm" />}
                isIconOnly
                variant="ghost"
                onClick={() => onChange({...value, slots: value.slots.filter((_, j) => j !== i)})}
              />
            )}
          </HStack>
        ))}
        {value.slots.length < MAX_SLOTS && (
          <HStack>
            <Button label={t.interviews.addSlot} icon={<Icon icon={PlusIcon} size="sm" />} variant="secondary" size="sm" onClick={() => onChange({...value, slots: [...value.slots, undefined]})} />
          </HStack>
        )}
      </VStack>
      <Grid columns={{minWidth: 200, max: 2}} gap={3}>
        <TextInput label={t.interviews.place} value={value.lieu} onChange={lieu => onChange({...value, lieu})} isOptional />
        <TextInput label={t.interviews.link} value={value.lien} onChange={lien => onChange({...value, lien})} isOptional />
      </Grid>
      <TextArea label={t.interviews.note} value={value.note} onChange={note => onChange({...value, note})} rows={2} isOptional />
    </VStack>
  );
}
