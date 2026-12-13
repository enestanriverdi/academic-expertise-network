import type { Metadata } from 'next';
import { AdvisorView } from './advisor-view';

export const metadata: Metadata = { title: 'Danışman bul' };

export default function AdvisorPage() {
  return <AdvisorView />;
}
