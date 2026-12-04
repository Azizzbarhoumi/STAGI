import {createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode} from 'react';
import {api, call, setUnauthorizedHandler, tokenStore, type Schemas} from '../api/client';

export type Role = 'etudiant' | 'entreprise' | 'admin';
type Me = Schemas['MeOut'];

interface AuthValue {
  me: Me | null;
  role: Role | null;
  isReady: boolean;
  login: (email: string, password: string) => Promise<Me>;
  logout: () => void;
  refreshMe: () => Promise<void>;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({children}: {children: ReactNode}) {
  const [me, setMe] = useState<Me | null>(null);
  const [isReady, setIsReady] = useState(false);

  const logout = useCallback(() => {
    tokenStore.clear();
    setMe(null);
  }, []);

  const refreshMe = useCallback(async () => {
    setMe(await call(api.GET('/auth/me')));
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(logout);
    if (!tokenStore.get()) {
      setIsReady(true);
      return;
    }
    refreshMe()
      .catch(() => logout())
      .finally(() => setIsReady(true));
  }, [logout, refreshMe]);

  const login = useCallback(async (email: string, password: string) => {
    const token = await call(api.POST('/auth/login', {body: {email, password}}));
    tokenStore.set(token.access_token);
    const current = await call(api.GET('/auth/me'));
    setMe(current);
    return current;
  }, []);

  const value = useMemo<AuthValue>(
    () => ({me, role: (me?.role as Role | undefined) ?? null, isReady, login, logout, refreshMe}),
    [me, isReady, login, logout, refreshMe],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth outside AuthProvider');
  return value;
}

export const HOME: Record<Role, string> = {
  etudiant: '/student/recommendations',
  entreprise: '/company/offers',
  admin: '/admin/companies',
};

export function displayName(me: Me | null): string {
  if (!me) return '';
  if (me.etudiant) return `${me.etudiant.prenom} ${me.etudiant.nom}`;
  if (me.entreprise) return me.entreprise.nom;
  return me.email;
}
