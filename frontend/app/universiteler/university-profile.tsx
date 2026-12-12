'use client';

import { useState } from 'react';
import Link from 'next/link';
import { ChevronDown, Users, Waypoints } from 'lucide-react';
import {
  Bar,
  Button,
  ButtonLink,
  EmptyState,
  EntityMark,
  ErrorState,
  FieldTag,
  SectionTitle,
  SkeletonRows,
} from '@/components/ui';
import { academicLink, directoryLink, fieldLink, networkLink, universityLink } from '@/lib/links';
import { useOverview } from '@/lib/overview';
import { compareNames, formatPercent } from '@/lib/text';
import type { BasicQueryResult, FieldCount, SimilarUniversity } from '@/lib/types';
import { useApi } from '@/lib/use-api';

const FIRST_ACADEMICS = 18;

function TopFields({ university }: { university: string }) {
  const { data, failed, retry } = useApi<{ results: FieldCount[] }>(
    `/api/queries/university-top-fields?university=${encodeURIComponent(university)}&top_n=10`
  );
  const highest = data?.results[0]?.count ?? 1;
  return (
    <section>
      <SectionTitle note="akademisyen sayısı">Öne çıkan alanlar</SectionTitle>
      <p className="mt-1 text-sm text-ink-soft">Bu üniversitede en çok akademisyenin çalıştığı alanlar.</p>
      <div className="mt-4">
        {failed && <ErrorState onRetry={retry} />}
        {!failed && !data && <SkeletonRows count={10} />}
        {data?.results.length === 0 && (
          <EmptyState title="Alan bilgisi yok">Başka bir üniversite seçin.</EmptyState>
        )}
        {data && (
          <ol className="space-y-2">
            {data.results.map((item) => (
              <li key={item.field}>
                <Link href={fieldLink(item.field)} className="group block rounded-lg py-1.5">
                  <span className="mb-1 flex items-baseline justify-between gap-4 text-sm">
                    <span className="min-w-0 font-medium group-hover:text-field-deep group-hover:underline">
                      {item.field}
                    </span>
                    <span className="font-semibold tabular-nums">{item.count}</span>
                  </span>
                  <Bar ratio={item.count / highest} kind="field" />
                </Link>
              </li>
            ))}
          </ol>
        )}
      </div>
    </section>
  );
}

function SimilarUniversities({ university }: { university: string }) {
  const { data, failed, retry } = useApi<{ results: SimilarUniversity[] }>(
    `/api/queries/similar-universities?university=${encodeURIComponent(university)}&top_n=8`
  );
  return (
    <section>
      <SectionTitle note="benzerlik">Benzer profildeki üniversiteler</SectionTitle>
      <p className="mt-1 text-sm text-ink-soft">
        Akademisyenlerin alanlara dağılımı birbirine ne kadar yakınsa benzerlik o kadar yüksek.
      </p>
      <div className="mt-4">
        {failed && <ErrorState onRetry={retry} />}
        {!failed && !data && <SkeletonRows count={10} />}
        {data?.results.length === 0 && (
          <EmptyState title="Benzer üniversite yok">
            Bu üniversitenin başka bir üniversiteyle ortak alanı bulunmuyor.
          </EmptyState>
        )}
        {data && (
          <ol className="space-y-2.5">
            {data.results.map((item) => (
              <li key={item.university}>
                <Link href={universityLink(item.university)} className="group block rounded-lg pt-1.5">
                  <span className="mb-1 flex items-baseline justify-between gap-4 text-sm">
                    <span className="min-w-0 font-medium group-hover:text-uni group-hover:underline">
                      {item.university}
                    </span>
                    <span className="font-semibold tabular-nums">{formatPercent(item.similarity)}</span>
                  </span>
                  <Bar ratio={item.similarity} kind="uni" />
                </Link>
                <details className="group/fields">
                  <summary className="flex w-fit cursor-pointer list-none items-center gap-1 rounded-md py-1 text-[0.8125rem] text-ink-soft hover:text-ink [&::-webkit-details-marker]:hidden">
                    {item.shared_fields.length} ortak alan
                    <ChevronDown
                      size={14}
                      aria-hidden="true"
                      className="transition-transform duration-200 ease-out group-open/fields:rotate-180"
                    />
                  </summary>
                  <div className="animate-in flex flex-wrap gap-1.5 pt-1 pb-3">
                    {item.shared_fields.map((field) => (
                      <FieldTag key={field} field={field} />
                    ))}
                  </div>
                </details>
              </li>
            ))}
          </ol>
        )}
      </div>
    </section>
  );
}

