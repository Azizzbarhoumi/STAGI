import type {ReactNode} from 'react';
import {Navigate, useLocation} from 'react-router';
import {HOME, useAuth, type Role} from './AuthContext';
import {Loading} from '../components/States';

/** Guards a route: signed out -> sign-in page; wrong role -> that role's home page. */
export function RequireRole({roles, children}: {roles?: Role[]; children: ReactNode}) {
  const {me, role, isReady} = useAuth();
  const location = useLocation();
  if (!isReady) return <Loading />;
  if (!me || !role) return <Navigate to="/connexion" replace state={{from: location.pathname}} />;
  if (roles && !roles.includes(role)) return <Navigate to={HOME[role]} replace />;
  return <>{children}</>;
}
