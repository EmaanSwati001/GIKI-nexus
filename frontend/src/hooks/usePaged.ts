import { useCallback, useEffect, useRef, useState } from 'react';

type PageFetcher<T> = (skip: number, limit: number) => Promise<{ items: T[]; total: number }>;

/**
 * Paginated list state. Refetches from the first page whenever `deps` change,
 * ignores responses from superseded requests, and appends on `more()`.
 */
export function usePaged<T>(fetchPage: PageFetcher<T>, deps: unknown[], pageSize = 50) {
  const [items, setItems] = useState<T[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestId = useRef(0);
  const fetcherRef = useRef(fetchPage);
  fetcherRef.current = fetchPage;

  const load = useCallback(() => {
    const id = ++requestId.current;
    setLoading(true);
    setError(null);
    fetcherRef
      .current(0, pageSize)
      .then((res) => {
        if (id !== requestId.current) return;
        setItems(res.items);
        setTotal(res.total);
      })
      .catch((err) => id === requestId.current && setError(err.message || 'Could not load this list.'))
      .finally(() => id === requestId.current && setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pageSize, ...deps]);

  useEffect(() => {
    load();
  }, [load]);

  const more = useCallback(() => {
    const id = requestId.current;
    setLoadingMore(true);
    fetcherRef
      .current(items.length, pageSize)
      .then((res) => {
        if (id !== requestId.current) return;
        setItems((prev) => [...prev, ...res.items]);
        setTotal(res.total);
      })
      .catch((err) => setError(err.message || 'Could not load more.'))
      .finally(() => setLoadingMore(false));
  }, [items.length, pageSize]);

  return { items, total, loading, loadingMore, error, more, reload: load };
}

/** Value that only updates after `delay` ms without changes (for search boxes). */
export function useDebounced<T>(value: T, delay = 250): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = window.setTimeout(() => setV(value), delay);
    return () => window.clearTimeout(t);
  }, [value, delay]);
  return v;
}