function UniversityAcademics({ university }: { university: string }) {
  const [showAll, setShowAll] = useState(false);
  const { data, failed, retry } = useApi<BasicQueryResult>(
    `/api/queries/basic?mode=university&value=${encodeURIComponent(university)}`
  );
  const academics = [...(data?.results ?? [])].sort((a, b) => compareNames(a.full_name, b.full_name));
  const visible = showAll ? academics : academics.slice(0, FIRST_ACADEMICS);
  return (
    <section className="mt-12">
      <SectionTitle
        note={visible.length < academics.length ? `${academics.length} kişiden ilk ${visible.length}` : undefined}
      >
        Akademisyenler
      </SectionTitle>
      <div className="mt-3">
        {failed && <ErrorState onRetry={retry} />}
        {!failed && !data && <SkeletonRows />}
        {data && academics.length === 0 && (
          <EmptyState title="Akademisyen bulunamadı">Başka bir üniversite seçin.</EmptyState>
        )}
        {academics.length > 0 && (
          <ul className="grid gap-x-8 border-t border-line sm:grid-cols-2 xl:grid-cols-3">
            {visible.map((academic) => (
              <li key={academic.id} className="min-w-0 border-b border-line">
                <Link
                  href={academicLink(academic.id)}
                  className="group flex items-baseline justify-between gap-3 py-2.5 text-sm"
                >
                  <span className="flex min-w-0 items-baseline gap-2.5 font-medium group-hover:text-person group-hover:underline">
                    <EntityMark kind="person" />
                    {academic.full_name}
                  </span>
                  <span className="shrink-0 text-[0.8125rem] text-ink-soft tabular-nums">
                    {academic.fields.length} alan
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
        {academics.length > FIRST_ACADEMICS && (
          <Button variant="secondary" className="mt-5" onClick={() => setShowAll(!showAll)}>
            {showAll ? 'Daha az göster' : `Tümünü göster (${academics.length})`}
          </Button>
        )}
      </div>
    </section>
  );
}

export function UniversityProfile({ university }: { university: string }) {
  const overview = useOverview();
  let academicCount = 0;
  const fields = new Set<string>();
  for (const academic of overview.academics) {
    if (academic.university !== university) continue;
    academicCount += 1;
    for (const field of academic.fields) fields.add(field);
  }

  return (
    <article className="mt-8">
      <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-4 border-b border-line pb-6">
        <div className="min-w-0">
          <h2 className="flex items-baseline gap-3 text-2xl leading-tight font-bold tracking-[-0.02em]">
            <EntityMark kind="uni" size={16} />
            <span className="min-w-0">{university}</span>
          </h2>
          <p className="mt-2 text-ink-soft">
            Veri setinde {academicCount} akademisyen, {fields.size} farklı çalışma alanı
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <ButtonLink href={networkLink(university)}>
            <Waypoints size={16} aria-hidden="true" />
            Ağ haritasında gör
          </ButtonLink>
          <ButtonLink href={directoryLink(university)} variant="secondary">
            <Users size={16} aria-hidden="true" />
            Dizinde listele
          </ButtonLink>
        </div>
      </div>
      <div className="mt-8 grid gap-x-12 gap-y-10 lg:grid-cols-2">
        <TopFields university={university} />
        <SimilarUniversities university={university} />
      </div>
      <UniversityAcademics university={university} />
    </article>
  );
}
