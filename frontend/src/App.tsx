import {lazy, Suspense} from 'react';
import {BrowserRouter, Navigate, Route, Routes} from 'react-router';
import {LinkProvider} from '@astryxdesign/core/Link';
import {AuthProvider, HOME, useAuth, type Role} from './auth/AuthContext';
import {NotificationsProvider} from './auth/NotificationsContext';
import {RequireRole} from './auth/RequireRole';
import {AppLayout} from './components/AppLayout';
import {RouterLink} from './components/RouterLink';
import {Loading} from './components/States';
import LoginPage from './pages/Login';

const MyCv = lazy(() => import('./pages/student/MyCv'));
const Recommendations = lazy(() => import('./pages/student/Recommendations'));
const AllOffers = lazy(() => import('./pages/student/AllOffers'));
const OfferDetail = lazy(() => import('./pages/student/OfferDetail'));
const MyApplications = lazy(() => import('./pages/student/MyApplications'));
const StudentProfile = lazy(() => import('./pages/student/Profile'));
const MyOffers = lazy(() => import('./pages/company/MyOffers'));
const OfferApplications = lazy(() => import('./pages/company/OfferApplications'));
const CandidateDetail = lazy(() => import('./pages/company/CandidateDetail'));
const CompanyInterviews = lazy(() => import('./pages/company/Interviews'));
const CompanyProfile = lazy(() => import('./pages/company/CompanyProfile'));
const AdminCompanies = lazy(() => import('./pages/admin/Companies'));
const AdminUsers = lazy(() => import('./pages/admin/Users'));
const AdminModeration = lazy(() => import('./pages/admin/Moderation'));
const AdminStatistics = lazy(() => import('./pages/admin/Statistics'));
const Notifications = lazy(() => import('./pages/Notifications'));

function Home() {
  const {role, isReady} = useAuth();
  if (!isReady) return <Loading />;
  return <Navigate to={role ? HOME[role as Role] : '/login'} replace />;
}

function Shell() {
  return (
    <RequireRole>
      <NotificationsProvider>
        <AppLayout />
      </NotificationsProvider>
    </RequireRole>
  );
}

const student = (el: React.ReactNode) => <RequireRole roles={['etudiant']}>{el}</RequireRole>;
const company = (el: React.ReactNode) => <RequireRole roles={['entreprise']}>{el}</RequireRole>;
const admin = (el: React.ReactNode) => <RequireRole roles={['admin']}>{el}</RequireRole>;

export default function App() {
  return (
    <BrowserRouter>
      <LinkProvider component={RouterLink}>
        <AuthProvider>
          <Suspense fallback={<Loading />}>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route element={<Shell />}>
                <Route path="/student/cv" element={student(<MyCv />)} />
                <Route path="/student/recommendations" element={student(<Recommendations />)} />
                <Route path="/student/offers" element={student(<AllOffers />)} />
                <Route path="/student/offers/:id" element={student(<OfferDetail />)} />
                <Route path="/student/applications" element={student(<MyApplications />)} />
                <Route path="/student/profile" element={student(<StudentProfile />)} />
                <Route path="/company/offers" element={company(<MyOffers />)} />
                <Route path="/company/offers/:id/applications" element={company(<OfferApplications />)} />
                <Route path="/company/applications/:id" element={company(<CandidateDetail />)} />
                <Route path="/company/interviews" element={company(<CompanyInterviews />)} />
                <Route path="/company/profile" element={company(<CompanyProfile />)} />
                <Route path="/admin/companies" element={admin(<AdminCompanies />)} />
                <Route path="/admin/users" element={admin(<AdminUsers />)} />
                <Route path="/admin/offers" element={admin(<AdminModeration />)} />
                <Route path="/admin/statistics" element={admin(<AdminStatistics />)} />
                <Route path="/notifications" element={<Notifications />} />
              </Route>
              <Route path="*" element={<Home />} />
            </Routes>
          </Suspense>
        </AuthProvider>
      </LinkProvider>
    </BrowserRouter>
  );
}
