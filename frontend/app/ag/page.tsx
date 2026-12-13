import type { Metadata } from 'next';
import { NetworkView } from './network-view';

export const metadata: Metadata = { title: 'Ağ haritası' };

export default function NetworkPage() {
  return <NetworkView />;
}
