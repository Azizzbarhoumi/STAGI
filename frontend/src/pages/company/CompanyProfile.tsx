import {useEffect, useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Button} from '@astryxdesign/core/Button';
import {TextInput} from '@astryxdesign/core/TextInput';
import {TextArea} from '@astryxdesign/core/TextArea';
import {useToast} from '@astryxdesign/core/Toast';
import {api, call} from '../../api/client';
import {useAuth} from '../../auth/AuthContext';
import {useApi} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {companyStatus} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {ErrorBanner, Loading} from '../../components/States';

interface Form {
  nom: string;
  secteur: string;
  ville: string;
  site_web: string;
  description: string;
}

export default function CompanyProfilePage() {
  const showToast = useToast();
  const {refreshMe} = useAuth();
  const profile = useApi(() => call(api.GET('/entreprise/profil')));
  const [form, setForm] = useState<Form>({nom: '', secteur: '', ville: '', site_web: '', description: ''});
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    const p = profile.data;
    if (p) setForm({nom: p.nom, secteur: p.secteur ?? '', ville: p.ville ?? '', site_web: p.site_web ?? '', description: p.description ?? ''});
  }, [profile.data]);
  const set = (k: keyof Form) => (v: string) => setForm(f => ({...f, [k]: v}));

  const save = async () => {
    setIsSaving(true);
    try {
      const body = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, v.trim() || null]));
      await call(api.PATCH('/entreprise/profil', {body}));
      showToast({body: t.company.profileSaved});
      await Promise.all([profile.reload(), refreshMe()]);
    } catch (e) {
      showToast({body: (e as Error).message, type: 'error'});
    } finally {
      setIsSaving(false);
    }
  };

  if (profile.isLoading && !profile.data) return <Loading />;
  if (profile.error) return <ErrorBanner error={profile.error} onRetry={() => void profile.reload()} />;
  const p = profile.data!;

  return (
    <VStack gap={5} maxWidth={820}>
      <PageHeader
        title={t.company.profileTitle}
        description={p.date_validation ? t.company.validatedOn(formatDate(p.date_validation)) : undefined}
        actions={<StatusBadge status={companyStatus(p.statut)} />}
      />
      <Card>
        <VStack gap={4}>
          <Grid columns={2} gap={4}>
            <TextInput label={t.company.name} value={form.nom} onChange={set('nom')} isRequired />
            <TextInput label={t.company.sector} value={form.secteur} onChange={set('secteur')} isOptional />
            <TextInput label={t.company.city} value={form.ville} onChange={set('ville')} isOptional />
            <TextInput label={t.company.website} value={form.site_web} onChange={set('site_web')} type="url" isOptional />
          </Grid>
          <TextArea label={t.company.description} value={form.description} onChange={set('description')} rows={4} isOptional />
          <HStack justify="end">
            <Button label={t.common.save} variant="primary" isLoading={isSaving} isDisabled={!form.nom.trim()} onClick={() => void save()} />
          </HStack>
        </VStack>
      </Card>
    </VStack>
  );
}
