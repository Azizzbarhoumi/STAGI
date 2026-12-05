import {useToast} from '@astryxdesign/core/Toast';
import {useNotifications} from '../auth/NotificationsContext';
import {useCallback, useEffect, useRef, useState} from 'react';
import {subscribeLang} from './i18n';

export interface ApiState<T> {
  data: T | undefined;
  error: Error | undefined;
  isLoading: boolean;
  /** Fetches again; the current data stays on screen while it runs. */
  reload: () => Promise<void>;
}

/** Loads data on mount and whenever `deps` change. */
export function useApi<T>(fetcher: () => Promise<T>, deps: unknown[] = []): ApiState<T> {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<Error>();
  const [isLoading, setIsLoading] = useState(true);
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;
  const run = useRef(0);

  const load = useCallback(async () => {
    const id = ++run.current;
    setIsLoading(true);
    try {
      const result = await fetcherRef.current();
      if (id === run.current) {
        setData(result);
        setError(undefined);
      }
    } catch (e) {
      if (id === run.current) setError(e as Error);
    } finally {
      if (id === run.current) setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  // FR | EN switch: fetch again, so the texts written by the AI module follow the language
  useEffect(() => {
    const stop = subscribeLang(() => void load());
    return () => {
      stop();
    };
  }, [load]);

  return {data, error, isLoading, reload: load};
}

/** Wraps an action: `isPending` while it runs (to disable its button), errors shown as a toast by the caller. */
export function useAction<A extends unknown[], R>(action: (...args: A) => Promise<R>) {
  const [isPending, setIsPending] = useState(false);
  const run = useCallback(
    async (...args: A): Promise<R> => {
      setIsPending(true);
      try {
        return await action(...args);
      } finally {
        setIsPending(false);
      }
    },
    [action],
  );
  return {run, isPending};
}

/** The value, once it has stopped changing for `ms` (search boxes). */
export function useDebounced<T>(value: T, ms = 300): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const id = window.setTimeout(() => setDebounced(value), ms);
    return () => window.clearTimeout(id);
  }, [value, ms]);
  return debounced;
}

/**
 * Runs a user action with a toast: the success message, or the backend's French error message.
 * Returns the action's result, or undefined when it failed.
 */

export function useRun() {
  const showToast = useToast();
  const bell = useNotifications();
  const [pending, setPending] = useState<string | null>(null);
  const run = useCallback(
    async <R,>(key: string, action: () => Promise<R>, success?: string | ((r: R) => string)): Promise<R | undefined> => {
      setPending(key);
      try {
        const r = await action();
        if (success) showToast({body: typeof success === 'function' ? success(r) : success});
        void bell.refresh();
        return r;
      } catch (e) {
        showToast({body: (e as Error).message, type: 'error'});
        return undefined;
      } finally {
        setPending(null);
      }
    },
    [showToast, bell],
  );
  return {run, pending, isPending: (key: string) => pending === key};
}
