// Scaffolded from the Astryx "login" page template.
import {useState, type CSSProperties} from 'react';
import {Navigate, useLocation, useNavigate} from 'react-router';
import {VStack} from '@astryxdesign/core/Layout';
import {Center} from '@astryxdesign/core/Center';
import {Text, Heading} from '@astryxdesign/core/Text';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Button} from '@astryxdesign/core/Button';
import {Card} from '@astryxdesign/core/Card';
import {Icon} from '@astryxdesign/core/Icon';
import {Banner} from '@astryxdesign/core/Banner';
import {Divider} from '@astryxdesign/core/Divider';
import {Grid} from '@astryxdesign/core/Grid';
import {AcademicCapIcon} from '@heroicons/react/24/outline';
import {HOME, useAuth, type Role} from '../auth/AuthContext';
import {DEMO_ACCOUNTS} from '../lib/demoAccounts';
import {QUICK_LOGIN} from '../lib/env';
import {ROLE_LABEL} from '../lib/status';
import {t} from '../lib/i18n';

// Standalone auth page paints its own body background (no host shell).
const pageStyle: CSSProperties = {minHeight: '100vh', backgroundColor: 'var(--color-background-body)'};
const contentStyle: CSSProperties = {width: '100%', maxWidth: 480};

export default function LoginPage() {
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
      navigate(from && from !== '/login' ? from : HOME[current.role as Role], {replace: true});
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(null);
    }
  };

  return (
    <Center role="main" axis="both" padding={6} style={pageStyle}>
      <VStack gap={4} hAlign="center" style={contentStyle}>
        <VStack gap={2} hAlign="center">
          <Icon icon={AcademicCapIcon} size="lg" />
          <Text type="body" weight="bold" size="lg">
            {t.app.name}
          </Text>
          <Text color="secondary">{t.app.tagline}</Text>
        </VStack>

        <Card padding={8} width="100%">
          <VStack gap={4} hAlign="stretch">
            <VStack gap={1} hAlign="center">
              <Heading level={2} accessibilityLevel={1}>
                {t.auth.title}
              </Heading>
              <Text type="body" color="secondary">
                {t.auth.subtitle}
              </Text>
            </VStack>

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

            {QUICK_LOGIN && DEMO_ACCOUNTS.length > 0 && (
              <VStack gap={3}>
                <Divider label={t.auth.quickTitle} />
                <Text type="supporting" color="secondary">
                  {t.auth.quickText}
                </Text>
                <Grid columns={2} gap={2}>
                  {DEMO_ACCOUNTS.map(a => (
                    <Button
                      key={a.email}
                      label={a.role === 'admin' ? a.name : `${a.name} · ${ROLE_LABEL[a.role]}`}
                      isLoading={pending === a.email}
                      isDisabled={pending !== null && pending !== a.email}
                      onClick={() => void signIn(a.email, a.password, a.email)}
                    />
                  ))}
                </Grid>
              </VStack>
            )}
          </VStack>
        </Card>
      </VStack>
    </Center>
  );
}
