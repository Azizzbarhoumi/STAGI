import {createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode} from 'react';
import {api, call, setUnauthorizedHandler, tokenStore, type Schemas} from '../api/client';
import {t} from '../lib/i18n';

/** The three authenticated actors of the document; the Visiteur has no account. */
export type Role = 'etudiant' | 'representant' | 'administrateur';
type Me = Schemas['MeOut'];

interface AuthValue {
  me: Me | null;
  role: Role | null;
  isReady: boolean;
  /** CU02. With `expectedRole`, a valid account of another role is not signed in: the token is revoked
   * and a RoleMismatch is thrown, so the login page can point to the right tab. */
  login: (email: string, password: string, expectedRole?: Role) => Promise<Me>;
  /** CU02 terminer sa session: the token is revoked on the server too. */
  logout: () => Promise<void>;
  /** Forget the session locally (expired token, deleted account). */
  forget: () => void;
  refreshMe: () => Promise<void>;
}

/** Valid credentials, but the account's role is not the tab the visitor chose. */
export class RoleMismatch extends Error {
  readonly actual: Role;
  constructor(actual: Role) {
    super(`role ${actual}`);
    this.actual = actual;
  }
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({children}: {children: ReactNode}) {
  const [me, setMe] = useState<Me | null>(null);
  const [isReady, setIsReady] = useState(false);

  const forget = useCallback(() => {
    tokenStore.clear();
    setMe(null);
  }, []);

  const logout = useCallback(async () => {
    try {
      await call(api.POST('/auth/deconnexion'));
    } catch {
      /* the local session ends anyway */
    }
    forget();
  }, [forget]);

  const refreshMe = useCallback(async () => {
    setMe(await call(api.GET('/auth/me')));
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(forget);
    if (!tokenStore.get()) {
      setIsReady(true);
      return;
    }
    refreshMe()
      .catch(() => forget())
      .finally(() => setIsReady(true));
  }, [forget, refreshMe]);

  const login = useCallback(async (email: string, password: string, expectedRole?: Role) => {
    const token = await call(api.POST('/auth/login', {body: {email, password}}));
    tokenStore.set(token.access_token);
    if (expectedRole && token.role !== expectedRole) {
      try {
        await call(api.POST('/auth/deconnexion')); // discard the session on the server too
      } catch {
        /* the token is dropped locally anyway */
      }
      tokenStore.clear();
      throw new RoleMismatch(token.role as Role);
    }
    const current = await call(api.GET('/auth/me'));
    setMe(current);
    return current;
  }, []);

  const value = useMemo<AuthValue>(
    () => ({me, role: (me?.role as Role | undefined) ?? null, isReady, login, logout, forget, refreshMe}),
    [me, isReady, login, logout, forget, refreshMe],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const value = useContext(AuthContext);
  if (!value) throw new Error('useAuth outside AuthProvider');
  return value;
}

export const HOME: Record<Role, string> = {
  etudiant: '/etudiant/recommandations',
  representant: '/organisme/offres',
  administrateur: '/admin/organismes',
};

export function displayName(me: Me | null): string {
  if (!me) return '';
  if (me.etudiant) return `${me.etudiant.prenom} ${me.etudiant.nom}`;
  if (me.representant) return `${me.representant.prenom} ${me.representant.nom}`;
  return t.status.roles.administrateur;
}
