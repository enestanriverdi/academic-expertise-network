import type { Metadata } from 'next';
import { PathView } from './path-view';

export const metadata: Metadata = { title: 'Bağlantı yolu' };

export default function PathPage() {
  return <PathView />;
}
