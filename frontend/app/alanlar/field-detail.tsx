'use client';

import { useState } from 'react';
import Link from 'next/link';
import { GraduationCap } from 'lucide-react';
import {
  Bar,
  Button,
  ButtonLink,
  EmptyState,
  EntityMark,
  ErrorState,
  SectionTitle,
  SkeletonRows,
} from '@/components/ui';
import { academicLink, advisorLink, universityLink } from '@/lib/links';
import { compareNames, formatNumber } from '@/lib/text';
import type { Academic, BasicQueryResult } from '@/lib/types';
import { useApi } from '@/lib/use-api';

const FIRST_ACADEMICS = 20;
const TOP_UNIVERSITIES = 8;

interface UniversityCount {
  name: string;
  count: number;
}

function countUniversities(academics: Academic[]): UniversityCount[] {
  const counts = new Map<string, number>();
  for (const academic of academics) {
    counts.set(academic.university, (counts.get(academic.university) ?? 0) + 1);
  }
  const result: UniversityCount[] = [];
  for (const [name, count] of counts) result.push({ name, count });
  return result.sort((a, b) => b.count - a.count || compareNames(a.name, b.name));
}

function Universities({ universities }: { universities: UniversityCount[] }) {
  const top = universities.slice(0, TOP_UNIVERSITIES);
  return (
    <section className="mt-8">
      <SectionTitle
        note={universities.length > top.length ? `En çok akademisyeni olan ${top.length} üniversite` : undefined}
      >
        Üniversitelere dağılım
      </SectionTitle>
      <ol className="mt-3 grid gap-x-8 gap-y-1 sm:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2">
        {top.map((item) => (
          <li key={item.name}>
            <Link href={universityLink(item.name)} className="group block rounded-lg py-1.5">
              <span className="mb-1 flex items-baseline justify-between gap-4 text-sm">
                <span className="truncate font-medium group-hover:text-uni group-hover:underline">
                  {item.name}
                </span>
                <span className="font-semibold tabular-nums">{item.count}</span>
              </span>
              <Bar ratio={item.count / top[0].count} kind="uni" />
            </Link>
          </li>
        ))}
      </ol>
    </section>
  );
}

function Academics({ academics }: { academics: Academic[] }) {
  const [showAll, setShowAll] = useState(false);
  const visible = showAll ? academics : academics.slice(0, FIRST_ACADEMICS);
  return (
    <section className="mt-9">
      <SectionTitle
        note={visible.length < academics.length ? `${academics.length} kişiden ilk ${visible.length}` : undefined}
      >
        Bu alanda çalışan akademisyenler
      </SectionTitle>
      <ul className="mt-3 grid gap-x-8 border-t border-line sm:grid-cols-2 lg:grid-cols-1 xl:grid-cols-2">
        {visible.map((academic) => (
          <li key={academic.id} className="min-w-0 border-b border-line">
            <Link href={academicLink(academic.id)} className="group flex items-baseline gap-2.5 py-2.5 text-sm">
              <EntityMark kind="person" />
              <span className="min-w-0">
                <span className="block font-medium group-hover:text-person group-hover:underline">
                  {academic.full_name}
                </span>
                <span className="block text-[0.8125rem] text-ink-soft">{academic.university}</span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
      {academics.length > FIRST_ACADEMICS && (
        <Button variant="secondary" className="mt-5" onClick={() => setShowAll(!showAll)}>
          {showAll ? 'Daha az göster' : `Tümünü göster (${academics.length})`}
        </Button>
      )}
    </section>
  );
}

export function FieldDetail({ field }: { field: string }) {
  const { data, failed, retry } = useApi<BasicQueryResult>(
    `/api/queries/basic?mode=field&value=${encodeURIComponent(field)}`
  );
  const academics = [...(data?.results ?? [])].sort((a, b) => compareNames(a.full_name, b.full_name));
  const universities = countUniversities(academics);

  return (
    <article>
      <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-4 border-b border-line pb-6">
        <div className="min-w-0 flex-1 basis-72">
          <h2 className="flex items-baseline gap-3 text-2xl leading-tight font-bold tracking-[-0.02em]">
            <EntityMark kind="field" size={14} />
            <span className="min-w-0">{field}</span>
          </h2>
          <p className="mt-2 min-h-6 text-ink-soft">
            {data && `${formatNumber(academics.length)} akademisyen, ${universities.length} üniversite`}
          </p>
        </div>
        <ButtonLink href={advisorLink(field)}>
          <GraduationCap size={16} aria-hidden="true" />
          Bu alanda danışman bul
        </ButtonLink>
      </div>
      {failed && (
        <div className="mt-6">
          <ErrorState onRetry={retry} />
        </div>
      )}
      {!failed && !data && (
        <div className="mt-6">
          <SkeletonRows count={10} />
        </div>
      )}
      {data && academics.length === 0 && (
        <EmptyState title="Bu alanda akademisyen bulunamadı">Listeden başka bir alan seçin.</EmptyState>
      )}
      {academics.length > 0 && (
        <>
          <Universities universities={universities} />
          <Academics academics={academics} />
        </>
      )}
    </article>
  );
}
