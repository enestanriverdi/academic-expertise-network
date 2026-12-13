import { Suspense } from 'react';
import type { Metadata } from 'next';
import { Schibsted_Grotesk } from 'next/font/google';
import { AppShell } from '@/components/app-shell';
import './globals.css';

const schibsted = Schibsted_Grotesk({
  variable: '--font-schibsted',
  subsets: ['latin', 'latin-ext'],
});

export const metadata: Metadata = {
  title: { default: 'Akademik Uzmanlık Ağı', template: '%s | Akademik Uzmanlık Ağı' },
  description:
    'Bilgisayar mühendisliği akademisyenlerini ortak çalışma alanları üzerinden birbirine bağlayan ağ.',
};

export default function RootLayout({ children }: LayoutProps<'/'>) {
  return (
    <html lang="tr" className={`${schibsted.variable} antialiased`}>
      <body>
        <Suspense>
          <AppShell>{children}</AppShell>
        </Suspense>
      </body>
    </html>
  );
}
