/** CU03 Réinitialiser son mot de passe, first step: ask for the link by email. */
import {useState} from 'react';
import {VStack} from '@astryxdesign/core/VStack';
import {Text} from '@astryxdesign/core/Text';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {api, call} from '../../api/client';
import {t} from '../../lib/i18n';
import {AuthCard} from '../../components/AuthCard';

export default function MotDePasseOubliePage() {
  const [email, setEmail] = useState('');
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState<{message: string; lien?: string | null} | null>(null);
  const [error, setError] = useState('');
  const submit = async () => {
    setError('');
    if (!email.trim()) return setError(t.auth.missing);
    setPending(true);
    try {
      const r = await call(api.POST('/auth/mot-de-passe/demande', {body: {email: email.trim()}}));
      setResult({message: r.message, lien: r.lien_reinitialisation});
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(false);
    }
  };
  const path = result?.lien ? new URL(result.lien).pathname + new URL(result.lien).search : null;
  return (
    <AuthCard title={t.auth.forgotTitle} subtitle={t.auth.forgotText}>
      {error && <Banner status="error" title={error} container="card" />}
      {result ? (
        <VStack gap={3}>
          <Banner status="success" title={result.message} container="card" />
          {path && (
            <VStack gap={2}>
              <Text type="supporting" color="secondary">
                {t.auth.demoLink}
              </Text>
              <Button label={t.auth.openLink} variant="primary" href={path} />
            </VStack>
          )}
        </VStack>
      ) : (
        <>
          <TextInput label={t.auth.email} value={email} onChange={setEmail} type="email" autoComplete="email" onEnter={() => void submit()} />
          <Button label={t.auth.forgotSubmit} variant="primary" isLoading={pending} onClick={() => void submit()} />
        </>
      )}
    </AuthCard>
  );
}
