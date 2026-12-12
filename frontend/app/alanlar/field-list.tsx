'use client';

import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { Search } from 'lucide-react';
import { EmptyState, ErrorState, Panel, Segmented, SkeletonRows } from '@/components/ui';
import { fieldLink } from '@/lib/links';
import { formatNumber, normalize } from '@/lib/text';
import type { FieldCount, RareField } from '@/lib/types';
import { useApi } from '@/lib/use-api';

type Scope = 'top' | 'rare' | 'name';

const SCOPES: { value: Scope; label: string }[] = [
  { value: 'top', label: 'En çok çalışılan' },
  { value: 'rare', label: 'Nadir' },
  { value: 'name', label: 'A-Z' },
];

interface FieldRow extends FieldCount {
  universities?: string;
}

function rareRows(rareFields: RareField[]): FieldRow[] {
  const rows: FieldRow[] = [];
  for (const [field, , universities] of rareFields) {
    let count = 0;
    const names: string[] = [];
    for (const [name, academicCount] of universities) {
      count += academicCount;
      names.push(name);
    }
    rows.push({ field, count, universities: names.join(', ') });
  }
  return rows;
}

export function FieldList({
  fields,
  selected,
  hasSelection,
}: {
  fields: FieldCount[];
  selected: string;
  hasSelection: boolean;
}) {
  const [query, setQuery] = useState('');
  const [scope, setScope] = useState<Scope>('top');
  const rare = useApi<{ results: RareField[] }>(
    scope === 'rare' ? '/api/queries/rare-fields?max_count=2' : null
  );
  const listRef = useRef<HTMLDivElement>(null);

  // Başka sayfadan bir alanla gelindiyse listeyi o satıra kaydırır
  useEffect(() => {
    const list = listRef.current;
    const row = list?.querySelector<HTMLElement>('[aria-current]');
    if (list && row) list.scrollTop = row.offsetTop - list.clientHeight / 2;
  }, []);

  let rows: FieldRow[] = fields;
  if (scope === 'rare') rows = rareRows(rare.data?.results ?? []);
  if (scope === 'name') rows = [...fields].sort((a, b) => a.field.localeCompare(b.field, 'en'));

  const text = normalize(query.trim());
  const visible = rows.filter((row) => normalize(row.field).includes(text));
  const ready = scope !== 'rare' || rare.data !== null;

  // Seçim yapılmadıysa dar ekranda ayrıntı görünmez, satır da seçili gösterilmez
  const activeClass = hasSelection
    ? 'bg-field-soft text-field-deep'
    : 'hover:bg-page lg:bg-field-soft lg:text-field-deep';

  return (
    <Panel className="flex flex-col overflow-hidden lg:h-[calc(100dvh-12rem)] lg:min-h-96">
      <div className="space-y-3 border-b border-line p-4">
        <div className="relative">
          <Search
            size={16}
            aria-hidden="true"
            className="pointer-events-none absolute top-3 left-3 text-ink-soft"
          />
          <input
            type="search"
            aria-label="Çalışma alanlarında ara"
            placeholder="Alan adı yazın"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            className="h-10 w-full rounded-lg border border-line-strong bg-surface pr-3 pl-9 text-sm transition-colors duration-150 hover:border-person"
          />
        </div>
        <Segmented label="Listeleme" value={scope} options={SCOPES} onChange={setScope} />
        <p className="text-[0.8125rem] text-ink-soft" aria-live="polite">
          {ready && `${visible.length} alan`}
          {ready && scope === 'rare' && ', en fazla iki üniversitede çalışılıyor'}
          {ready && scope !== 'rare' && ', yanlarında akademisyen sayısı'}
        </p>
      </div>
      <div ref={listRef} className="relative min-h-0 flex-1 lg:overflow-y-auto">
        {rare.failed && (
          <div className="p-4">
            <ErrorState onRetry={rare.retry} />
          </div>
        )}
        {rare.loading && (
          <div className="p-4">
            <SkeletonRows count={8} />
          </div>
        )}
        {ready && visible.length === 0 && (
          <EmptyState title="Eşleşen alan yok">
            Alan adları İngilizce. Daha kısa bir kelime deneyin
            {scope === 'rare' ? ' ya da nadir alanlar dışına çıkın.' : '.'}
          </EmptyState>
        )}
        <ul className="p-2">
          {visible.map((row) => {
            const active = row.field === selected;
            return (
              <li key={row.field}>
                <Link
                  href={fieldLink(row.field)}
                  aria-current={active ? 'true' : undefined}
                  className={`flex items-baseline justify-between gap-3 rounded-lg px-3 py-2 text-sm -outline-offset-2 transition-colors duration-150 ${
                    active ? activeClass : 'hover:bg-page'
                  }`}
                >
                  <span className="min-w-0">
                    <span className="block font-medium">{row.field}</span>
                    {row.universities && (
                      <span className={`block text-[0.8125rem] ${active ? '' : 'text-ink-soft'}`}>
                        {row.universities}
                      </span>
                    )}
                  </span>
                  <span className="font-semibold tabular-nums">{formatNumber(row.count)}</span>
                </Link>
              </li>
            );
          })}
        </ul>
      </div>
    </Panel>
  );
}
