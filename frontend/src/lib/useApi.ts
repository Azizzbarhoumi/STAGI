import {useCallback, useEffect, useRef, useState} from 'react';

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
