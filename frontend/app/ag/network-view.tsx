'use client';

import { useMemo, useRef, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { Combobox } from '@/components/combobox';
import {
  EmptyState,
  EntityMark,
  ErrorState,
  PageHeader,
  Panel,
  SectionTitle,
  Segmented,
  Skeleton,
} from '@/components/ui';
import { countDegrees } from '@/lib/force-layout';
import { networkLink } from '@/lib/links';
import { academicOptions, defaultUniversity, universityOptions } from '@/lib/options';
import { useOverview } from '@/lib/overview';
import type { Academic, NetworkData, Overview } from '@/lib/types';
import { useApi } from '@/lib/use-api';
import { AcademicInspector, NetworkSummary } from './inspector';
import { NetworkMap } from './network-map';

type Level = '0' | '0.25' | '0.5';

const LEVELS: { value: Level; label: string }[] = [
  { value: '0', label: 'Tümü' },
  { value: '0.25', label: '%25+' },
  { value: '0.5', label: '%50+' },
];

const GRID_CLASS = 'grid gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]';
const MAP_HEIGHT = 'h-[30rem] sm:h-[36rem] xl:h-[42rem]';

function chooseUniversity(overview: Overview, requested: string | null, person?: Academic): string {
  if (requested && overview.universities.includes(requested)) return requested;
  if (person) return person.university;
  return defaultUniversity(overview);
}

function IsolatedList({
  academics,
  selectedId,
  onSelect,
}: {
  academics: Academic[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  return (
    <section className="mt-10">
      <SectionTitle note={`${academics.length} akademisyen`}>Bu üniversitede ortak alanı olmayanlar</SectionTitle>
      <p className="mt-1 text-sm text-ink-soft">
        Çalıştıkları alanlarda üniversitelerinden başka kimse olmadığı için haritada yer almıyorlar.
      </p>
      <ul className="mt-3 grid gap-x-6 border-t border-line pt-2 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-4">
        {academics.map((academic) => {
          const selected = academic.id === selectedId;
          return (
            <li key={academic.id}>
              <button
                type="button"
                aria-pressed={selected}
                onClick={() => onSelect(academic.id)}
                className={`flex min-h-10 w-full items-center gap-2.5 rounded-lg px-3 py-1.5 text-left text-sm transition-colors duration-150 ${
                  selected ? 'bg-person-soft font-semibold text-person-deep' : 'hover:bg-sand'
                }`}
              >
                <EntityMark kind="person" />
                {academic.full_name}
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function NetworkContent({
  data,
  level,
  selectedId,
  onSelect,
}: {
  data: NetworkData;
  level: Level;
  selectedId: string | null;
  onSelect: (id: string | null) => void;
}) {
  const totals = useMemo(() => countDegrees(data.edges), [data]);
  const connected = useMemo(() => data.nodes.filter((node) => totals.has(node.id)), [data, totals]);
  const edges = useMemo(
    () => data.edges.filter((edge) => edge.weight >= Number(level)),
    [data, level]
  );
  const isolated = data.nodes.filter((node) => !totals.has(node.id));
  const selected = data.nodes.find((node) => node.id === selectedId);
  const inspectorRef = useRef<HTMLDivElement>(null);

  // Alttaki listeden seçilince ayrıntı yukarıda açılır, ekran oraya kaydırılır
  function selectIsolated(id: string) {
    onSelect(id);
    inspectorRef.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }

  return (
    <>
      <div className={GRID_CLASS}>
        <Panel className={`overflow-hidden ${MAP_HEIGHT}`}>
          {connected.length === 0 ? (
            <EmptyState title="Bu üniversitede ortak alan yok">
              Aynı alanda çalışan iki akademisyen bulunamadı. Yukarıdan başka bir üniversite seçin.
            </EmptyState>
          ) : (
            <NetworkMap
              academics={connected}
              allEdges={data.edges}
              edges={edges}
              selectedId={selectedId}
              onSelect={onSelect}
            />
          )}
        </Panel>
        <div ref={inspectorRef} className="min-w-0 scroll-mt-20 lg:scroll-mt-6">
          <Panel className="overflow-hidden xl:h-[42rem]">
            {selected ? (
              <AcademicInspector
                key={selected.id}
                academic={selected}
                academics={data.nodes}
                edges={edges}
                totalCount={totals.get(selected.id) ?? 0}
                onSelect={onSelect}
              />
            ) : (
              <NetworkSummary
                academics={data.nodes}
                edges={edges}
                isolatedCount={isolated.length}
                onSelect={onSelect}
              />
            )}
          </Panel>
        </div>
      </div>
      {isolated.length > 0 && (
        <IsolatedList academics={isolated} selectedId={selectedId} onSelect={selectIsolated} />
      )}
    </>
  );
}

export function NetworkView() {
  const overview = useOverview();
  const router = useRouter();
  const params = useSearchParams();
  const [level, setLevel] = useState<Level>('0');

  const requestedPerson = overview.academics.find((academic) => academic.id === params.get('kisi'));
  const university = chooseUniversity(overview, params.get('universite'), requestedPerson);
  const person = requestedPerson?.university === university ? requestedPerson : undefined;

  const { data, failed, retry } = useApi<NetworkData>(
    university ? `/api/network?university=${encodeURIComponent(university)}&limit=100` : null
  );

  const universities = useMemo(() => universityOptions(overview), [overview]);
  const people = useMemo(
    () =>
      academicOptions(overview)
        .filter((option) => option.hint === university)
        .map((option) => ({ ...option, hint: undefined })),
    [overview, university]
  );

  function select(id: string | null) {
    router.replace(networkLink(university, id ?? undefined), { scroll: false });
  }

  return (
    <>
      <PageHeader
        title="Ağ haritası"
        description="Bir üniversitede kimlerin aynı alanlarda çalıştığını görün. Her daire bir akademisyen, her çizgi en az bir ortak alan demektir."
      />

      <div className="mb-5 flex flex-wrap items-center gap-3">
        <div className="w-full sm:w-72">
          <Combobox
            label="Üniversite seç"
            placeholder="Üniversite seç"
            options={universities}
            selectedLabel={university}
            onSelect={(option) => router.replace(networkLink(option.value), { scroll: false })}
          />
        </div>
        <div className="w-full sm:w-72">
          <Combobox
            label="Bu üniversitede akademisyen ara"
            placeholder="Bu üniversitede akademisyen ara"
            options={people}
            selectedLabel={person?.full_name}
            onSelect={(option) => select(option.value)}
          />
        </div>
        <div className="flex items-center gap-3 xl:ml-auto">
          <span className="text-sm text-ink-soft">En az benzerlik</span>
          <Segmented label="En az benzerlik" value={level} options={LEVELS} onChange={setLevel} />
        </div>
      </div>

      {failed && <ErrorState onRetry={retry} />}
      {!failed && !data && (
        <div role="status" className={GRID_CLASS}>
          <span className="sr-only">Ağ yükleniyor</span>
          <Skeleton className={`rounded-xl ${MAP_HEIGHT}`} />
          <Skeleton className="h-96 rounded-xl xl:h-[42rem]" />
        </div>
      )}
      {data && (
        <NetworkContent
          key={university}
          data={data}
          level={level}
          selectedId={person?.id ?? null}
          onSelect={select}
        />
      )}
    </>
  );
}
