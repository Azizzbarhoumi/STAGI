/** CU17 Créer et mettre à jour un organisme (created at sign-up, CU01; verified by the admin, CU29). */
import {useEffect, useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Card} from '@astryxdesign/core/Card';
import {Text} from '@astryxdesign/core/Text';
import {TextInput} from '@astryxdesign/core/TextInput';
import {TextArea} from '@astryxdesign/core/TextArea';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {api, call, type Schemas} from '../../api/client';
import {useAuth} from '../../auth/AuthContext';
import {useApi, useRun} from '../../lib/useApi';
import {formatDate} from '../../lib/dates';
import {organismeStatut} from '../../lib/status';
import {t} from '../../lib/i18n';
import {PageHeader} from '../../components/PageHeader';
import {StatusBadge} from '../../components/StatusBadge';
import {Loaded} from '../../components/States';

type Org = Schemas['OrganismeOut'];

export default function OrganismePage() {
  const {refreshMe} = useAuth();
  const org = useApi(() => call(api.GET('/organisme/profil')));
  const [f, setF] = useState<Org | null>(null);
  const {run, isPending} = useRun();
  useEffect(() => {
    if (org.data) setF(org.data);
  }, [org.data]);
  const field = (k: keyof Org) => (v: string) => f && setF({...f, [k]: v});
  const save = async () => {
    if (!f) return;
    const body = {raison_sociale: f.raison_sociale, secteur: f.secteur, adresse: f.adresse, site_web: f.site_web, description: f.description, justificatif: f.justificatif};
    const r = await run('save', () => call(api.PATCH('/organisme/profil', {body})), t.common.saved);
    if (r) {
      setF(r);
      await refreshMe();
    }
  };
  return (
    <VStack gap={5}>
      <PageHeader title={t.org.organismeTitle} description={t.org.organismeText} />
      <Loaded state={org}>
        {() =>
          f && (
            <Card>
              <VStack gap={4}>
                <HStack gap={3} vAlign="center" wrap="wrap">
                  <StatusBadge status={organismeStatut(f.statut)} />
                  {f.date_verification && <Text color="secondary">{`${t.org.verifiedOn} ${formatDate(f.date_verification)}`}</Text>}
                </HStack>
                {f.statut === 'REFUSE' && f.motif_refus && <Banner status="error" title={t.org.refusalReason} description={f.motif_refus} />}
                <Grid columns={{minWidth: 240, max: 2}} gap={3}>
                  <TextInput label={t.signup.orgName} value={f.raison_sociale} onChange={field('raison_sociale')} isRequired />
                  <TextInput label={t.signup.sector} value={f.secteur ?? ''} onChange={field('secteur')} isOptional />
                  <TextInput label={t.signup.address} value={f.adresse ?? ''} onChange={field('adresse')} isOptional />
                  <TextInput label={t.signup.website} value={f.site_web ?? ''} onChange={field('site_web')} isOptional />
                </Grid>
                <TextInput label={t.signup.proof} description={t.signup.proofHint} value={f.justificatif ?? ''} onChange={field('justificatif')} isOptional />
                <TextArea label={t.signup.description} value={f.description ?? ''} onChange={field('description')} rows={4} isOptional />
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
