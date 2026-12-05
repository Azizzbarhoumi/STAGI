/** Interview date, place or video link, and note (CU24). The date is typed in Tunis time and sent with +01:00. */
import type {ComponentProps} from 'react';
import {Grid} from '@astryxdesign/core/Grid';
import {VStack} from '@astryxdesign/core/VStack';
import {DateTimeInput} from '@astryxdesign/core/DateTimeInput';
import {TextInput} from '@astryxdesign/core/TextInput';
import {TextArea} from '@astryxdesign/core/TextArea';
import {tunisInputToIso, tunisNow} from '../lib/dates';
import {t} from '../lib/i18n';

type DateTimeValue = ComponentProps<typeof DateTimeInput>['value'];

export interface InterviewDraft {
  when: string | undefined; // "YYYY-MM-DDTHH:MM", Tunis wall clock
  lieu: string;
  lien: string;
  note: string;
}

export const emptyInterview = (): InterviewDraft => ({when: undefined, lieu: '', lien: '', note: ''});

/** The request body, or the French reason it cannot be sent yet. */
export function interviewBody(d: InterviewDraft): {body?: {date_heure: string; lieu: string | null; lien: string | null; commentaire: string | null}; error?: string} {
  if (!d.when) return {error: t.interviews.missingDate};
  if (!d.lieu.trim() && !d.lien.trim()) return {error: t.interviews.placeOrLink};
  return {body: {date_heure: tunisInputToIso(d.when), lieu: d.lieu.trim() || null, lien: d.lien.trim() || null, commentaire: d.note.trim() || null}};
}

export function InterviewFields({value, onChange}: {value: InterviewDraft; onChange: (v: InterviewDraft) => void}) {
  return (
    <VStack gap={3}>
      <DateTimeInput
        label={t.interviews.when}
        value={value.when as DateTimeValue}
        onChange={when => onChange({...value, when})}
        min={tunisNow() as DateTimeValue}
        hourFormat="24h"
        timeOptionInterval={15}
        weekStartsOn="mon"
        isRequired
      />
      <Grid columns={{minWidth: 200, max: 2}} gap={3}>
        <TextInput label={t.interviews.place} value={value.lieu} onChange={lieu => onChange({...value, lieu})} isOptional />
        <TextInput label={t.interviews.link} value={value.lien} onChange={lien => onChange({...value, lien})} isOptional />
      </Grid>
      <TextArea label={t.interviews.note} value={value.note} onChange={note => onChange({...value, note})} rows={2} isOptional />
    </VStack>
  );
}
