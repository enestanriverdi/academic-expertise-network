'use client';

import { useMemo, useRef } from 'react';
import Link from 'next/link';
import { usePathname, useRouter, useSearchParams } from 'next/navigation';
import { ChevronLeft, ChevronRight, Download, X } from 'lucide-react';
import { Combobox, type ComboOption } from '@/components/combobox';
import { Button, ButtonLink, EmptyState, FieldTag, PageHeader, Panel, Select } from '@/components/ui';
import { academicLink, networkLink, universityLink } from '@/lib/links';
import { fieldOptions } from '@/lib/options';
import { useOverview } from '@/lib/overview';
import { compareNames, formatNumber, normalize } from '@/lib/text';
import type { Academic } from '@/lib/types';
import { exportCsv } from './export-csv';
import { SearchInput } from './search-input';

const PAGE_SIZE = 25;
const ALL_FIELDS: ComboOption = { value: '', label: 'Tüm alanlar', kind: 'field' };

function compareByName(a: Academic, b: Academic): number {
  return compareNames(a.full_name, b.full_name);
}

function compareByFieldCount(a: Academic, b: Academic): number {
  return b.fields.length - a.fields.length || compareByName(a, b);
}

function FieldTags({ academic, selectedField }: { academic: Academic; selectedField: string }) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {academic.fields.map((field) => (
        <FieldTag key={field} field={field} highlighted={field === selectedField} />
      ))}
    </div>
  );
}

function NetworkButton({ academic }: { academic: Academic }) {
  return (
    <ButtonLink
      href={networkLink(academic.university, academic.id)}
      variant="ghost"
      size="sm"
      aria-label={`Ağda göster: ${academic.full_name}`}
    >
      Ağda göster
    </ButtonLink>
  );
}

interface RowsProps {
  academics: Academic[];
  selectedField: string;
}

