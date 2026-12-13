import type { Metadata } from 'next';
import { FieldsView } from './fields-view';

export const metadata: Metadata = { title: 'Çalışma alanları' };

export default function FieldsPage() {
  return <FieldsView />;
}
