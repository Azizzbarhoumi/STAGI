/**
 * CU02 S'authentifier. The visitor first says who they are (Étudiant, Organisme, Administrateur); the title,
 * the helper line, the sign-up link and the demo accounts follow that choice. A valid account of another role
 * is not signed in (RoleMismatch): the page names the right tab. Demo accounts only behind NEXT_PUBLIC_DEMO_QUICK_LOGIN.
 */
import {useState} from 'react';
import {Navigate, useLocation, useNavigate} from 'react-router';
import {VStack} from '@astryxdesign/core/VStack';
import {HStack} from '@astryxdesign/core/HStack';
import {Center} from '@astryxdesign/core/Center';
import {Card} from '@astryxdesign/core/Card';
import {Heading} from '@astryxdesign/core/Heading';
import {Text} from '@astryxdesign/core/Text';
import {TextInput} from '@astryxdesign/core/TextInput';
import {Button} from '@astryxdesign/core/Button';
import {Banner} from '@astryxdesign/core/Banner';
import {Badge} from '@astryxdesign/core/Badge';
import {Divider} from '@astryxdesign/core/Divider';
import {Icon} from '@astryxdesign/core/Icon';
import {Link} from '@astryxdesign/core/Link';
import {List, ListItem} from '@astryxdesign/core/List';
import {TabList, Tab} from '@astryxdesign/core/TabList';
import {useMediaQuery} from '@astryxdesign/core/hooks';
import {AcademicCapIcon, BuildingOffice2Icon, EyeIcon, EyeSlashIcon, ShieldCheckIcon} from '@heroicons/react/24/outline';
import {ApiError} from '../../api/client';
import {HOME, RoleMismatch, useAuth, type Role} from '../../auth/AuthContext';
import {DEMO_ACCOUNTS} from '../../lib/demoAccounts';
import {QUICK_LOGIN} from '../../lib/env';
import {t} from '../../lib/i18n';

const ROLES: Role[] = ['etudiant', 'representant', 'administrateur'];
const ICONS = {etudiant: AcademicCapIcon, representant: BuildingOffice2Icon, administrateur: ShieldCheckIcon};

type Notice =
  | {kind: 'error'; text: string}
  | {kind: 'mismatch'; actual: Role}
  | {kind: 'org'; status: 'EN_ATTENTE_VERIFICATION' | 'REFUSE'; motif?: string | null; home: string};

function errorText(e: unknown): string {
  if (e instanceof ApiError && e.code && t.login.errors[e.code]) return t.login.errors[e.code];
  return (e as Error).message;
}

