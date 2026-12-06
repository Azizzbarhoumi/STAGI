/**
 * The frames of the four actors. Visiteur: top navigation (public offers and organismes, sign in, sign up).
 * Étudiant, Représentant d'organisme, Administrateur: side navigation with only the screens of their use
 * cases, a header with the bell, the demo role switcher and "Se déconnecter". Below the mobile breakpoint
 * AppShell moves the navigation into a drawer.
 */
import {Suspense, type ComponentType, type SVGProps} from 'react';
import {Outlet, useLocation, useNavigate} from 'react-router';
import {AppShell} from '@astryxdesign/core/AppShell';
import {SideNav, SideNavHeading, SideNavItem, SideNavSection} from '@astryxdesign/core/SideNav';
import {TopNav, TopNavHeading, TopNavItem} from '@astryxdesign/core/TopNav';
import {HStack} from '@astryxdesign/core/HStack';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {Icon} from '@astryxdesign/core/Icon';
import {Text} from '@astryxdesign/core/Text';
import {Selector} from '@astryxdesign/core/Selector';
import {useMediaQuery} from '@astryxdesign/core/hooks';
import {LanguageSwitch} from './LanguageSwitch';
import {useToast} from '@astryxdesign/core/Toast';
import {
  AcademicCapIcon,
  AdjustmentsHorizontalIcon,
  BellIcon,
  BookmarkIcon,
  BriefcaseIcon,
  BuildingOffice2Icon,
  CalendarDaysIcon,
  ChartBarIcon,
  CheckBadgeIcon,
  ClipboardDocumentListIcon,
  DocumentCheckIcon,
  DocumentTextIcon,
  FlagIcon,
  ListBulletIcon,
  MagnifyingGlassIcon,
  ScaleIcon,
  ShieldCheckIcon,
  SparklesIcon,
  UserCircleIcon,
  UserGroupIcon,
  UsersIcon,
} from '@heroicons/react/24/outline';
import {displayName, HOME, useAuth, type Role} from '../auth/AuthContext';
import {useNotifications} from '../auth/NotificationsContext';
import {DEMO_ACCOUNTS} from '../lib/demoAccounts';
import {QUICK_LOGIN} from '../lib/env';
import {ROLE_LABEL} from '../lib/status';
import {t} from '../lib/i18n';
import {Loading} from './States';

interface NavEntry {
  to: string;
  label: string;
  icon: ComponentType<SVGProps<SVGSVGElement>>;
}

/** One entry per screen of the actor's use cases (document section 3). */
const NAV = (): Record<Role, NavEntry[]> => ({
  etudiant: [
    {to: '/etudiant/recommandations', label: t.nav.recommendations, icon: SparklesIcon}, // CU11 CU12
    {to: '/etudiant/offres', label: t.nav.searchOffers, icon: MagnifyingGlassIcon}, // CU09
    {to: '/etudiant/favoris', label: t.nav.favorites, icon: BookmarkIcon}, // CU10
    {to: '/etudiant/candidatures', label: t.nav.myApplications, icon: ClipboardDocumentListIcon}, // CU14 CU15 CU26
    {to: '/etudiant/entretiens', label: t.nav.interviews, icon: CalendarDaysIcon}, // CU39 CU40
    {to: '/etudiant/propositions', label: t.nav.proposals, icon: DocumentCheckIcon}, // CU41, CU16
    {to: '/etudiant/cv', label: t.nav.myCv, icon: DocumentTextIcon}, // CU07
    {to: '/etudiant/profil', label: t.nav.profile, icon: UserCircleIcon}, // CU06
    {to: '/etudiant/recherche', label: t.nav.search, icon: AdjustmentsHorizontalIcon}, // CU08
  ],
  representant: [
    {to: '/organisme/offres', label: t.nav.myOffers, icon: BriefcaseIcon}, // CU42 CU43 CU44 CU45 CU46 CU47 CU22 CU23
    {to: '/organisme/entretiens', label: t.nav.interviews, icon: CalendarDaysIcon}, // CU24 CU25
    {to: '/organisme/profils', label: t.nav.profiles, icon: MagnifyingGlassIcon}, // CU21
    {to: '/organisme/indicateurs', label: t.nav.indicators, icon: ChartBarIcon}, // CU32
    {to: '/organisme/profil', label: t.nav.organisme, icon: BuildingOffice2Icon}, // CU17
    {to: '/organisme/membres', label: t.nav.members, icon: UserGroupIcon}, // CU17 (members)
  ],
  administrateur: [
    {to: '/admin/organismes', label: t.nav.verify, icon: CheckBadgeIcon}, // CU29
    {to: '/admin/signalements', label: t.nav.moderation, icon: FlagIcon}, // CU30
    {to: '/admin/utilisateurs', label: t.nav.users, icon: UsersIcon}, // CU30
    {to: '/admin/referentiels', label: t.nav.referentials, icon: ListBulletIcon}, // CU31
    {to: '/admin/politique', label: t.nav.policy, icon: ScaleIcon}, // CU31
    {to: '/admin/indicateurs', label: t.nav.globalIndicators, icon: ChartBarIcon}, // CU32
  ],
});

