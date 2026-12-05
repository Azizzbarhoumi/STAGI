/** CU01 Créer un compte et vérifier son email: Étudiant, or Représentant d'organisme with its organisme. */
import {useState} from 'react';
import {useSearchParams} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {Grid} from '@astryxdesign/core/Grid';
import {Text} from '@astryxdesign/core/Text';
import {Heading} from '@astryxdesign/core/Heading';
import {TextInput} from '@astryxdesign/core/TextInput';
import {TextArea} from '@astryxdesign/core/TextArea';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {CheckboxInput} from '@astryxdesign/core/CheckboxInput';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {api, call} from '../../api/client';
import {t} from '../../lib/i18n';
import {AuthCard} from '../../components/AuthCard';

type Kind = 'etudiant' | 'representant';
const EMPTY = {
  email: '', password: '', prenom: '', nom: '', telephone: '', ville: '', filiere: '', niveau: '', etablissement: '',
  fonction: '', raison_sociale: '', secteur: '', adresse: '', site_web: '', description: '', justificatif: '',
};

export default function InscriptionPage() {
  const [params] = useSearchParams();
  const [kind, setKind] = useState<Kind>(params.get('type') === 'representant' ? 'representant' : 'etudiant');
  const [f, setF] = useState(EMPTY);
  const [consent, setConsent] = useState(false);
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const [done, setDone] = useState<{lien?: string | null} | null>(null);
  const set = (k: keyof typeof EMPTY) => (v: string) => setF(prev => ({...prev, [k]: v}));
  const opt = (v: string) => v.trim() || null;

  const submit = async () => {
    setError('');
    const required = [f.email, f.password, f.prenom, f.nom, ...(kind === 'representant' ? [f.raison_sociale] : [])];
    if (required.some(v => !v.trim())) return setError(t.signup.missing);
    if (f.password.length < 8) return setError(t.auth.tooShort);
    if (!consent) return setError(t.signup.consentRequired);
    setPending(true);
    try {
      const base = {email: f.email.trim(), password: f.password, prenom: f.prenom.trim(), nom: f.nom.trim(), consentement: true};
      const r =
        kind === 'etudiant'
          ? await call(api.POST('/auth/inscription/etudiant', {
              body: {...base, telephone: opt(f.telephone), ville: opt(f.ville), filiere: opt(f.filiere), niveau: opt(f.niveau), etablissement: opt(f.etablissement)},
            }))
          : await call(api.POST('/auth/inscription/representant', {
              body: {
                ...base, fonction: opt(f.fonction), raison_sociale: f.raison_sociale.trim(), secteur: opt(f.secteur), adresse: opt(f.adresse),
                site_web: opt(f.site_web), description: opt(f.description), justificatif: opt(f.justificatif),
              },
            }));
      setDone({lien: r.lien_verification});
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(false);
    }
  };

  if (done) {
    const path = done.lien ? new URL(done.lien).pathname + new URL(done.lien).search : null;
    return (
      <AuthCard title={t.signup.done} subtitle={t.signup.doneText}>
        {kind === 'representant' && <Banner status="info" title={t.signup.orgPending} container="card" />}
        {path && (
          <VStack gap={2}>
            <Text type="supporting" color="secondary">
              {t.auth.demoLink}
            </Text>
            <Button label={t.auth.openLink} variant="primary" href={path} />
          </VStack>
        )}
      </AuthCard>
    );
  }

  return (
    <AuthCard title={t.signup.title} subtitle={t.signup.subtitle} width={640}>
      <SegmentedControl label={t.signup.kind} value={kind} onChange={v => setKind(v as Kind)} layout="fill">
        <SegmentedControlItem value="etudiant" label={t.signup.student} />
        <SegmentedControlItem value="representant" label={t.signup.representative} />
      </SegmentedControl>
      {error && <Banner status="error" title={error} container="card" />}
      <Grid columns={{minWidth: 220, max: 2}} gap={3}>
        <TextInput label={t.signup.firstName} value={f.prenom} onChange={set('prenom')} isRequired autoComplete="given-name" />
        <TextInput label={t.signup.lastName} value={f.nom} onChange={set('nom')} isRequired autoComplete="family-name" />
        <TextInput label={t.auth.email} value={f.email} onChange={set('email')} type="email" isRequired autoComplete="email" />
        <TextInput label={t.auth.password} value={f.password} onChange={set('password')} type="password" isRequired autoComplete="new-password" />
        {kind === 'etudiant' ? (
          <>
            <TextInput label={t.signup.school} value={f.etablissement} onChange={set('etablissement')} isOptional />
            <TextInput label={t.signup.field} value={f.filiere} onChange={set('filiere')} isOptional />
            <TextInput label={t.signup.level} value={f.niveau} onChange={set('niveau')} placeholder="Bac+5" isOptional />
            <TextInput label={t.signup.city} value={f.ville} onChange={set('ville')} isOptional />
            <TextInput label={t.signup.phone} value={f.telephone} onChange={set('telephone')} type="tel" isOptional />
          </>
        ) : (
          <TextInput label={t.signup.role} value={f.fonction} onChange={set('fonction')} isOptional />
        )}
      </Grid>
      {kind === 'representant' && (
        <VStack gap={3}>
          <Heading level={2}>{t.signup.orgSection}</Heading>
          <Grid columns={{minWidth: 220, max: 2}} gap={3}>
            <TextInput label={t.signup.orgName} value={f.raison_sociale} onChange={set('raison_sociale')} isRequired />
            <TextInput label={t.signup.sector} value={f.secteur} onChange={set('secteur')} isOptional />
            <TextInput label={t.signup.address} value={f.adresse} onChange={set('adresse')} isOptional />
            <TextInput label={t.signup.website} value={f.site_web} onChange={set('site_web')} type="url" isOptional />
          </Grid>
          <TextInput label={t.signup.proof} description={t.signup.proofHint} value={f.justificatif} onChange={set('justificatif')} isOptional />
          <TextArea label={t.signup.description} value={f.description} onChange={set('description')} rows={3} isOptional />
        </VStack>
      )}
      <CheckboxInput label={t.signup.consent} value={consent} onChange={setConsent} />
      <Button label={t.signup.submit} variant="primary" size="lg" isLoading={pending} onClick={() => void submit()} />
    </AuthCard>
  );
}
