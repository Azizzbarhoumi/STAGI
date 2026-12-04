import {createContext, useCallback, useContext, useEffect, useState, type ReactNode} from 'react';
import {api, call} from '../api/client';
import {useAuth} from './AuthContext';

interface NotificationsValue {
  unread: number;
  refresh: () => Promise<void>;
}
const Ctx = createContext<NotificationsValue>({unread: 0, refresh: async () => {}});

/** Unread count for the bell: polled every 15 s and refreshed after actions. */
export function NotificationsProvider({children}: {children: ReactNode}) {
  const [unread, setUnread] = useState(0);
  const userId = useAuth().me?.id;
  const refresh = useCallback(async () => {
    try {
      const list = await call(api.GET('/notifications', {params: {query: {non_lues: true}}}));
      setUnread(list.length);
    } catch {
      /* the bell is best effort: the page shows its own errors */
    }
  }, []);
  useEffect(() => {
    void refresh();
    const id = window.setInterval(() => void refresh(), 15000);
    return () => window.clearInterval(id);
  }, [refresh, userId]); // a new account (role switcher) gets its own count at once
  return <Ctx.Provider value={{unread, refresh}}>{children}</Ctx.Provider>;
}

export const useNotifications = () => useContext(Ctx);
