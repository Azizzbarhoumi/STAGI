/** CU08 Définir sa recherche et ses disponibilités (mode, duration, dates, domain, city). */
import {useEffect, useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Selector} from '@astryxdesign/core/Selector';
import {NumberInput} from '@astryxdesign/core/NumberInput';
import {DateInput} from '@astryxdesign/core/DateInput';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {MODE_STAGE} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {Loaded} from '../../components/States';

type Pref = Schemas['PreferenceOut'];
type Mode = 'PRESENTIEL' | 'HYBRIDE' | 'DISTANCIEL';

export default function RecherchePage() {
  const pref = useApi(() => call(api.GET('/etudiant/preferences')));
  const refs = useApi(() => call(api.GET('/referentiels')));
  const [f, setF] = useState<Pref>({});
  const {run, isPending} = useRun();
  useEffect(() => {
    if (pref.data) setF(pref.data);
  }, [pref.data]);
  const badDates = !!(f.date_debut_dispo && f.date_fin_dispo && f.date_fin_dispo < f.date_debut_dispo);
  const opts = (list: {libelle: string}[] | undefined) => [{value: '', label: t.search.any}, ...(list ?? []).map(r => ({value: r.libelle, label: r.libelle}))];
  const save = async () => {
    const body = {...f, mode_stage: (f.mode_stage || null) as Mode | null, domaine: f.domaine || null, ville: f.ville || null};
    const r = await run('save', () => call(api.PUT('/etudiant/preferences', {body})), t.common.saved);
    if (r) setF(r);
  };
  return (
    <VStack gap={5}>
      <PageHeader title={t.search.title} description={t.search.text} />
      <Loaded state={pref}>
        {() => (
          <Card>
            <VStack gap={4}>
              <Grid columns={{minWidth: 240, max: 2}} gap={3}>
                <Selector
                  label={t.search.mode}
                  value={f.mode_stage ?? ''}
                  onChange={v => setF({...f, mode_stage: v || null})}
                  options={[{value: '', label: t.search.anyMode}, ...Object.entries(MODE_STAGE).map(([value, label]) => ({value, label}))]}
                />
                <NumberInput label={t.search.duration} value={f.duree_souhaitee ?? null} onChange={v => setF({...f, duree_souhaitee: v || null})} isOptional />
                <DateInput label={t.search.start} value={(f.date_debut_dispo ?? undefined) as never} onChange={v => setF({...f, date_debut_dispo: v ?? null})} isOptional />
                <DateInput label={t.search.end} value={(f.date_fin_dispo ?? undefined) as never} onChange={v => setF({...f, date_fin_dispo: v ?? null})} isOptional />
                <Selector label={t.search.domain} value={f.domaine ?? ''} onChange={v => setF({...f, domaine: v || null})} options={opts(refs.data?.domaines)} />
                <Selector label={t.search.city} value={f.ville ?? ''} onChange={v => setF({...f, ville: v || null})} options={opts(refs.data?.villes)} hasSearch />
              </Grid>
              {badDates && <Banner status="error" title={t.search.badDates} container="card" />}
              <HStack justify="end">
                <Button label={t.common.save} variant="primary" isDisabled={badDates} isLoading={isPending('save')} onClick={() => void save()} />
              </HStack>
            </VStack>
          </Card>
        )}
      </Loaded>
    </VStack>
  );
}
