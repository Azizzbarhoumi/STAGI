/** CU02 S'authentifier (and the demo quick login behind NEXT_PUBLIC_DEMO_QUICK_LOGIN). */
import {useState} from 'react';
import {Navigate, useLocation, useNavigate} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Text} from '@astryxdesign/core/Text';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {Divider} from '@astryxdesign/core/Divider';
import {Grid} from '@astryxdesign/core/Grid';
import {Link} from '@astryxdesign/core/Link';
import {HOME, useAuth, type Role} from '../../auth/AuthContext';
import {DEMO_ACCOUNTS} from '../../lib/demoAccounts';
import {QUICK_LOGIN} from '../../lib/env';
import {ROLE_LABEL} from '../../lib/status';
import {t} from '../../lib/i18n';
import {AuthCard} from '../../components/AuthCard';

export default function ConnexionPage() {
  const {me, login} = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [pending, setPending] = useState<string | null>(null);
  const [error, setError] = useState('');

  if (me) return <Navigate to={HOME[me.role as Role]} replace />;

  const signIn = async (mail: string, pass: string, key: string) => {
    setError('');
    if (!mail || !pass) {
      setError(t.auth.missing);
      return;
    }
    setPending(key);
    try {
      const current = await login(mail, pass);
      const from = (location.state as {from?: string} | null)?.from;
      navigate(from && from !== '/connexion' ? from : HOME[current.role as Role], {replace: true});
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  };

  return (
    <AuthCard title={t.auth.title} subtitle={t.auth.subtitle} width={QUICK_LOGIN ? 560 : 480}>
      {error && <Banner status="error" title={error} container="card" />}
      <TextInput label={t.auth.email} value={email} onChange={setEmail} type="email" size="lg" autoComplete="username" />
      <TextInput
        label={t.auth.password}
        value={password}
        onChange={setPassword}
        type="password"
        size="lg"
        autoComplete="current-password"
        onEnter={() => void signIn(email, password, 'form')}
      />
      <Button
        label={t.auth.submit}
        variant="primary"
        size="lg"
        isLoading={pending === 'form'}
        isDisabled={pending !== null && pending !== 'form'}
        onClick={() => void signIn(email, password, 'form')}
      />
      <HStack gap={3} justify="between" wrap="wrap">
        <Link href="/mot-de-passe-oublie">{t.auth.forgot}</Link>
        <Text color="secondary">
          {t.auth.noAccount} <Link href="/inscription">{t.nav.signup}</Link>
        </Text>
      </HStack>
      {QUICK_LOGIN && (
        <VStack gap={3}>
          <Divider label={t.auth.quickTitle} />
          <Text type="supporting" color="secondary">
            {t.auth.quickText}
          </Text>
          <Grid columns={{minWidth: 220, max: 2}} gap={2}>
            {DEMO_ACCOUNTS.map(a => (
              <Button
                key={a.email}
                label={`${a.name} · ${a.role === 'administrateur' ? ROLE_LABEL[a.role] : a.detail}`}
                isLoading={pending === a.email}
                isDisabled={pending !== null && pending !== a.email}
                onClick={() => void signIn(a.email, a.password, a.email)}
              />
            ))}
          </Grid>
        </VStack>
      )}
    </AuthCard>
  );
}
