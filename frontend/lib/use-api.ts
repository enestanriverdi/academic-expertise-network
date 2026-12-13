'use client';

import { useEffect, useState } from 'react';

const API_BASE = 'http://127.0.0.1:8000';

interface ApiState<T> {
  key: string;
  data: T | null;
  failed: boolean;
}

// path null ise istek atılmaz
export function useApi<T>(path: string | null) {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<ApiState<T>>({ key: '', data: null, failed: false });
  const key = path === null ? '' : `${attempt}:${path}`;

  useEffect(() => {
    if (path === null) return;
    const controller = new AbortController();
    fetch(API_BASE + path, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error('API hatası');
        return response.json();
      })
      .then((data: T) => setState({ key, data, failed: false }))
      .catch(() => {
        // Sayfa değiştiği için iptal edilen istek hata sayılmaz
        if (!controller.signal.aborted) setState({ key, data: null, failed: true });
      });
    return () => controller.abort();
  }, [path, key]);

  const ready = key !== '' && state.key === key;
  return {
    data: ready ? state.data : null,
    failed: ready && state.failed,
    loading: key !== '' && !ready,
    retry: () => setAttempt((value) => value + 1),
  };
}
