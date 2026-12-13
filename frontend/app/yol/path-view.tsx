'use client';

import { useMemo } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { ArrowLeftRight, ArrowRight } from 'lucide-react';
import { Combobox } from '@/components/combobox';
import { Button, EmptyState, EntityMark, ErrorState, PageHeader, Panel, Skeleton } from '@/components/ui';
import { fieldLink, pathLink } from '@/lib/links';
import { academicOptions } from '@/lib/options';
import { useOverview } from '@/lib/overview';
import type { Academic, PathResult } from '@/lib/types';
import { useApi } from '@/lib/use-api';
import { PathChain } from './path-chain';

// Farklı uzunlukta yol veren örnek çiftler
const EXAMPLE_PAIRS = [
  ['AC_231', 'AC_054'],
  ['AC_1684', 'AC_1280'],
  ['AC_1412', 'AC_2209'],
];

function ExamplePairs() {
  const { academics } = useOverview();
  const pairs: { start: Academic; end: Academic }[] = [];
  for (const [startId, endId] of EXAMPLE_PAIRS) {
    const start = academics.find((academic) => academic.id === startId);
    const end = academics.find((academic) => academic.id === endId);
    if (start && end) pairs.push({ start, end });
  }

  return (
    <section className="max-w-3xl">
      <h2 className="text-[1.0625rem] font-semibold tracking-[-0.01em]">İki akademisyen seçin</h2>
      <p className="mt-1 text-ink-soft">
        İkisi de seçilince aralarındaki yol burada çizilir.
        {pairs.length > 0 && ' Aklınızda bir isim yoksa şu örneklerden birini açın:'}
      </p>
      {pairs.length > 0 && (
        <ul className="mt-4 divide-y divide-line border-y border-line">
          {pairs.map(({ start, end }) => (
            <li key={start.id}>
              <Link
                href={pathLink(start.id, end.id)}
                scroll={false}
                className="group grid grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] items-center gap-4 py-3.5"
              >
                <PersonText academic={start} />
                <ArrowRight
                  size={18}
                  aria-label="ile"
                  className="text-ink-soft transition-colors duration-150 group-hover:text-person"
                />
                <PersonText academic={end} />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function PersonText({ academic }: { academic: Academic }) {
  return (
    <span className="flex min-w-0 items-baseline gap-2.5">
      <EntityMark kind="person" />
      <span className="min-w-0">
        <span className="block font-semibold transition-colors duration-150 group-hover:text-person">
          {academic.full_name}
        </span>
        <span className="block text-sm text-ink-soft">{academic.university}</span>
      </span>
    </span>
  );
}

function PathSummary({ start, end, path }: { start: Academic; end: Academic; path: PathResult }) {
  const pathFields = path.steps.filter((step) => step.type === 'field');

  if (pathFields.length === 1) {
    const commonFields = start.fields.filter((field) => end.fields.includes(field));
    return (
      <>
        <h2 className="text-xl font-bold tracking-[-0.01em]">Ortak bir alanla doğrudan bağlılar</h2>
        <p className="mt-1 text-ink-soft">
          {start.full_name} ve {end.full_name} aynı alanda çalışıyor:{' '}
          <Link href={fieldLink(pathFields[0].id)} className="font-medium text-field-deep hover:underline">
            {pathFields[0].label}
          </Link>
          .
          {commonFields.length > 1 &&
            ` Toplam ${commonFields.length} ortak alanları var, çizimde biri gösteriliyor.`}
        </p>
      </>
    );
  }

  // Baştaki ve sondaki kişi aradakilere dahil değil
  const peopleBetween = path.steps.length - pathFields.length - 2;
  return (
    <>
      <h2 className="text-xl font-bold tracking-[-0.01em]">
        Aralarında {peopleBetween} akademisyen ve {pathFields.length} ortak alan var
      </h2>
      <p className="mt-1 text-ink-soft">
        {start.full_name} ile {end.full_name} aynı alanda çalışmıyor, ama aşağıdaki yol üzerinden
        birbirlerine bağlanıyorlar.
      </p>
    </>
  );
}

function PathSection({ start, end }: { start: Academic; end: Academic }) {
  const startId = encodeURIComponent(start.id);
  const endId = encodeURIComponent(end.id);
  const { data, failed, retry } = useApi<PathResult>(
    `/api/queries/shortest-path?start_id=${startId}&end_id=${endId}`
  );

  if (failed) return <ErrorState onRetry={retry} />;
  if (!data) {
    return (
      <div role="status">
        <span className="sr-only">Yol aranıyor</span>
        <Skeleton className="h-72 rounded-xl" />
      </div>
    );
  }
  if (!data.found) {
    return (
      <Panel>
        <EmptyState title="Aralarında bir yol yok">
          {start.full_name} ve {end.full_name} ağın birbirinden kopuk parçalarında. Ortak alanlar takip
          edilerek birinden diğerine ulaşılamıyor. Kişilerden birini değiştirip yeniden deneyin.
        </EmptyState>
      </Panel>
    );
  }
  return (
    <Panel className="animate-in">
      <div className="border-b border-line px-5 py-5 sm:px-7">
        <PathSummary start={start} end={end} path={data} />
      </div>
      <PathChain steps={data.steps} />
    </Panel>
  );
}

export function PathView() {
  const overview = useOverview();
  const router = useRouter();
  const searchParams = useSearchParams();
  const options = useMemo(() => academicOptions(overview), [overview]);

  // Adresteki kimlik veride yoksa o kutu boş sayılır
  const start = overview.academics.find((academic) => academic.id === searchParams.get('baslangic'));
  const end = overview.academics.find((academic) => academic.id === searchParams.get('bitis'));

  function changePeople(startId?: string, endId?: string) {
    const params = new URLSearchParams();
    if (startId) params.set('baslangic', startId);
    if (endId) params.set('bitis', endId);
    router.replace(`/yol?${params}`, { scroll: false });
  }

  return (
    <>
      <PageHeader
        title="Bağlantı yolu"
        description="İki akademisyen seçin, birinden diğerine hangi ortak alanlar ve hangi kişiler üzerinden ulaşıldığını görün."
      />

      <div className="grid items-end gap-3 md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)]">
        <div>
          <p className="mb-1.5 text-sm font-semibold">Başlangıç</p>
          <Combobox
            label="Başlangıç akademisyeni"
            placeholder="Akademisyen adı yazın"
            options={options}
            selectedLabel={start?.full_name}
            onSelect={(option) => changePeople(option.value, end?.id)}
          />
        </div>
        <Button
          variant="secondary"
          className="justify-self-start"
          disabled={!start && !end}
          onClick={() => changePeople(end?.id, start?.id)}
        >
          <ArrowLeftRight size={16} aria-hidden="true" />
          Yer değiştir
        </Button>
        <div>
          <p className="mb-1.5 text-sm font-semibold">Bitiş</p>
          <Combobox
            label="Bitiş akademisyeni"
            placeholder="Akademisyen adı yazın"
            options={options}
            selectedLabel={end?.full_name}
            onSelect={(option) => changePeople(start?.id, option.value)}
          />
        </div>
      </div>

      <div className="mt-8">
        {!start && !end && <ExamplePairs />}
        {start && !end && (
          <EmptyState title="Şimdi bitiş kişisini seçin">
            Başlangıç {start.full_name}. İkinci kişi seçilince yol kendiliğinden çizilir.
          </EmptyState>
        )}
        {!start && end && (
          <EmptyState title="Şimdi başlangıç kişisini seçin">
            Bitiş {end.full_name}. İkinci kişi seçilince yol kendiliğinden çizilir.
          </EmptyState>
        )}
        {start && end && start.id === end.id && (
          <EmptyState title="İki kutuda da aynı kişi var">
            Yol çizebilmek için başlangıç ya da bitişte {start.full_name} dışında birini seçin.
          </EmptyState>
        )}
        {start && end && start.id !== end.id && <PathSection start={start} end={end} />}
      </div>

      <section className="mt-8 max-w-3xl">
        <h2 className="font-semibold">Yol nasıl bulunuyor?</h2>
        <p className="mt-1 text-sm text-pretty text-ink-soft">
          Ağda her akademisyen kendi çalışma alanlarına bağlıdır. Arama, bu ağda genişlik öncelikli
          arama (BFS) ile yapılır: önce en yakın bağlantılara, sonra adım adım uzaklara bakılır. Bu
          yüzden bulunan yol en kısa yoldur, ama aynı uzunlukta başka yollar da olabilir.
        </p>
      </section>
    </>
  );
}
