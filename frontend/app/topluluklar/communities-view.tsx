'use client';

import { useRef } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { CommunityMap } from '@/components/community-map';
import {
  EmptyState,
  EntityMark,
  ErrorState,
  FieldTag,
  PageHeader,
  Panel,
  SectionTitle,
  Skeleton,
} from '@/components/ui';
import { universityLink } from '@/lib/links';
import { formatNumber, formatPercent } from '@/lib/text';
import type { CommunitiesResult, Community } from '@/lib/types';
import { useApi } from '@/lib/use-api';
import { NetworkParts } from './network-parts';

// Her üniversiteden tek kişi varsa öne çıkan bir üniversite yoktur
function hasTopUniversity(community: Community): boolean {
  return community.university_count < community.size;
}

function CommunityDetail({ community }: { community: Community }) {
  const topCount = Math.round(community.top_university_ratio * community.size);
  return (
    <div className="p-5" aria-live="polite">
      <h2 className="text-[1.0625rem] font-semibold tracking-[-0.01em]">{community.top_fields[0]}</h2>
      <p className="mt-1 text-sm text-ink-soft">Adını, içinde en çok çalışılan alandan alıyor.</p>

      <dl className="mt-5 divide-y divide-line border-y border-line text-sm">
        <div className="flex items-center justify-between gap-4 py-3">
          <dt className="flex items-center gap-2.5 text-ink-soft">
            <EntityMark kind="person" />
            Akademisyen
          </dt>
          <dd className="font-semibold tabular-nums">{formatNumber(community.size)}</dd>
        </div>
        <div className="flex items-center justify-between gap-4 py-3">
          <dt className="flex items-center gap-2.5 text-ink-soft">
            <EntityMark kind="uni" />
            Üniversite
          </dt>
          <dd className="font-semibold tabular-nums">{community.university_count}</dd>
        </div>
        <div className="py-3">
          <dt className="text-ink-soft">Öne çıkan üniversite</dt>
          <dd className="mt-1">
            {hasTopUniversity(community) ? (
              <>
                <Link
                  href={universityLink(community.top_university)}
                  className="font-semibold text-uni-deep hover:underline"
                >
                  {community.top_university}
                </Link>
                <span className="block text-ink-soft">
                  {topCount} akademisyenle en yüksek sayı, topluluğa oranı{' '}
                  {formatPercent(community.top_university_ratio)}. Aynı sayıda başka üniversite de olabilir.
                </span>
              </>
            ) : (
              'Yok, her üniversiteden bir kişi var'
            )}
          </dd>
        </div>
      </dl>

      <h3 className="mt-5 text-sm font-semibold">En çok çalışılan alanlar</h3>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {community.top_fields.map((field) => (
          <FieldTag key={field} field={field} highlighted />
        ))}
      </div>
    </div>
  );
}

