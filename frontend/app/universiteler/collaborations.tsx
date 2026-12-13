'use client';

import Link from 'next/link';
import { EmptyState, EntityMark, ErrorState, FieldTag, SectionTitle, SkeletonRows } from '@/components/ui';
import { academicLink } from '@/lib/links';
import { formatPercent } from '@/lib/text';
import type { Collaboration } from '@/lib/types';
import { useApi } from '@/lib/use-api';

function Person({ academic }: { academic: Collaboration[0] }) {
  return (
    <Link href={academicLink(academic.id)} className="group flex min-w-0 items-baseline gap-2.5 text-sm">
      <EntityMark kind="person" />
      <span className="min-w-0">
        {/* Bu sorgu full_name döndürmüyor, unvan ve ad ayrı geliyor */}
        <span className="block font-medium group-hover:text-person group-hover:underline">
          {`${academic.title} ${academic.name}`.trim()}
        </span>
        <span className="block text-[0.8125rem] text-ink-soft">{academic.university}</span>
      </span>
    </Link>
  );
}

export function Collaborations() {
  const { data, failed, retry } = useApi<{ results: Collaboration[] }>('/api/queries/collaborations?top_n=6');
  return (
    <section className="mt-16 border-t border-line-strong pt-8">
      <SectionTitle note="Tüm ağ, yukarıdaki seçimden bağımsız">
        Üniversiteler arası olası iş birlikleri
      </SectionTitle>
      <p className="mt-1 max-w-3xl text-sm text-pretty text-ink-soft">
        Farklı üniversitelerde çalışan ve alanları birbirine en çok benzeyen akademisyen çiftleri. Benzerlik,
        ortak alan sayısının iki kişinin toplam farklı alan sayısına oranıdır. Eşit benzerlikte çok
        sayıda çift olduğu için aynı kişi art arda görünebilir.
      </p>
      <div className="mt-5">
        {failed && <ErrorState onRetry={retry} />}
        {!failed && !data && <SkeletonRows count={6} />}
        {data?.results.length === 0 && (
          <EmptyState title="Önerilecek çift yok">
            Farklı üniversitelerde ortak alanı olan akademisyen bulunamadı.
          </EmptyState>
        )}
        {data && data.results.length > 0 && (
          <ul className="divide-y divide-line border-y border-line">
            {data.results.map(([first, second, similarity, sharedFields]) => (
              <li
                key={`${first.id}-${second.id}`}
                className="grid gap-x-6 gap-y-2 py-3 sm:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_minmax(0,1.3fr)_6.5rem] lg:items-center"
              >
                <Person academic={first} />
                <Person academic={second} />
                <div className="flex flex-wrap gap-1.5">
                  {sharedFields.map((field) => (
                    <FieldTag key={field} field={field} />
                  ))}
                </div>
                <p className="text-sm tabular-nums lg:text-right">
                  <strong className="font-semibold">{formatPercent(similarity)}</strong>{' '}
                  <span className="text-[0.8125rem] text-ink-soft">benzer</span>
                </p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
