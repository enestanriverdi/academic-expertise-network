'use client';

import { useMemo } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { ArrowLeft, Route, Waypoints } from 'lucide-react';
import { Combobox } from '@/components/combobox';
import {
  Bar,
  ButtonLink,
  EmptyState,
  EntityMark,
  ErrorState,
  FieldTag,
  PageHeader,
  Panel,
  SectionTitle,
  SkeletonRows,
} from '@/components/ui';
import { academicLink, fieldLink, networkLink, pathLink, universityLink } from '@/lib/links';
import { academicOptions } from '@/lib/options';
import { useOverview } from '@/lib/overview';
import { formatNumber, formatPercent } from '@/lib/text';
import type { Academic, SimilarAcademic } from '@/lib/types';
import { useApi } from '@/lib/use-api';

function BackLink() {
  return (
    <Link
      href="/akademisyenler"
      className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-ink-soft hover:text-person hover:underline"
    >
      <ArrowLeft size={16} aria-hidden="true" />
      Tüm akademisyenler
    </Link>
  );
}

function PickAcademic({ unknownId }: { unknownId: boolean }) {
  const overview = useOverview();
  const router = useRouter();
  const options = useMemo(() => academicOptions(overview), [overview]);
  return (
    <>
      <BackLink />
      <PageHeader
        title="Akademisyen profili"
        description="Bir akademisyenin çalışma alanlarını ve ona en çok benzeyen kişileri görün."
      />
      <Panel>
        <EmptyState title={unknownId ? 'Bu bağlantıdaki akademisyen bulunamadı' : 'Henüz kimse seçilmedi'}>
          <p>Profilini görmek istediğiniz kişinin adını yazın.</p>
          <div className="mt-4 text-left text-ink">
            <Combobox
              label="Akademisyen seç"
              placeholder="Akademisyen adı"
              options={options}
              onSelect={(option) => router.replace(academicLink(option.value), { scroll: false })}
            />
          </div>
        </EmptyState>
      </Panel>
    </>
  );
}

function SimilarRow({ person }: { person: SimilarAcademic }) {
  return (
    <li className="px-5 py-4">
      <div className="flex items-start justify-between gap-6">
        <div className="min-w-0">
          <Link href={academicLink(person.id)} className="font-semibold hover:text-person hover:underline">
            {person.full_name}
          </Link>
          <p className="text-sm text-ink-soft">{person.university}</p>
        </div>
        <div className="w-20 shrink-0 sm:w-32">
          <p className="mb-1 text-right text-sm font-semibold tabular-nums">
            <span className="sr-only">Benzerlik </span>
            {formatPercent(person.similarity)}
          </p>
          <Bar ratio={person.similarity} kind="person" />
        </div>
      </div>
      <div className="mt-2.5 flex flex-wrap gap-1.5">
        {person.shared_fields.map((field) => (
          <FieldTag key={field} field={field} />
        ))}
      </div>
    </li>
  );
}

function SimilarAcademics({ academicId }: { academicId: string }) {
  const { data, failed, retry } = useApi<{ results: SimilarAcademic[] }>(
    `/api/queries/similar-academics?academic_id=${encodeURIComponent(academicId)}&top_n=12`
  );
  return (
    <section>
      <SectionTitle note={data && data.results.length > 0 ? `en benzer ${data.results.length} kişi` : undefined}>
        Benzer akademisyenler
      </SectionTitle>
      <p className="mt-1 mb-4 max-w-[65ch] text-sm text-pretty text-ink-soft">
        Benzerlik, ortak alan sayısının iki kişinin toplam farklı alan sayısına oranıdır (Jaccard).
      </p>
      {failed && <ErrorState onRetry={retry} />}
      {!failed && !data && <SkeletonRows count={8} />}
      {data && (
        <Panel>
          {data.results.length === 0 ? (
            <EmptyState title="Benzer akademisyen yok">
              Bu kişinin alanlarında ağdaki başka hiçbir akademisyen çalışmıyor.
            </EmptyState>
          ) : (
            <ul className="divide-y divide-line">
              {data.results.map((person) => (
                <SimilarRow key={person.id} person={person} />
              ))}
            </ul>
          )}
        </Panel>
      )}
    </section>
  );
}

function FieldColleagues({ academic }: { academic: Academic }) {
  const overview = useOverview();

  const rows = useMemo(() => {
    const counts = academic.fields.map((field) => ({ field, total: 0, sameUniversity: 0 }));
    for (const other of overview.academics) {
      if (other.id === academic.id) continue;
      for (const row of counts) {
        if (!other.fields.includes(row.field)) continue;
        row.total += 1;
        if (other.university === academic.university) row.sameUniversity += 1;
      }
    }
    return counts;
  }, [overview, academic]);

  return (
    <section>
      <SectionTitle>Aynı alanda çalışanlar</SectionTitle>
      <p className="mt-1 mb-4 text-sm text-pretty text-ink-soft">
        Her alanda bu kişi dışında kaç akademisyen olduğu.
      </p>
      <ul className="divide-y divide-line border-y border-line">
        {rows.map((row) => (
          <li key={row.field} className="py-3 text-sm">
            <Link href={fieldLink(row.field)} className="group flex items-baseline gap-2.5 font-medium">
              <EntityMark kind="field" />
              <span className="group-hover:text-field-deep group-hover:underline">{row.field}</span>
            </Link>
            <p className="mt-0.5 pl-5 text-ink-soft">
              {row.total === 0 ? 'Başka akademisyen yok' : `${formatNumber(row.total)} akademisyen`}
              {row.sameUniversity > 0 && `, ${formatNumber(row.sameUniversity)} kişi aynı üniversiteden`}
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Profile({ academic }: { academic: Academic }) {
  return (
    <>
      <BackLink />
      <PageHeader
        title={academic.full_name}
        description={
          <>
            {academic.department},{' '}
            <Link
              href={universityLink(academic.university)}
              className="font-medium text-uni-deep underline decoration-line-strong underline-offset-4 hover:decoration-uni"
            >
              {academic.university}
            </Link>
          </>
        }
        actions={
          <>
            <ButtonLink href={networkLink(academic.university, academic.id)}>
              <Waypoints size={16} aria-hidden="true" />
              Ağda göster
            </ButtonLink>
            <ButtonLink href={pathLink(academic.id)} variant="secondary">
              <Route size={16} aria-hidden="true" />
              Bağlantı yolu bul
            </ButtonLink>
          </>
        }
      />
      <ul aria-label="Çalışma alanları" className="-mt-3 flex flex-wrap gap-2">
        {academic.fields.map((field) => (
          <li key={field}>
            <FieldTag field={field} highlighted />
          </li>
        ))}
      </ul>
      <div className="mt-10 grid items-start gap-x-12 gap-y-10 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <SimilarAcademics academicId={academic.id} />
        <FieldColleagues academic={academic} />
      </div>
    </>
  );
}

export function ProfileView() {
  const overview = useOverview();
  const id = useSearchParams().get('id');
  const academic = overview.academics.find((item) => item.id === id);

  if (!academic) return <PickAcademic unknownId={Boolean(id)} />;
  return <Profile academic={academic} />;
}
