/** CU06 Gérer son profil étudiant (and its visibility to the organismes, used by CU21). */
import {useEffect, useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Switch} from '@astryxdesign/core/Switch';
import {Button} from '@astryxdesign/core/Button';
import {api, call, type Schemas} from '../../api/client';
import {useApi, useRun} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {Loaded} from '../../components/States';

type P = Schemas['EtudiantOut'];
const FIELDS = (): [keyof P, string][] => [
  ['prenom', t.signup.firstName],
  ['nom', t.signup.lastName],
  ['telephone', t.signup.phone],
  ['ville', t.signup.city],
  ['etablissement', t.signup.school],
  ['filiere', t.signup.field],
  ['niveau', t.signup.level],
];

export default function ProfilPage() {
  const profil = useApi(() => call(api.GET('/etudiant/profil')));
  const [form, setForm] = useState<P | null>(null);
  const {run, isPending} = useRun();
  useEffect(() => {
    if (profil.data) setForm(profil.data);
  }, [profil.data]);
  const save = async () => {
    if (!form) return;
    const {id: _id, ...body} = form;
    const r = await run('save', () => call(api.PATCH('/etudiant/profil', {body})), t.common.saved);
    if (r) setForm(r);
  };
  return (
    <VStack gap={5}>
      <PageHeader title={t.profile.title} description={t.profile.text} />
      <Loaded state={profil}>
        {() =>
          form && (
            <Card>
              <VStack gap={4}>
                <Grid columns={{minWidth: 240, max: 2}} gap={3}>
                  {FIELDS().map(([k, label]) => (
                    <TextInput
                      key={k}
                      label={label}
                      value={String(form[k] ?? '')}
                      onChange={v => setForm({...form, [k]: v})}
                      isRequired={k === 'prenom' || k === 'nom'}
                      isOptional={k !== 'prenom' && k !== 'nom'}
                    />
                  ))}
                </Grid>
                <Switch label={t.profile.visible} description={t.profile.visibleHint} value={form.profil_visible} onChange={v => setForm({...form, profil_visible: v})} />
                <HStack justify="end">
                  <Button label={t.common.save} variant="primary" isLoading={isPending('save')} onClick={() => void save()} />
                </HStack>
              </VStack>
            </Card>
          )
        }
      </Loaded>
    </VStack>
  );
}