function AcademicTable({ academics, selectedField }: RowsProps) {
  return (
    <table className="hidden w-full table-fixed text-left text-sm xl:table">
      <caption className="sr-only">Akademisyen listesi</caption>
      <thead>
        <tr className="border-b border-line text-[0.8125rem] text-ink-soft">
          <th scope="col" className="w-[21%] py-3 pr-4 pl-5 font-medium">
            Akademisyen
          </th>
          <th scope="col" className="w-[22%] py-3 pr-4 font-medium">
            Üniversite
          </th>
          <th scope="col" className="py-3 pr-4 font-medium">
            Çalışma alanları
          </th>
          <th scope="col" className="w-32 py-3 pr-3">
            <span className="sr-only">İşlem</span>
          </th>
        </tr>
      </thead>
      <tbody className="divide-y divide-line">
        {academics.map((academic) => (
          <tr key={academic.id} className="align-top transition-colors duration-150 hover:bg-page">
            <th scope="row" className="py-3 pr-4 pl-5 font-semibold break-words">
              <Link href={academicLink(academic.id)} className="hover:text-person hover:underline">
                {academic.full_name}
              </Link>
            </th>
            <td className="py-3 pr-4">
              <Link href={universityLink(academic.university)} className="hover:text-uni-deep hover:underline">
                {academic.university}
              </Link>
            </td>
            <td className="py-3 pr-4">
              <FieldTags academic={academic} selectedField={selectedField} />
            </td>
            <td className="py-2 pr-3 text-right">
              <NetworkButton academic={academic} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function AcademicList({ academics, selectedField }: RowsProps) {
  return (
    <ul className="divide-y divide-line xl:hidden">
      {academics.map((academic) => (
        <li key={academic.id} className="px-4 py-4 sm:px-5">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <Link href={academicLink(academic.id)} className="font-semibold hover:text-person hover:underline">
                {academic.full_name}
              </Link>
              <Link
                href={universityLink(academic.university)}
                className="block text-sm text-ink-soft hover:text-uni-deep hover:underline"
              >
                {academic.university}
              </Link>
            </div>
            <NetworkButton academic={academic} />
          </div>
          <div className="mt-2.5">
            <FieldTags academic={academic} selectedField={selectedField} />
          </div>
        </li>
      ))}
    </ul>
  );
}

export function DirectoryView() {
  const overview = useOverview();
  const router = useRouter();
  const pathname = usePathname();
  const params = useSearchParams();
  const listRef = useRef<HTMLDivElement>(null);

  // Adreste listede olmayan bir değer varsa filtre yok sayılır
  const search = params.get('ara') ?? '';
  const universityParam = params.get('universite') ?? '';
  const university = overview.universities.includes(universityParam) ? universityParam : '';
  const fieldParam = params.get('alan') ?? '';
  const field = overview.fields.includes(fieldParam) ? fieldParam : '';
  const sort = params.get('sirala') === 'alan' ? 'alan' : 'ad';
  const hasFilter = search.trim() !== '' || university !== '' || field !== '';

  const fieldChoices = useMemo(() => [ALL_FIELDS, ...fieldOptions(overview)], [overview]);

  const sortedRows = useMemo(() => {
    const sorted = [...overview.academics].sort(sort === 'alan' ? compareByFieldCount : compareByName);
    return sorted.map((academic) => ({
      academic,
      text: normalize([academic.full_name, academic.university, ...academic.fields].join(' ')),
    }));
  }, [overview, sort]);

  const filtered = useMemo(() => {
    const words = normalize(search).split(' ');
    const matches: Academic[] = [];
    for (const { academic, text } of sortedRows) {
      if (university && academic.university !== university) continue;
      if (field && !academic.fields.includes(field)) continue;
      if (words.every((word) => text.includes(word))) matches.push(academic);
    }
    return matches;
  }, [sortedRows, search, university, field]);

  const pageCount = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const pageParam = Math.floor(Number(params.get('sayfa'))) || 1;
  const page = Math.min(Math.max(1, pageParam), pageCount);
  const start = (page - 1) * PAGE_SIZE;
  const visible = filtered.slice(start, start + PAGE_SIZE);

  function setParam(name: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(name, value);
    else next.delete(name);
    // Filtre değişince eski sayfa numarasının anlamı kalmaz
    if (name !== 'sayfa') next.delete('sayfa');
    const query = next.toString();
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
  }

  function clearFilters() {
    router.replace(sort === 'alan' ? `${pathname}?sirala=alan` : pathname, { scroll: false });
  }

  function goToPage(next: number) {
    setParam('sayfa', next > 1 ? String(next) : '');
    listRef.current?.scrollIntoView({ block: 'start' });
  }

  return (
    <>
      <PageHeader
        title="Akademisyenler"
        description="Kimin nerede, hangi alanlarda çalıştığını bulun. İsme tıklayınca profil ve benzer akademisyenler açılır."
        actions={
          <Button variant="secondary" disabled={filtered.length === 0} onClick={() => exportCsv(filtered)}>
            <Download size={16} aria-hidden="true" />
            CSV indir
          </Button>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)_minmax(0,1fr)_13rem]">
        <SearchInput value={search} onChange={(text) => setParam('ara', text)} />
        <Select
          label="Üniversiteye göre filtrele"
          value={university}
          onChange={(event) => setParam('universite', event.target.value)}
        >
          <option value="">Tüm üniversiteler</option>
          {overview.universities.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </Select>
        <Combobox
          label="Çalışma alanına göre filtrele"
          placeholder="Tüm alanlar"
          options={fieldChoices}
          selectedLabel={field}
          onSelect={(option) => setParam('alan', option.value)}
        />
        <Select
          label="Sıralama"
          value={sort}
          onChange={(event) => setParam('sirala', event.target.value === 'alan' ? 'alan' : '')}
        >
          <option value="ad">Ada göre sırala</option>
          <option value="alan">Alan sayısına göre sırala</option>
        </Select>
      </div>

      <div ref={listRef} className="mt-5 scroll-mt-20 lg:scroll-mt-4">
        <div className="mb-3 flex min-h-8 flex-wrap items-center justify-between gap-x-4 gap-y-1">
          <p role="status" className="text-sm text-ink-soft">
            {filtered.length === 0
              ? 'Sonuç yok'
              : `${formatNumber(filtered.length)} akademisyenden ${formatNumber(start + 1)}-${formatNumber(start + visible.length)}`}
          </p>
          {hasFilter && (
            <Button variant="ghost" size="sm" onClick={clearFilters}>
              <X size={14} aria-hidden="true" />
              Filtreleri temizle
            </Button>
          )}
        </div>

        <Panel>
          {visible.length === 0 ? (
            <EmptyState title="Bu aramaya uyan akademisyen yok">
              Daha kısa bir kelime deneyin ya da üniversite ve alan filtrelerinden birini kaldırın. Alan adları
              İngilizcedir, örneğin “machine learning”.
            </EmptyState>
          ) : (
            <>
              <AcademicTable academics={visible} selectedField={field} />
              <AcademicList academics={visible} selectedField={field} />
            </>
          )}
          {pageCount > 1 && (
            <nav
              aria-label="Sayfalar"
              className="flex items-center justify-between gap-3 border-t border-line px-4 py-3 sm:px-5"
            >
              <Button variant="secondary" size="sm" disabled={page === 1} onClick={() => goToPage(page - 1)}>
                <ChevronLeft size={14} aria-hidden="true" />
                Önceki
              </Button>
              <span className="text-sm text-ink-soft tabular-nums">
                Sayfa {page} / {pageCount}
              </span>
              <Button variant="secondary" size="sm" disabled={page === pageCount} onClick={() => goToPage(page + 1)}>
                Sonraki
                <ChevronRight size={14} aria-hidden="true" />
              </Button>
            </nav>
          )}
        </Panel>
      </div>
    </>
  );
}
