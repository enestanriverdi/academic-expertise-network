import type { Metadata } from 'next';
import { DirectoryView } from './directory-view';

export const metadata: Metadata = { title: 'Akademisyenler' };

export default function AcademicsPage() {
  return <DirectoryView />;
}