export default function ConnexionPage() {
  const {me, login} = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [role, setRole] = useState<Role>('etudiant');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isPasswordShown, setIsPasswordShown] = useState(false);
  const [pending, setPending] = useState<string | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const isNarrow = useMediaQuery('(max-width: 479px)');

  // signed in already (and not on the organisme notice of this page): go to the role's home
  if (me && notice?.kind !== 'org') return <Navigate to={HOME[me.role as Role]} replace />;

  const chooseRole = (r: Role) => {
    setRole(r);
    setNotice(null);
  };

  const signIn = async (mail: string, pass: string, key: string, asRole: Role) => {
    setNotice(null);
    if (!mail || !pass) {
      setNotice({kind: 'error', text: t.auth.missing});
      return;
    }
    setPending(key);
    try {
      const current = await login(mail, pass, asRole);
      const from = (location.state as {from?: string} | null)?.from;
      const home = from && from !== '/connexion' ? from : HOME[current.role as Role];
      const orgStatus = current.organisme?.statut;
      if (orgStatus === 'EN_ATTENTE_VERIFICATION' || orgStatus === 'REFUSE') {
        setNotice({kind: 'org', status: orgStatus, motif: current.organisme?.motif_refus, home});
      } else {
        navigate(home, {replace: true});
      }
    } catch (e) {
      setNotice(e instanceof RoleMismatch ? {kind: 'mismatch', actual: e.actual} : {kind: 'error', text: errorText(e)});
    } finally {
      setPending(null);
    }
  };

  const demo = DEMO_ACCOUNTS.filter(a => a.role === role);
  const isBusy = pending !== null;

  return (
    <Center axis="horizontal" padding={isNarrow ? 0 : 2}>
      <VStack width="100%" maxWidth={480}>
        <Card padding={isNarrow ? 4 : 6} width="100%">
          <VStack gap={5} hAlign="stretch">
            <TabList value={role} onChange={v => chooseRole(v as Role)} layout="fill" size={isNarrow ? 'sm' : 'md'} overflow="visible" hasDivider role="tablist">
              {ROLES.map(r => (
                <Tab key={r} value={r} label={isNarrow ? t.login.tabsShort[r] : t.login.tabs[r]} icon={<Icon icon={ICONS[r]} size="sm" />} />
              ))}
            </TabList>

            <HStack gap={3} vAlign="center">
              <Icon icon={ICONS[role]} size="lg" color="accent" />
              <VStack gap={0.5}>
                <Heading level={1}>{t.login.titles[role]}</Heading>
                <Text color="secondary">{t.login.helpers[role]}</Text>
              </VStack>
            </HStack>

            {notice?.kind === 'error' && (
              <VStack role="alert" gap={2}>
                <Banner status="error" title={notice.text} container="card" />
              </VStack>
            )}
            {notice?.kind === 'mismatch' && (
              <VStack role="alert" gap={2}>
                <Banner status="warning" title={t.login.mismatch(t.login.mismatchRoles[notice.actual])} container="card" />
                <HStack>
                  <Button label={t.login.useTab(t.login.tabs[notice.actual])} onClick={() => chooseRole(notice.actual)} />
                </HStack>
              </VStack>
            )}
            {notice?.kind === 'org' && (
              <VStack role="alert" gap={2}>
                <Banner
                  status={notice.status === 'REFUSE' ? 'error' : 'warning'}
                  title={notice.status === 'REFUSE' ? t.login.orgRefusedTitle : t.login.orgPendingTitle}
                  description={notice.status === 'REFUSE' ? t.login.orgRefusedText(notice.motif) : t.login.orgPendingText}
                  container="card"
                />
                <HStack>
                  <Button label={t.login.continue} variant="primary" onClick={() => navigate(notice.home, {replace: true})} />
                </HStack>
              </VStack>
            )}

            {notice?.kind !== 'org' && (
              <>
                <TextInput label={t.auth.email} value={email} onChange={setEmail} type="email" size="lg" autoComplete="username" />
                <HStack gap={2} vAlign="end">
                  <VStack width="100%">
                    <TextInput
                      label={t.auth.password}
                      value={password}
                      onChange={setPassword}
                      type={isPasswordShown ? 'text' : 'password'}
                      size="lg"
                      autoComplete="current-password"
                      onEnter={() => void signIn(email, password, 'form', role)}
                    />
                  </VStack>
                  <Button
                    label={isPasswordShown ? t.login.hidePassword : t.login.showPassword}
                    isIconOnly
                    size="lg"
                    variant="secondary"
                    icon={<Icon icon={isPasswordShown ? EyeSlashIcon : EyeIcon} size="md" />}
                    onClick={() => setIsPasswordShown(!isPasswordShown)}
                  />
                </HStack>
                <Button
                  label={t.auth.submit}
                  variant="primary"
                  size="lg"
                  isLoading={pending === 'form'}
                  isDisabled={isBusy && pending !== 'form'}
                  onClick={() => void signIn(email, password, 'form', role)}
                />
                <VStack gap={2}>
                  <Link href="/mot-de-passe-oublie">{t.auth.forgot}</Link>
                  {role === 'etudiant' && (
                    <Text color="secondary">
                      {t.auth.noAccount} <Link href="/inscription?type=etudiant">{t.login.signupStudent}</Link>
                    </Text>
                  )}
                  {role === 'representant' && (
                    <VStack gap={0.5}>
                      <Text color="secondary">
                        {t.auth.noAccount} <Link href="/inscription?type=representant">{t.login.signupOrg}</Link>
                      </Text>
                      <Text type="supporting" color="secondary">
                        {t.login.orgSignupNote}
                      </Text>
                    </VStack>
                  )}
                </VStack>
              </>
            )}

            {QUICK_LOGIN && notice?.kind !== 'org' && (
              <VStack gap={3}>
                <Divider label={t.auth.quickTitle} />
                <Text type="supporting" color="secondary">
                  {t.auth.quickText}
                </Text>
                {demo.length ? (
                  <List hasDividers>
                    {demo.map(a => (
                      <ListItem
                        key={a.email}
                        label={a.role === 'administrateur' ? t.status.roles.administrateur : a.name}
                        description={a.role === 'administrateur' ? t.app.name : a.detail}
                        startContent={<Icon icon={ICONS[a.role]} size="md" />}
                        endContent={<Badge label={t.login.tabs[a.role]} />}
                        isDisabled={isBusy}
                        onClick={() => void signIn(a.email, a.password, a.email, role)}
                      />
                    ))}
                  </List>
                ) : (
                  <Text color="secondary">{t.login.demoNone}</Text>
                )}
              </VStack>
            )}
          </VStack>
        </Card>
      </VStack>
    </Center>
  );
}
