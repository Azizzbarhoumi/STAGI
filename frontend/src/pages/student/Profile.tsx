import {useEffect, useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Button} from '@astryxdesign/core/Button';
import {TextInput} from '@astryxdesign/core/TextInput';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call, type Schemas} from '../../api/client';
import {useAuth} from '../../auth/AuthContext';
import {useApi} from '../../lib/useApi';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {ErrorBanner, Loading} from '../../components/States';

type Form = Required<{[K in keyof Schemas['EtudiantUpdate']]: string}>;
const EMPTY: Form = {prenom: '', nom: '', telephone: '', universite: '', niveau_etude: '', ville: ''};

export default function StudentProfilePage() {
  const showToast = useToast();
  const {me, refreshMe} = useAuth();
  const profile = useApi(() => call(api.GET('/etudiant/profil')));
  const [form, setForm] = useState<Form>(EMPTY);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    const p = profile.data;
    if (p)
      setForm({
        prenom: p.prenom,
        nom: p.nom,
        telephone: p.telephone ?? '',
        universite: p.universite ?? '',
        niveau_etude: p.niveau_etude ?? '',
        ville: p.ville ?? '',
      });
  }, [profile.data]);

  const set = (k: keyof Form) => (v: string) => setForm(f => ({...f, [k]: v}));
  const save = async () => {
    setIsSaving(true);
    try {
      const body = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, v.trim() || null])) as Schemas['EtudiantUpdate'];
      await call(api.PATCH('/etudiant/profil', {body}));
      showToast({body: t.profile.saved});
      await Promise.all([profile.reload(), refreshMe()]);
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setIsSaving(false);
    }
  };

  if (profile.isLoading && !profile.data) return <Loading />;
  if (profile.error) return <ErrorBanner error={profile.error} onRetry={() => void profile.reload()} />;

  return (
    <VStack gap={5} maxWidth={820}>
      <PageHeader title={t.profile.title} description={me?.email} />
      <Card>
        <VStack gap={4}>
          <Grid columns={2} gap={4}>
            <TextInput label={t.profile.firstName} value={form.prenom} onChange={set('prenom')} isRequired />
            <TextInput label={t.profile.lastName} value={form.nom} onChange={set('nom')} isRequired />
            <TextInput label={t.profile.phone} value={form.telephone} onChange={set('telephone')} type="tel" isOptional />
            <TextInput label={t.profile.city} value={form.ville} onChange={set('ville')} isOptional />
            <TextInput label={t.profile.university} value={form.universite} onChange={set('universite')} isOptional />
            <TextInput label={t.profile.level} value={form.niveau_etude} onChange={set('niveau_etude')} isOptional />
          </Grid>
          <HStack justify="end">
            <Button
              label={t.common.save}
              variant="primary"
              isLoading={isSaving}
              isDisabled={!form.prenom.trim() || !form.nom.trim()}
              onClick={() => void save()}
            />
          </HStack>
        </VStack>
      </Card>
    </VStack>
  );
}
