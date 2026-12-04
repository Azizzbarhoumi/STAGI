/** The app frame: side navigation for the role, header with role switcher, bell and sign out. */
import {Suspense, type ComponentType, type SVGProps} from 'react';
import {Outlet, useLocation, useNavigate} from 'react-router';
import {AppShell} from '@astryxdesign/core/AppShell';
import {SideNav, SideNavHeading, SideNavItem, SideNavSection} from '@astryxdesign/core/SideNav';
import {TopNav} from '@astryxdesign/core/TopNav';
import {HStack} from '@astryxdesign/core/HStack';
import {Button} from '@astryxdesign/core/Button';
import {Badge} from '@astryxdesign/core/Badge';
import {Icon} from '@astryxdesign/core/Icon';
import {Text} from '@astryxdesign/core/Text';
import {Selector} from '@astryxdesign/core/Selector';
import {useToast} from '@astryxdesign/core/Toast';
import {
  AcademicCapIcon,
  BellIcon,
  BriefcaseIcon,
  BuildingOffice2Icon,
  CalendarDaysIcon,
  ChartBarIcon,
  ClipboardDocumentListIcon,
  DocumentTextIcon,
  FlagIcon,
  SparklesIcon,
  UserCircleIcon,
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

const NAV: Record<Role, NavEntry[]> = {
  etudiant: [
    {to: '/student/cv', label: t.nav.myCv, icon: DocumentTextIcon},
    {to: '/student/recommendations', label: t.nav.recommendations, icon: SparklesIcon},
    {to: '/student/offers', label: t.nav.allOffers, icon: BriefcaseIcon},
    {to: '/student/applications', label: t.nav.myApplications, icon: ClipboardDocumentListIcon},
    {to: '/notifications', label: t.nav.notifications, icon: BellIcon},
    {to: '/student/profile', label: t.nav.profile, icon: UserCircleIcon},
  ],
  entreprise: [
    {to: '/company/offers', label: t.nav.myOffers, icon: BriefcaseIcon},
    {to: '/company/interviews', label: t.nav.interviews, icon: CalendarDaysIcon},
    {to: '/notifications', label: t.nav.notifications, icon: BellIcon},
    {to: '/company/profile', label: t.nav.companyProfile, icon: BuildingOffice2Icon},
  ],
  admin: [
    {to: '/admin/companies', label: t.nav.pendingCompanies, icon: BuildingOffice2Icon},
    {to: '/admin/users', label: t.nav.users, icon: UsersIcon},
    {to: '/admin/offers', label: t.nav.moderation, icon: FlagIcon},
    {to: '/admin/statistics', label: t.nav.statistics, icon: ChartBarIcon},
    {to: '/notifications', label: t.nav.notifications, icon: BellIcon},
  ],
};

function RoleSwitcher() {
  const {me, login} = useAuth();
  const navigate = useNavigate();
  const showToast = useToast();
  if (!QUICK_LOGIN || !DEMO_ACCOUNTS.length) return null;
  return (
    <Selector
      label={t.nav.switchAccount}
      isLabelHidden
      size="sm"
      variant="secondary"
      width={260}
      value={me?.email}
      options={DEMO_ACCOUNTS.map(a => ({value: a.email, label: a.role === 'admin' ? a.name : `${a.name} · ${ROLE_LABEL[a.role]}`}))}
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

export function AppLayout() {
  const {me, role, logout} = useAuth();
  const {unread} = useNotifications();
  const {pathname} = useLocation();
  const navigate = useNavigate();
  if (!me || !role) return null;
  const entries = NAV[role];

  return (
    <AppShell
      sideNav={
        <SideNav
          header={
            <SideNavHeading
              icon={<Icon icon={AcademicCapIcon} size="md" />}
              heading={t.app.name}
              subheading={t.app.tagline}
            />
          }>
          <SideNavSection title={ROLE_LABEL[role]}>
            {entries.map(e => (
              <SideNavItem
                key={e.to}
                href={e.to}
                label={e.label}
                icon={e.icon}
                isSelected={pathname === e.to || pathname.startsWith(`${e.to}/`)}
                endContent={e.to === '/notifications' && unread ? <Badge label={String(unread)} variant="error" /> : undefined}
              />
            ))}
          </SideNavSection>
        </SideNav>
      }
      topNav={
        <TopNav
          endContent={
            <HStack gap={3} vAlign="center">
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
              <Text weight="medium">{displayName(me)}</Text>
              <Button
                label={t.nav.signOut}
                variant="secondary"
                size="sm"
                onClick={() => {
                  logout();
                  navigate('/login');
                }}
              />
            </HStack>
          }
        />
      }
      contentPadding={6}>
      <Suspense fallback={<Loading />}>
        <Outlet />
      </Suspense>
    </AppShell>
  );
}
