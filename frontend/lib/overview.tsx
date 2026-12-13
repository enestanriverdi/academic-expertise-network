'use client';

import { createContext, useContext } from 'react';
import type { Overview } from './types';

const OverviewContext = createContext<Overview | null>(null);

export const OverviewProvider = OverviewContext.Provider;

// AppShell sayfaları ancak veri geldikten sonra çizdiği için burada hep dolu gelir
export function useOverview(): Overview {
  const overview = useContext(OverviewContext);
  if (overview === null) throw new Error('useOverview, AppShell içinde kullanılmalı');
  return overview;
}
