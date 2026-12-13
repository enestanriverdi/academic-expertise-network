'use client';

import { useMemo, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { ArrowRight } from 'lucide-react';
import { Combobox, type ComboOption } from '@/components/combobox';
import { CommunityMap } from '@/components/community-map';
import { Bar, EntityMark, ErrorState, FieldTag, Panel, SectionTitle, Skeleton, SkeletonRows } from '@/components/ui';
import { academicLink, fieldLink, universityLink } from '@/lib/links';
import { academicOptions, fieldOptions, universityOptions } from '@/lib/options';
import { useOverview } from '@/lib/overview';
import { formatNumber } from '@/lib/text';
import type { Centrality, CommunitiesResult, RareField } from '@/lib/types';
import { useApi } from '@/lib/use-api';

const TASKS = [
  {
    href: '/danisman',
    title: 'Danışman bulun',
    text: 'İlgi alanlarınızı seçin, en uygun akademisyenleri görün.',
  },
  {
    href: '/yol',
    title: 'İki kişi arasındaki yolu görün',
    text: 'Ortak alanlardan geçen en kısa bağlantı.',
  },
  {
    href: '/universiteler',
    title: 'Üniversiteleri karşılaştırın',
    text: 'Güçlü alanlar ve benzer profildeki kurumlar.',
  },
];

function CommunityPanel() {
  const { data, failed, retry } = useApi<CommunitiesResult>('/api/bonus/communities');
  const [selectedId, setSelectedId] = useState<number | null>(null);

  if (failed) return <ErrorState onRetry={retry} />;
  if (!data) return <Skeleton className="h-full min-h-96 rounded-xl" />;

  const selected =
    data.communities.find((item) => item.community_id === selectedId) ?? data.communities[0];
  if (!selected) return null;

  return (
    <Panel className="flex h-full flex-col">
      <div className="px-5 pt-5">
        <SectionTitle note="Her nokta bir akademisyen">Benzer alanlarda çalışan topluluklar</SectionTitle>
      </div>
      <CommunityMap
        communities={data.communities}
        selectedId={selected.community_id}
        onSelect={setSelectedId}
        className="hidden min-h-0 w-full flex-1 px-3 py-2 sm:block"
      />
      {/* Telefonda yazılar okunsun diye dar ve uzun yerleşim */}
      <CommunityMap
        communities={data.communities}
        selectedId={selected.community_id}
        onSelect={setSelectedId}
        stretch={0.4}
        className="w-full px-3 py-2 sm:hidden"
      />
      <div className="border-t border-line px-5 py-4" aria-live="polite">
        <p className="text-sm">
          <strong className="font-semibold">{formatNumber(selected.size)} akademisyen</strong>
          <span className="text-ink-soft">, {selected.university_count} üniversiteden. En çok çalışılanlar:</span>
        </p>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {selected.top_fields.map((field) => (
            <FieldTag key={field} field={field} highlighted />
          ))}
        </div>
      </div>
    </Panel>
  );
}

function TopFields({ data }: { data: Centrality | null }) {
  const highest = data?.top_fields[0]?.degree ?? 1;
  return (
    <section>
      <SectionTitle note="akademisyen sayısı">En çok çalışılan alanlar</SectionTitle>
      <div className="mt-4">
        {!data && <SkeletonRows count={8} />}
        {data && (
          <ol className="space-y-1">
            {data.top_fields.map((item) => (
              <li key={item.field}>
                <Link
                  href={fieldLink(item.field)}
                  className="group block rounded-lg py-1.5 transition-colors duration-150"
                >
                  <span className="mb-1 flex items-baseline justify-between gap-4 text-sm">
                    <span className="truncate font-medium group-hover:text-field-deep group-hover:underline">
                      {item.field}
                    </span>
                    <span className="font-semibold tabular-nums">{formatNumber(item.degree)}</span>
                  </span>
                  <Bar ratio={item.degree / highest} kind="field" />
                </Link>
              </li>
            ))}
          </ol>
        )}
      </div>
    </section>
  );
}

function TopAcademics({ data }: { data: Centrality | null }) {
  return (
    <section>
      <SectionTitle>En çok alanda çalışanlar</SectionTitle>
      <div className="mt-4">
        {!data && <SkeletonRows count={8} />}
        {data && (
          <ul className="divide-y divide-line border-y border-line">
            {data.top_academics.map((academic) => (
              <li key={academic.id}>
                <Link
                  href={academicLink(academic.id)}
                  className="group flex items-baseline gap-2.5 py-2.5 text-sm"
                >
                  <EntityMark kind="person" />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-medium group-hover:text-person group-hover:underline">
                      {academic.full_name}
                    </span>
                    <span className="block truncate text-[0.8125rem] text-ink-soft">{academic.university}</span>
                  </span>
                  <span className="shrink-0 font-semibold">{academic.degree} alan</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}

// Derece merkeziliği sorgusunun iki listesi: alanlar ve akademisyenler
function CentralitySections() {
  const { data, failed, retry } = useApi<Centrality>('/api/queries/centrality?top_n=8');
  if (failed) return <ErrorState onRetry={retry} />;
  return (
    <>
      <TopFields data={data} />
      <TopAcademics data={data} />
    </>
  );
}

function RareFields() {
  const { data, failed, retry } = useApi<{ results: RareField[] }>('/api/queries/rare-fields?max_count=1');
  return (
    <section>
      <SectionTitle note={data ? `${data.results.length} alan` : undefined}>
        Tek üniversitede çalışılan alanlar
      </SectionTitle>
      <div className="mt-4">
        {failed && <ErrorState onRetry={retry} />}
        {!failed && !data && <SkeletonRows count={8} />}
        {data && (
          <ul className="divide-y divide-line border-y border-line">
            {data.results.slice(0, 8).map(([field, , universities]) => (
              <li key={field}>
                <Link
                  href={fieldLink(field)}
                  className="group flex items-baseline gap-2.5 py-2.5 text-sm"
                >
                  <EntityMark kind="field" />
                  <span className="min-w-0">
                    <span className="block truncate font-medium group-hover:text-field-deep group-hover:underline">
                      {field}
                    </span>
                    <span className="block truncate text-[0.8125rem] text-ink-soft">{universities[0]?.[0]}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}

export default function HomePage() {
  const overview = useOverview();
  const router = useRouter();

  const options = useMemo(
    () => [...fieldOptions(overview), ...universityOptions(overview), ...academicOptions(overview)],
    [overview]
  );

  function openResult(option: ComboOption) {
    if (option.kind === 'person') router.push(academicLink(option.value));
    else if (option.kind === 'field') router.push(fieldLink(option.value));
    else router.push(universityLink(option.value));
  }

  return (
    <>
      <div className="grid gap-x-12 gap-y-8 xl:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <div className="flex flex-col xl:py-4">
          <h1 className="text-[2.25rem] leading-[1.1] font-bold tracking-[-0.03em] sm:text-[2.75rem]">
            Bilgisayar mühendisliğinde kim ne çalışıyor?
          </h1>
          <p className="mt-4 max-w-lg text-base text-pretty text-ink-soft">
            {overview.stats.universities} üniversiteden {formatNumber(overview.stats.academics)} akademisyeni{' '}
            {overview.stats.fields} çalışma alanındaki ortaklıklarıyla birbirine bağlıyoruz. Aramaya bir isim,
            alan ya da üniversiteyle başlayın.
          </p>
          <div className="mt-6">
            <Combobox
              large
              label="Akademisyen, alan veya üniversite ara"
              placeholder="Akademisyen, alan veya üniversite"
              options={options}
              onSelect={openResult}
            />
          </div>
          <ul className="mt-8 divide-y divide-line border-y border-line xl:mt-auto">
            {TASKS.map((task) => (
              <li key={task.href}>
                <Link href={task.href} className="group flex items-center justify-between gap-4 py-4">
                  <span>
                    <span className="block font-semibold transition-colors duration-150 group-hover:text-person">
                      {task.title}
                    </span>
                    <span className="block text-sm text-ink-soft">{task.text}</span>
                  </span>
                  <ArrowRight
                    size={18}
                    aria-hidden="true"
                    className="shrink-0 text-ink-soft transition-transform duration-200 ease-out group-hover:translate-x-1 group-hover:text-person"
                  />
                </Link>
              </li>
            ))}
          </ul>
        </div>
        <CommunityPanel />
      </div>

      <div className="mt-14 grid grid-cols-1 gap-x-10 gap-y-10 md:grid-cols-2 xl:grid-cols-3">
        <CentralitySections />
        <RareFields />
      </div>
    </>
  );
}
