'use client';

import { X } from 'lucide-react';
import { Button, ButtonLink, FieldTag, SectionTitle } from '@/components/ui';
import { countDegrees } from '@/lib/force-layout';
import { academicLink, pathLink } from '@/lib/links';
import { formatNumber, formatPercent } from '@/lib/text';
import type { Academic, NetworkEdge } from '@/lib/types';

const ROW_CLASS =
  'group block w-full rounded-lg px-3 py-2.5 text-left transition-colors duration-150 hover:bg-page';

export function NetworkSummary({
  academics,
  edges,
  isolatedCount,
  onSelect,
}: {
  academics: Academic[];
  edges: NetworkEdge[];
  isolatedCount: number;
  onSelect: (id: string) => void;
}) {
  const degrees = countDegrees(edges);
  const connected = academics.filter((academic) => degrees.has(academic.id));
  connected.sort((a, b) => (degrees.get(b.id) ?? 0) - (degrees.get(a.id) ?? 0));

  const numbers = [
    { label: 'Akademisyen', value: academics.length },
    { label: 'Bağlantı', value: edges.length },
    { label: 'Ortak alanı olmayan', value: isolatedCount },
  ];

  return (
    <div className="flex h-full flex-col">
      <div className="px-5 pt-5 pb-4">
        <SectionTitle>Üniversitenin ağı</SectionTitle>
        <p className="mt-1 text-sm text-ink-soft">
          Bir kişinin bağlantılarını görmek için haritadaki dairesine ya da listedeki adına tıklayın.
        </p>
        <dl className="mt-4 space-y-1.5 text-sm">
          {numbers.map((item) => (
            <div key={item.label} className="flex justify-between gap-4">
              <dt className="text-ink-soft">{item.label}</dt>
              <dd className="font-semibold tabular-nums">{formatNumber(item.value)}</dd>
            </div>
          ))}
        </dl>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto border-t border-line px-2 py-4">
        <h3 className="px-3 pb-1 text-sm font-semibold">En çok bağlantısı olanlar</h3>
        {connected.length === 0 && (
          <p className="px-3 text-sm text-ink-soft">Bu benzerlik düzeyinde bağlantı yok.</p>
        )}
        <ul>
          {connected.slice(0, 8).map((academic) => (
            <li key={academic.id}>
              <button type="button" onClick={() => onSelect(academic.id)} className={ROW_CLASS}>
                <span className="flex items-baseline justify-between gap-4 text-sm">
                  <span className="font-medium group-hover:text-person">{academic.full_name}</span>
                  <span className="shrink-0 text-[0.8125rem] text-ink-soft tabular-nums">
                    {degrees.get(academic.id)} bağlantı
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export function AcademicInspector({
  academic,
  academics,
  edges,
  totalCount,
  onSelect,
}: {
  academic: Academic;
  academics: Academic[];
  edges: NetworkEdge[];
  totalCount: number;
  onSelect: (id: string | null) => void;
}) {
  const connections = [];
  for (const edge of edges) {
    if (edge.source !== academic.id && edge.target !== academic.id) continue;
    const otherId = edge.source === academic.id ? edge.target : edge.source;
    const other = academics.find((item) => item.id === otherId);
    if (other) connections.push({ academic: other, weight: edge.weight, fields: edge.shared_fields });
  }
  connections.sort((a, b) => b.weight - a.weight);

  return (
    <div className="flex h-full flex-col">
      <div className="px-5 pt-5 pb-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0" aria-live="polite">
            <SectionTitle>{academic.full_name}</SectionTitle>
            <p className="text-sm text-ink-soft">{academic.department}</p>
          </div>
          <Button
            variant="ghost"
            size="sm"
            aria-label="Seçimi kaldır"
            title="Seçimi kaldır"
            className="-mt-1 -mr-2"
            onClick={() => onSelect(null)}
          >
            <X size={16} aria-hidden="true" />
          </Button>
        </div>
        <div className="mt-3 flex flex-wrap gap-1.5">
          {academic.fields.map((field) => (
            <FieldTag key={field} field={field} highlighted />
          ))}
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <ButtonLink size="sm" href={academicLink(academic.id)}>
            Profili aç
          </ButtonLink>
          <ButtonLink size="sm" variant="secondary" href={pathLink(academic.id)}>
            Bağlantı yolu bul
          </ButtonLink>
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto border-t border-line px-2 py-4">
        <h3 className="px-3 pb-1 text-sm font-semibold">
          {connections.length > 0 ? `${connections.length} bağlantı` : 'Bağlantı yok'}
        </h3>
        {totalCount === 0 && (
          <p className="px-3 text-sm text-ink-soft">
            Üniversitesinde aynı alanda çalışan başka kimse yok, bu yüzden haritada yer almıyor. Diğer
            üniversitelerdeki benzer kişileri profilinde görebilirsiniz.
          </p>
        )}
        {totalCount > connections.length && (
          <p className="px-3 pb-1 text-[0.8125rem] text-ink-soft">
            {totalCount - connections.length} bağlantı, seçili benzerlik düzeyinin altında kaldığı için gizli.
          </p>
        )}
        <ul>
          {connections.map((item) => (
            <li key={item.academic.id}>
              <button type="button" onClick={() => onSelect(item.academic.id)} className={ROW_CLASS}>
                <span className="flex items-baseline justify-between gap-4 text-sm">
                  <span className="font-medium group-hover:text-person">{item.academic.full_name}</span>
                  <span className="shrink-0 font-semibold tabular-nums">{formatPercent(item.weight)}</span>
                </span>
                <span className="block text-[0.8125rem] text-ink-soft">{item.fields.join(', ')}</span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
