'use client';

import { useState, type ReactNode } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  Boxes,
  Building2,
  GraduationCap,
  House,
  Menu,
  Route,
  Shapes,
  Timer,
  Users,
  Waypoints,
  X,
} from 'lucide-react';
import { OverviewProvider } from '@/lib/overview';
import { formatNumber } from '@/lib/text';
import type { Overview } from '@/lib/types';
import { useApi } from '@/lib/use-api';
import { ErrorState, Skeleton } from './ui';

const NAV_GROUPS = [
  {
    title: 'Keşfet',
    items: [
      { href: '/', label: 'Genel bakış', icon: House },
      { href: '/ag', label: 'Ağ haritası', icon: Waypoints },
      { href: '/topluluklar', label: 'Topluluklar', icon: Boxes },
    ],
  },
  {
    title: 'Dizin',
    items: [
      { href: '/akademisyenler', label: 'Akademisyenler', icon: Users },
      { href: '/alanlar', label: 'Çalışma alanları', icon: Shapes },
      { href: '/universiteler', label: 'Üniversiteler', icon: Building2 },
    ],
  },
  {
    title: 'Araçlar',
    items: [
      { href: '/danisman', label: 'Danışman bul', icon: GraduationCap },
      { href: '/yol', label: 'Bağlantı yolu', icon: Route },
      { href: '/performans', label: 'Performans testi', icon: Timer },
    ],
  },
];

// Logo: iki akademisyeni birbirine bağlayan bir alan
function Logo() {
  return (
    <svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true" className="shrink-0">
      <path d="M7 22 15 8l8 14" fill="none" stroke="var(--color-ink)" strokeWidth="1.6" />
      <rect x="10.5" y="3.5" width="9" height="9" rx="2" className="fill-field" />
      <circle cx="7" cy="22" r="4.5" className="fill-person" />
      <circle cx="23" cy="22" r="4.5" className="fill-person" />
    </svg>
  );
}

function Brand({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <Link href="/" onClick={onNavigate} className="flex items-center gap-2.5 rounded-lg">
      <Logo />
      <span className="text-[0.9375rem] leading-[1.15] font-bold tracking-[-0.01em]">
        Akademik
        <br />
        Uzmanlık Ağı
      </span>
    </Link>
  );
}

function isActive(pathname: string, href: string): boolean {
  // Akademisyen profili de dizinin altında sayılır
  if (href === '/akademisyenler' && pathname === '/akademisyen') return true;
  return pathname === href;
}

function Navigation({ pathname, onNavigate }: { pathname: string; onNavigate?: () => void }) {
  return (
    <nav aria-label="Ana menü" className="space-y-6">
      {NAV_GROUPS.map((group) => (
        <div key={group.title}>
          <div className="mb-1.5 px-3 text-[0.8125rem] text-ink-soft">{group.title}</div>
          <ul className="space-y-0.5">
            {group.items.map((item) => {
              const active = isActive(pathname, item.href);
              const Icon = item.icon;
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    onClick={onNavigate}
                    aria-current={active ? 'page' : undefined}
                    className={`flex h-10 items-center gap-3 rounded-lg px-3 text-sm transition-colors duration-150 ${
                      active
                        ? 'bg-surface font-semibold text-person shadow-raised'
                        : 'font-medium text-ink hover:bg-sand-deep'
                    }`}
                  >
                    <Icon size={17} strokeWidth={active ? 2.2 : 1.8} aria-hidden="true" />
                    {item.label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}

function PageSkeleton() {
  return (
    <div role="status">
      <span className="sr-only">Ağ verisi yükleniyor</span>
      <Skeleton className="h-9 w-72 max-w-full" />
      <Skeleton className="mt-3 h-5 w-[28rem] max-w-full" />
      <Skeleton className="mt-8 h-96 rounded-xl" />
    </div>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  // Menünün açıldığı sayfa tutulur, geri tuşuyla sayfa değişince menü kendiliğinden kapanır
  const [menuPath, setMenuPath] = useState<string | null>(null);
  const menuOpen = menuPath === pathname;
  const { data: overview, failed, retry } = useApi<Overview>('/api/overview');

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[15.5rem_minmax(0,1fr)]">
      <a
        href="#icerik"
        className="sr-only z-50 rounded-lg bg-person px-4 py-2 text-white focus:not-sr-only focus:absolute focus:top-3 focus:left-3"
      >
        İçeriğe geç
      </a>

      <aside className="sticky top-0 hidden h-dvh flex-col overflow-y-auto border-r border-line bg-sand px-3 py-5 lg:flex">
        <div className="mb-8 px-3">
          <Brand />
        </div>
        <Navigation pathname={pathname} />
        {overview && (
          <p className="mt-auto px-3 pt-8 text-[0.8125rem] leading-relaxed text-ink-soft">
            {formatNumber(overview.stats.academics)} akademisyen
            <br />
            {overview.stats.fields} alan, {overview.stats.universities} üniversite
          </p>
        )}
      </aside>

      <div
        className="sticky top-0 z-40 border-b border-line bg-sand lg:hidden"
        onKeyDown={(event) => {
          if (event.key === 'Escape') setMenuPath(null);
        }}
      >
        <div className="flex h-16 items-center justify-between px-4">
          <Brand onNavigate={() => setMenuPath(null)} />
          <button
            type="button"
            aria-expanded={menuOpen}
            aria-controls="mobil-menu"
            aria-label={menuOpen ? 'Menüyü kapat' : 'Menüyü aç'}
            onClick={() => setMenuPath(menuOpen ? null : pathname)}
            className="grid size-11 place-items-center rounded-lg hover:bg-sand-deep"
          >
            {menuOpen ? <X size={22} aria-hidden="true" /> : <Menu size={22} aria-hidden="true" />}
          </button>
        </div>
        {menuOpen && (
          <div
            id="mobil-menu"
            className="animate-in absolute inset-x-0 max-h-[calc(100dvh-4rem)] overflow-y-auto border-b border-line bg-sand px-3 pt-2 pb-6 shadow-popover"
          >
            <Navigation pathname={pathname} onNavigate={() => setMenuPath(null)} />
          </div>
        )}
      </div>

      <main id="icerik" className="min-w-0 px-4 py-7 sm:px-8 lg:px-10 lg:py-9">
        <div className="mx-auto max-w-[78rem]">
          {failed && (
            <ErrorState onRetry={retry}>
              <p className="font-semibold">API sunucusuna bağlanılamadı.</p>
              <p className="mt-1">
                Proje klasöründe{' '}
                <code className="rounded bg-surface px-1.5 py-0.5 font-mono text-[0.8125rem]">
                  uvicorn api.server:app --port 8000
                </code>{' '}
                komutunu çalıştırıp yeniden deneyin.
              </p>
            </ErrorState>
          )}
          {!failed && !overview && <PageSkeleton />}
          {overview && <OverviewProvider value={overview}>{children}</OverviewProvider>}
        </div>
      </main>
    </div>
  );
}
