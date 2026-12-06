/** CU43 Ajouter une offre and CU45 Modifier une offre (a draft, or a suspended offer). */
import {useEffect, useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Button} from '@astryxdesign/core/Button';
import {TextInput} from '@astryxdesign/core/TextInput';
import {TextArea} from '@astryxdesign/core/TextArea';
import {NumberInput} from '@astryxdesign/core/NumberInput';
import {DateInput} from '@astryxdesign/core/DateInput';
import {Selector} from '@astryxdesign/core/Selector';
import {MultiSelector} from '@astryxdesign/core/MultiSelector';
import {Dialog, DialogHeader} from '@astryxdesign/core/Dialog';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {t} from '../../lib/i18n';

type Offre = Schemas['OffreOut'];
type Draft = Schemas['OffreIn'];
const empty = (): Draft => ({titre: '', description: '', duree: 6, remuneration: null, date_limite: null, ville: null, domaine: null, competences: []});

export function OffreFormDialog({offre, isOpen, onClose, onSaved}: {offre: Offre | null; isOpen: boolean; onClose: () => void; onSaved: () => void}) {
  const refs = useApi(() => call(api.GET('/referentiels')));
  const [d, setD] = useState<Draft>(empty());
  const {run, isPending} = useRun();
  useEffect(() => {
    if (!isOpen) return;
    setD(
      offre
        ? {titre: offre.titre, description: offre.description, duree: offre.duree, remuneration: offre.remuneration, date_limite: offre.date_limite, ville: offre.ville, domaine: offre.domaine, competences: offre.competences}
        : empty(),
    );
  }, [isOpen, offre]);
  const opts = (list: {libelle: string}[] | undefined) => (list ?? []).map(r => ({value: r.libelle, label: r.libelle}));
  const save = async () => {
    const r = await run(
      'save',
      (): Promise<unknown> =>
        offre
          ? call(api.PATCH('/organisme/offres/{offre_id}', {params: {path: {offre_id: offre.id}}, body: d}))
          : call(api.POST('/organisme/offres', {body: d})),
      t.org.draftSaved,
    );
    if (r) {
      onSaved();
      onClose();
    }
  };
  const close = (o: boolean) => !o && !isPending('save') && onClose();
  return (
    <Dialog isOpen={isOpen} onOpenChange={close} width={720} purpose="form">
      <DialogHeader title={offre ? t.org.editOffer : t.org.newOffer} onOpenChange={close} />
      <VStack gap={3} padding={4}>
        <TextInput label={t.org.offerTitle} value={d.titre} onChange={titre => setD({...d, titre})} isRequired />
        <TextArea label={t.org.description} value={d.description ?? ''} onChange={description => setD({...d, description})} rows={5} isRequired />
        <Grid columns={{minWidth: 200, max: 2}} gap={3}>
          <NumberInput label={t.org.duration} value={d.duree ?? null} onChange={duree => setD({...d, duree: duree || null})} isRequired />
          <NumberInput label={t.org.pay} value={d.remuneration ?? null} onChange={remuneration => setD({...d, remuneration: remuneration || null})} isOptional />
          <DateInput label={t.org.deadline} value={(d.date_limite ?? undefined) as never} onChange={v => setD({...d, date_limite: v ?? null})} isRequired />
          <Selector label={t.offers.city} value={d.ville ?? ''} onChange={v => setD({...d, ville: v || null})} options={opts(refs.data?.villes)} hasSearch />
          <Selector label={t.offers.domain} value={d.domaine ?? ''} onChange={v => setD({...d, domaine: v || null})} options={opts(refs.data?.domaines)} />
        </Grid>
        <MultiSelector
          label={t.org.skills}
          description={t.org.skillsHint}
          value={d.competences ?? []}
          onChange={competences => setD({...d, competences})}
          options={opts(refs.data?.competences)}
          triggerDisplay="badges"
          maxBadges={8}
          hasSearch
        />
        <HStack gap={2} justify="end">
          <Button label={t.common.cancel} isDisabled={isPending('save')} onClick={onClose} />
          <Button label={t.common.save} variant="primary" isLoading={isPending('save')} isDisabled={!d.titre.trim()} onClick={() => void save()} />
        </HStack>
      </VStack>
    </Dialog>
  );
}
