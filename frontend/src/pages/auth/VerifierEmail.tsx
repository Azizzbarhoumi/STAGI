/** CU01, second half: the link of the verification email activates the account. */
import {useEffect, useState} from 'react';
import {useSearchParams} from 'react-router';
import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {api, call} from '../../api/client';
import {t} from '../../lib/i18n';
import {AuthCard} from '../../components/AuthCard';
import {Loading} from '../../components/States';

export default function VerifierEmailPage() {
  const jeton = useSearchParams()[0].get('jeton');
  const [state, setState] = useState<{ok?: boolean; message?: string}>({});
  useEffect(() => {
    if (!jeton) return setState({ok: false, message: t.auth.noToken});
    call(api.POST('/auth/verifier-email', {body: {jeton}}))
      .then(() => setState({ok: true, message: t.auth.verified}))
      .catch(e => setState({ok: false, message: (e as Error).message}));
  }, [jeton]);
  return (
    <AuthCard title={t.auth.verifyTitle}>
      {state.ok === undefined ? (
        <Loading label={t.auth.verifying} />
      ) : (
        <Banner status={state.ok ? 'success' : 'error'} title={state.message ?? ''} container="card" />
      )}
      {state.ok && <Button label={t.auth.goLogin} variant="primary" href="/connexion" />}
    </AuthCard>
  );
}