function CommunityTable({
  communities,
  selectedId,
  onSelect,
}: {
  communities: Community[];
  selectedId: number;
  onSelect: (id: number) => void;
}) {
  return (
    <Panel className="mt-4 overflow-x-auto">
      <table className="w-full min-w-[52rem] text-left text-sm">
        <thead className="border-b border-line text-[0.8125rem] text-ink-soft">
          <tr>
            <th scope="col" className="px-5 py-3 font-medium">Topluluk</th>
            <th scope="col" className="px-3 py-3 text-right font-medium">Akademisyen</th>
            <th scope="col" className="px-3 py-3 text-right font-medium">Üniversite</th>
            <th scope="col" className="px-3 py-3 pl-8 font-medium">Öne çıkan üniversite</th>
            <th scope="col" className="px-5 py-3 font-medium">Üniversiteler arası</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {communities.map((community) => {
            const selected = community.community_id === selectedId;
            return (
              <tr
                key={community.community_id}
                onClick={() => onSelect(community.community_id)}
                className={`cursor-pointer transition-colors duration-150 ${
                  selected ? 'bg-person-soft' : 'hover:bg-page'
                }`}
              >
                <th scope="row" className="px-5 py-3 font-medium">
                  <button type="button" aria-pressed={selected} className="text-left">
                    {community.top_fields[0]}
                  </button>
                </th>
                <td className="px-3 py-3 text-right tabular-nums">{formatNumber(community.size)}</td>
                <td className="px-3 py-3 text-right tabular-nums">{community.university_count}</td>
                <td className="px-3 py-3 pl-8">
                  {hasTopUniversity(community) ? (
                    <>
                      {community.top_university}
                      <span className="text-ink-soft tabular-nums">
                        {' '}
                        ({formatPercent(community.top_university_ratio)})
                      </span>
                    </>
                  ) : (
                    <span className="text-ink-soft">Her üniversiteden bir kişi</span>
                  )}
                </td>
                <td className="px-5 py-3">{community.crosses_universities ? 'Evet' : 'Hayır'}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </Panel>
  );
}

function Communities({ data }: { data: CommunitiesResult }) {
  const router = useRouter();
  const param = useSearchParams().get('topluluk');
  const mapRef = useRef<HTMLDivElement>(null);

  const selected =
    data.communities.find((item) => String(item.community_id) === param) ?? data.communities[0];
  if (!selected) {
    return (
      <EmptyState title="Topluluk bulunamadı">
        Veri setinde en az 3 kişilik bir grup oluşmadı. Tek tek kişileri görmek için akademisyen dizinine bakın.
      </EmptyState>
    );
  }

  function select(id: number) {
    router.replace(`/topluluklar?topluluk=${id}`, { scroll: false });
  }

  function selectFromTable(id: number) {
    select(id);
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    mapRef.current?.scrollIntoView({ block: 'nearest', behavior: reduceMotion ? 'auto' : 'smooth' });
  }

  const mapProps = {
    communities: data.communities,
    selectedId: selected.community_id,
    onSelect: select,
  };

  return (
    <>
      <p className="mb-5 max-w-3xl text-[1.0625rem] font-semibold text-pretty">
        {data.summary.total} topluluktan {data.summary.cross_count} tanesi birden fazla üniversiteye yayılıyor.
        Bir toplulukta ortalama {formatNumber(data.summary.avg_university_count)} üniversiteden akademisyen var.
      </p>

      <div ref={mapRef} className="scroll-mt-20 lg:scroll-mt-6">
        <Panel className="lg:grid lg:grid-cols-[minmax(0,1fr)_20rem]">
          <div className="p-2 sm:p-4">
            {/* Dar ekranda yazılar küçülmesin diye harita enine değil boyuna yayılır */}
            <CommunityMap {...mapProps} stretch={0.4} className="w-full sm:hidden" />
            <CommunityMap {...mapProps} stretch={1.45} className="hidden w-full sm:block lg:h-[33rem]" />
            <p className="mt-3 px-2 pb-2 text-[0.8125rem] text-ink-soft sm:p-0">
              Her nokta bir akademisyen. Ayrıntı için bir topluluk seçin.
            </p>
          </div>
          <div className="border-t border-line lg:border-t-0 lg:border-l">
            <CommunityDetail community={selected} />
          </div>
        </Panel>
      </div>

      <section className="mt-12">
        <SectionTitle note="En az 3 kişilik olanlar, satır seçince haritada işaretlenir">Tüm topluluklar</SectionTitle>
        <CommunityTable
          communities={data.communities}
          selectedId={selected.community_id}
          onSelect={selectFromTable}
        />
      </section>
    </>
  );
}

export function CommunitiesView() {
  const { data, failed, retry } = useApi<CommunitiesResult>('/api/bonus/communities?min_size=3');

  return (
    <>
      <PageHeader
        title="Topluluklar"
        description="Ortak alanı olan akademisyenler birbirine bağlıdır, ortak alanların oranı arttıkça bağ güçlenir. Louvain yöntemi bu ağda kendi arasında sıkı bağlı grupları bulur."
      />
      {failed && <ErrorState onRetry={retry} />}
      {!failed && !data && (
        <div role="status">
          <span className="sr-only">Topluluklar hesaplanıyor</span>
          <Skeleton className="h-6 w-[32rem] max-w-full" />
          <Skeleton className="mt-5 h-[36rem] rounded-xl" />
        </div>
      )}
      {data && <Communities data={data} />}
      <NetworkParts />
    </>
  );
}
