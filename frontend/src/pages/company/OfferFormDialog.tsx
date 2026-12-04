import {useEffect, useState, type ComponentProps} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {Dialog, DialogHeader} from '@astryxdesign/core/Dialog';
import {TextInput} from '@astryxdesign/core/TextInput';
import {TextArea} from '@astryxdesign/core/TextArea';
import {NumberInput} from '@astryxdesign/core/NumberInput';
import {DateInput} from '@astryxdesign/core/DateInput';
import {MultiSelector} from '@astryxdesign/core/MultiSelector';
import {api, call, type Schemas} from '../../api/client';
import {useApi} from '../../lib/useApi';
import {t} from '../../lib/i18n';

type Offer = Schemas['OffreOut'];
interface Form {
  titre: string;
  description: string;
  duree: number | null;
  ville: string;
  date_limite: string | undefined;
  competences: string[];
}
type DateValue = ComponentProps<typeof DateInput>['value'];
const EMPTY: Form = {titre: '', description: '', duree: 6, ville: '', date_limite: undefined, competences: []};

/** Create (draft) or edit an offer (OffreStage). */
export function OfferFormDialog({
  offer,
  isOpen,
  onOpenChange,
  onSaved,
}: {
  offer: Offer | null;
  isOpen: boolean;
  onOpenChange: (open: boolean) => void;
  onSaved: (message: string) => void;
}) {
  const skills = useApi(() => call(api.GET('/offres/competences')));
  const [form, setForm] = useState<Form>(EMPTY);
  const [error, setError] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    setError('');
    setForm(
      offer
        ? {
            titre: offer.titre,
            description: offer.description,
            duree: offer.duree,
            ville: offer.ville,
            date_limite: offer.date_limite ?? undefined,
            competences: offer.competences,
          }
        : EMPTY,
    );
  }, [isOpen, offer]);

  const isValid = form.titre.trim().length >= 3 && form.description.trim().length >= 20 && !!form.duree && form.ville.trim();

  const save = async () => {
    setIsSaving(true);
    setError('');
    const body = {
      titre: form.titre.trim(),
      description: form.description.trim(),
      duree: form.duree ?? 6,
      ville: form.ville.trim(),
      date_limite: form.date_limite ?? null,
      competences: form.competences,
    };
    try {
      if (offer) {
        await call(api.PATCH('/entreprise/offres/{offre_id}', {params: {path: {offre_id: offer.id}}, body}));
        onSaved(t.company.updated);
      } else {
        await call(api.POST('/entreprise/offres', {body}));
        onSaved(t.company.created);
      }
      onOpenChange(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setIsSaving(false);
    }
  };

  const close = (o: boolean) => !isSaving && onOpenChange(o);
  return (
    <Dialog isOpen={isOpen} onOpenChange={close} width={720} purpose="form">
      <DialogHeader title={offer ? t.company.editOffer : t.company.newOffer} onOpenChange={close} />
      <VStack gap={4} padding={4}>
        {error && <Banner status="error" title={error} />}
        <TextInput label={t.company.offerTitle} value={form.titre} onChange={v => setForm(f => ({...f, titre: v}))} isRequired />
        <TextArea
          label={t.company.offerDescription}
          description={t.company.offerDescriptionHint}
          value={form.description}
          onChange={v => setForm(f => ({...f, description: v}))}
          rows={5}
          isRequired
        />
        <Grid columns={3} gap={4}>
          <NumberInput
            label={t.company.offerDuration}
            value={form.duree}
            onChange={v => setForm(f => ({...f, duree: v}))}
            min={1}
            max={12}
            isIntegerOnly
            isRequired
          />
          <TextInput label={t.company.offerCity} value={form.ville} onChange={v => setForm(f => ({...f, ville: v}))} isRequired />
          <DateInput
            label={t.company.offerDeadline}
            value={form.date_limite as DateValue}
            onChange={v => setForm(f => ({...f, date_limite: v}))}
            hasClear
            isOptional
          />
        </Grid>
        <MultiSelector
          label={t.company.offerSkills}
          description={t.company.offerSkillsHint}
          value={form.competences}
          onChange={v => setForm(f => ({...f, competences: v}))}
          options={(skills.data ?? []).map(s => ({value: s, label: s}))}
          isLoading={skills.isLoading}
          hasSearch
          triggerDisplay="badges"
          maxBadges={6}
        />
        <HStack gap={2} justify="end">
          <Button label={t.common.cancel} isDisabled={isSaving} onClick={() => onOpenChange(false)} />
          <Button label={t.company.saveDraft} variant="primary" isLoading={isSaving} isDisabled={!isValid} onClick={() => void save()} />
        </HStack>
      </VStack>
    </Dialog>
  );
}
