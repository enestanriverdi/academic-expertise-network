import type { Metadata } from 'next';
import { UniversitiesView } from './universities-view';

export const metadata: Metadata = { title: 'Üniversiteler' };

export default function UniversitiesPage() {
  return <UniversitiesView />;
}
