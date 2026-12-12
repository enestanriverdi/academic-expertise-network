import type { Metadata } from 'next';
import { PerformanceView } from './performance-view';

export const metadata: Metadata = { title: 'Performans testi' };

export default function PerformancePage() {
  return <PerformanceView />;
}
