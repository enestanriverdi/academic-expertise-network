import type { Metadata } from 'next';
import { ButtonLink, EmptyState } from '@/components/ui';

export const metadata: Metadata = { title: 'Sayfa bulunamadı' };

export default function NotFound() {
  return (
    <EmptyState title="Bu sayfa bulunamadı">
      <p>Adres yanlış yazılmış ya da sayfa taşınmış olabilir.</p>
      <ButtonLink href="/" className="mt-5">
        Ana sayfaya dön
      </ButtonLink>
    </EmptyState>
  );
}
