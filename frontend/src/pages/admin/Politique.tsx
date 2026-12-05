/** CU31 Gérer la politique de matching: weights of the two parts of the AI score and minimum levels. */
import {useEffect, useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {Button} from '@astryxdesign/core/Button';
import {Slider} from '@astryxdesign/core/Slider';
import {api, call} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {Loaded} from '../../components/States';

const fmt = (v: number) => v.toLocaleString(t.locale, {minimumFractionDigits: 2, maximumFractionDigits: 2});

export default function PolitiquePage() {
  const pol = useApi(() => call(api.GET('/admin/politique-matching')));
  const [w, setW] = useState({sem: 0.6, comp: 0.4, minSem: 0, minComp: 0});
  const {run, isPending} = useRun();
  useEffect(() => {
    const c = Object.fromEntries((pol.data?.criteres ?? []).map(x => [x.critere, x]));
    if (pol.data) setW({sem: c.SEMANTIQUE?.poids ?? 0.6, comp: c.COMPETENCES?.poids ?? 0.4, minSem: c.SEMANTIQUE?.niveau_requis ?? 0, minComp: c.COMPETENCES?.niveau_requis ?? 0});
  }, [pol.data]);
  const sum = Math.round((w.sem + w.comp) * 100) / 100;
  const slider = (label: string, key: keyof typeof w) => (
    <Slider label={label} value={w[key]} min={0} max={1} step={0.05} formatValue={fmt} valueDisplay="text" onChange={(v: number) => setW({...w, [key]: v})} />
  );
  return (
    <VStack gap={5}>
      <PageHeader title={t.admin.policyTitle} description={t.admin.policyText} />
      <Loaded state={pol}>
        {data => (
          <Card>
            <VStack gap={5}>
              <Text color="secondary">{`${t.admin.formula} : ${data.formule}`}</Text>
              <Grid columns={{minWidth: 260, max: 2}} gap={5}>
                {slider(t.admin.weightSem, 'sem')}
                {slider(t.admin.weightComp, 'comp')}
                {slider(t.admin.minSem, 'minSem')}
                {slider(t.admin.minComp, 'minComp')}
              </Grid>
              <Text weight="semibold" color={sum === 1 ? undefined : 'error'}>
                {t.admin.weightsSum(sum)}
              </Text>
              <HStack gap={2} justify="end" wrap="wrap">
                <Button label={t.admin.defaults} variant="ghost" onClick={() => setW({sem: 0.6, comp: 0.4, minSem: 0, minComp: 0})} />
                <Button
                  label={t.common.save}
                  variant="primary"
                  isDisabled={sum !== 1}
                  isLoading={isPending('save')}
                  onClick={async () => {
                    await run(
                      'save',
                      () =>
                        call(
                          api.PUT('/admin/politique-matching', {
                            body: {poids_semantique: w.sem, poids_competences: w.comp, niveau_requis_semantique: w.minSem, niveau_requis_competences: w.minComp},
                          }),
                        ),
                      t.admin.policySaved,
                    );
                    await pol.reload();
                  }}
                />
              </HStack>
            </VStack>
          </Card>
        )}
      </Loaded>
    </VStack>
  );
}