/** Every authenticated user: CU27, CU28, CU04. */
const COMMON = (): NavEntry[] => [
  {to: '/notifications', label: t.nav.notifications, icon: BellIcon},
  {to: '/signalements', label: t.nav.reports, icon: ShieldCheckIcon},
  {to: '/compte', label: t.nav.account, icon: UserCircleIcon},
];

function RoleSwitcher() {
  const {me, login} = useAuth();
  const navigate = useNavigate();
  const showToast = useToast();
  const isWide = useMediaQuery('(min-width: 900px)');
  // only for the demo accounts, and only where there is room for it
  if (!QUICK_LOGIN || !isWide || !DEMO_ACCOUNTS.some(a => a.email === me?.email)) return null;
  return (
    <Selector
      label={t.nav.switchAccount}
      isLabelHidden
      size="sm"
      variant="secondary"
      width={250}
      value={me?.email}
      options={DEMO_ACCOUNTS.map(a => ({value: a.email, label: `${a.name} · ${a.detail}`}))}
      onChange={async email => {
        const account = DEMO_ACCOUNTS.find(a => a.email === email);
        if (!account || account.email === me?.email) return;
        try {
          const current = await login(account.email, account.password);
          navigate(HOME[current.role as Role]);
        } catch (e) {
          showToast({body: (e as Error).message, type: 'error'});
        }
      }}
    />
  );
}

function isCurrent(pathname: string, to: string) {
  return pathname === to || pathname.startsWith(`${to}/`);
}

export function AppLayout() {
  const {me, role, logout} = useAuth();
  const {unread} = useNotifications();
  const {pathname} = useLocation();
  const navigate = useNavigate();
  const isWide = useMediaQuery('(min-width: 640px)');
  if (!me || !role) return null;

  const item = (e: NavEntry) => (
    <SideNavItem
      key={e.to}
      href={e.to}
      label={e.label}
      icon={e.icon}
      isSelected={isCurrent(pathname, e.to)}
      endContent={e.to === '/notifications' && unread ? <Badge label={String(unread)} variant="error" /> : undefined}
    />
  );

  return (
    <AppShell
      sideNav={
        <SideNav
          header={<SideNavHeading icon={<Icon icon={AcademicCapIcon} size="md" />} heading={t.app.name} subheading={ROLE_LABEL[role]} />}>
          <SideNavSection title={t.nav.sections[role]}>{NAV()[role].map(item)}</SideNavSection>
          <SideNavSection title={t.nav.sections.compte}>{COMMON().map(item)}</SideNavSection>
        </SideNav>
      }
      topNav={
        <TopNav
          label={t.app.name}
          endContent={
            <HStack gap={3} vAlign="center">
              <LanguageSwitch />
              <RoleSwitcher />
              <HStack gap={0.5} vAlign="center">
                <Button
                  label={t.nav.notificationsUnread(unread)}
                  isIconOnly
                  variant="ghost"
                  icon={<Icon icon={BellIcon} size="md" />}
                  href="/notifications"
                />
                {unread > 0 && <Badge label={String(unread)} variant="error" />}
              </HStack>
              {isWide && (
                <Text weight="medium" textWrap="nowrap">
                  {displayName(me)}
                </Text>
              )}
              <Button
                label={t.nav.signOut}
                variant="secondary"
                size="sm"
                onClick={async () => {
                  await logout();
                  navigate('/connexion');
                }}
              />
            </HStack>
          }
        />
      }
      contentPadding={isWide ? 6 : 3}>
      <Suspense fallback={<Loading />}>
        <Outlet />
      </Suspense>
    </AppShell>
  );
}

/** Visiteur (CU05, CU01, CU02, CU03): public offers and organismes, sign in and sign up. */
export function PublicLayout() {
  const {pathname} = useLocation();
  const {role} = useAuth();
  const isWide = useMediaQuery('(min-width: 640px)');
  return (
    <AppShell
      topNav={
        <TopNav
          label={t.app.name}
          heading={<TopNavHeading logo={<Icon icon={AcademicCapIcon} size="md" />} heading={t.app.name} headingHref="/offres" />}
          startContent={
            <>
              <TopNavItem label={t.nav.offers} href="/offres" isSelected={isCurrent(pathname, '/offres')} />
              <TopNavItem label={t.nav.organismes} href="/organismes" isSelected={isCurrent(pathname, '/organismes')} />
            </>
          }
          endContent={
            <HStack gap={2} vAlign="center">
              <LanguageSwitch />
              {role ? (
                <Button label={t.common.back} variant="primary" size="sm" href={HOME[role]} />
              ) : (
                isWide && (
                  <>
                    <Button label={t.nav.login} variant="secondary" size="sm" href="/connexion" />
                    <Button label={t.nav.signup} variant="primary" size="sm" href="/inscription" />
                  </>
                )
              )}
            </HStack>
          }
        />
      }
      contentPadding={isWide ? 6 : 3}>
      <Suspense fallback={<Loading />}>
        <Outlet />
      </Suspense>
    </AppShell>
  );
}
