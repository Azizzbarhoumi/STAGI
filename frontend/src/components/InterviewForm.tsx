/** Interview date, mode, place and note. The date is typed in Tunis time and sent with the +01:00 offset. */
import type {ComponentProps} from 'react';
import {Grid} from '@astryxdesign/core/Grid';
import {VStack} from '@astryxdesign/core/VStack';
import {DateTimeInput} from '@astryxdesign/core/DateTimeInput';
import {Selector} from '@astryxdesign/core/Selector';
import {TextInput} from '@astryxdesign/core/TextInput';
import {TextArea} from '@astryxdesign/core/TextArea';
import {INTERVIEW_MODE} from '../lib/status';
import {isoToTunisInput} from '../lib/dates';
import {t} from '../lib/i18n';

type DateTimeValue = ComponentProps<typeof DateTimeInput>['value'];

export type InterviewMode = 'presentiel' | 'visio' | 'telephone';
export interface InterviewDraft {
  when: string | undefined; // "YYYY-MM-DDTHH:MM", Tunis wall clock
  mode: InterviewMode;
  place: string;
  note: string;
}

export const emptyInterview = (): InterviewDraft => ({when: undefined, mode: 'visio', place: '', note: ''});

export function draftFrom(e: {date_heure: string; mode: string; lieu: string | null; commentaire: string | null}): InterviewDraft {
  return {when: isoToTunisInput(e.date_heure), mode: e.mode as InterviewMode, place: e.lieu ?? '', note: e.commentaire ?? ''};
}

/** "Now" in Tunis, as the earliest selectable value. */
export function tunisNow(): string {
  return isoToTunisInput(new Date().toISOString());
}

export function InterviewFields({value, onChange}: {value: InterviewDraft; onChange: (v: InterviewDraft) => void}) {
  return (
    <VStack gap={3}>
      <Grid columns={2} gap={3}>
        <DateTimeInput
          label={t.company.dateTime}
          value={value.when as DateTimeValue}
          onChange={when => onChange({...value, when})}
          min={tunisNow() as DateTimeValue}
          hourFormat="24h"
          timeOptionInterval={15}
          weekStartsOn="mon"
          isRequired
        />
        <Selector
          label={t.company.mode}
          value={value.mode}
          onChange={m => onChange({...value, mode: (m ?? 'visio') as InterviewMode})}
          options={Object.entries(INTERVIEW_MODE).map(([v, label]) => ({value: v, label}))}
        />
      </Grid>
      <TextInput label={t.company.place} value={value.place} onChange={place => onChange({...value, place})} isOptional />
      <TextArea label={t.company.note} value={value.note} onChange={note => onChange({...value, note})} rows={2} isOptional />
    </VStack>
  );
}
