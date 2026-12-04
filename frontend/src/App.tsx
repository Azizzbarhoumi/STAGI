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
