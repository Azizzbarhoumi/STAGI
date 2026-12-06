/** CU03, second step: the link of the email sets a new password (it also activates an invited member, CU17). */
import {useState} from 'react';
import {useSearchParams} from 'react-router';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {api, call} from '../../api/client';
import {t} from '../../lib/i18n';
import {AuthCard} from '../../components/AuthCard';

export default function ReinitialiserPage() {
  const jeton = useSearchParams()[0].get('jeton');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState(jeton ? '' : t.auth.noToken);
  const [done, setDone] = useState(false);
  const submit = async () => {
    setError('');
    if (password.length < 8) return setError(t.auth.tooShort);
    if (password !== confirm) return setError(t.auth.mismatch);
    setPending(true);
    try {
      await call(api.POST('/auth/mot-de-passe/reinitialiser', {body: {jeton: jeton ?? '', password}}));
      setDone(true);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(false);
    }
  };
  return (
    <AuthCard title={t.auth.resetTitle} subtitle={done ? undefined : t.auth.resetText}>
      {error && <Banner status="error" title={error} container="card" />}
      {done ? (
        <>
          <Banner status="success" title={t.auth.resetDone} container="card" />
          <Button label={t.auth.goLogin} variant="primary" href="/connexion" />
        </>
      ) : (
        <>
          <TextInput label={t.auth.newPassword} value={password} onChange={setPassword} type="password" autoComplete="new-password" />
          <TextInput label={t.auth.confirmPassword} value={confirm} onChange={setConfirm} type="password" autoComplete="new-password" onEnter={() => void submit()} />
          <Button label={t.auth.resetSubmit} variant="primary" isLoading={pending} isDisabled={!jeton} onClick={() => void submit()} />
        </>
      )}
    </AuthCard>
  );
}
