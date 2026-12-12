'use client';

import { useMemo } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { Plus, X } from 'lucide-react';
import { Combobox } from '@/components/combobox';
import {
  Bar,
  Button,
  EmptyState,
  EntityMark,
  ErrorState,
  FieldTag,
  PageHeader,
  Panel,
  SectionTitle,
  SkeletonRows,
} from '@/components/ui';
import { countFields } from '@/lib/fields';
import { academicLink } from '@/lib/links';
import { fieldOptions } from '@/lib/options';
import { useOverview } from '@/lib/overview';
import { formatPercent } from '@/lib/text';
import type { AdvisorResult } from '@/lib/types';
import { useApi } from '@/lib/use-api';

const RESULT_COUNT = 10;
const POPULAR_COUNT = 8;

function PopularFields({ fields, onAdd }: { fields: string[]; onAdd: (field: string) => void }) {
  return (
    <ul className="flex flex-wrap gap-2">
      {fields.map((field) => (
        <li key={field}>
          <button
            type="button"
            onClick={() => onAdd(field)}
            className="flex min-h-8 items-center gap-1.5 rounded-lg border border-line-strong bg-surface px-2.5 py-1 text-left text-[0.8125rem] transition-colors duration-150 hover:border-field hover:text-field-deep"
          >
            <Plus size={14} aria-hidden="true" className="shrink-0 text-field-deep" />
            {field}
          </button>
        </li>
      ))}
    </ul>
  );
}

function SelectedFields({ fields, onRemove }: { fields: string[]; onRemove: (field: string) => void }) {
  return (
    <ul aria-label="Seçilen alanlar" className="flex flex-wrap gap-2">
      {fields.map((field) => (
        <li
          key={field}
          className="animate-in flex items-center gap-2 rounded-lg bg-field-soft pl-2.5 text-sm font-medium text-field-deep"
        >
          <EntityMark kind="field" />
          <span className="py-1.5">{field}</span>
          <button
            type="button"
            aria-label={`${field} alanını kaldır`}
            onClick={() => onRemove(field)}
            className="grid size-8 shrink-0 place-items-center rounded-lg transition-colors duration-150 hover:bg-field hover:text-ink"
          >
            <X size={15} aria-hidden="true" />
          </button>
        </li>
      ))}
    </ul>
  );
}

function AdvisorRow({ rank, item }: { rank: number; item: AdvisorResult['results'][number] }) {
  const { academic, score, matched_fields } = item;
  const otherFields = academic.fields.filter((field) => !matched_fields.includes(field));
  return (
    <li className="grid grid-cols-[1.75rem_minmax(0,1fr)_5.5rem] gap-x-3 py-4 sm:grid-cols-[2rem_minmax(0,1fr)_9rem]">
      <span className="text-[1.0625rem] font-semibold text-ink-soft tabular-nums">{rank}</span>
      <div className="min-w-0">
        <Link
          href={academicLink(academic.id)}
          className="font-semibold transition-colors duration-150 hover:text-person hover:underline"
        >
          {academic.full_name}
        </Link>
        <p className="text-sm text-ink-soft">{academic.university}</p>
      </div>
      <div className="pt-0.5">
        <p className="mb-1.5 text-right text-sm font-semibold tabular-nums">
          {formatPercent(score)}
          <span className="sr-only"> uygunluk</span>
        </p>
        <Bar ratio={score} kind="person" />
      </div>
      <div className="col-span-2 col-start-2 mt-2.5 flex flex-wrap gap-1.5">
        {matched_fields.map((field) => (
          <FieldTag key={field} field={field} highlighted />
        ))}
        {otherFields.map((field) => (
          <FieldTag key={field} field={field} />
        ))}
      </div>
    </li>
  );
}

function ScoreNote() {
  return (
    <p className="mt-2 max-w-2xl text-sm text-pretty text-ink-soft">
      Seçtiğiniz alanın aynısında çalışmak tam, aynı ana başlıktaki yakın bir alanda çalışmak kısmi puan
      getirir. Seçiminizden eksik kalan alanlar ve kişinin bunların dışındaki alanları puanı düşürür.
      Puanı eşit olanların kendi aralarındaki sırası bir üstünlük göstermez.
    </p>
  );
}

function Results({ fields }: { fields: string[] }) {
  const query = encodeURIComponent(fields.join(','));
  const { data, failed, retry } = useApi<AdvisorResult>(
    `/api/queries/recommend-advisors?fields=${query}&top_n=${RESULT_COUNT}`
  );

  if (failed) return <ErrorState onRetry={retry} />;
  if (!data) return <SkeletonRows count={6} />;
  if (data.results.length === 0) {
    return (
      <EmptyState title="Bu seçime uyan akademisyen bulunamadı">
        Başka bir alan ekleyin ya da seçtiğiniz alanlardan birini değiştirin.
      </EmptyState>
    );
  }

  // Liste dolu ve puanlar aynıysa sıralama tek başına bir şey anlatmaz
  const first = data.results[0];
  const last = data.results[data.results.length - 1];
  const allEqual = data.results.length === RESULT_COUNT && first.score === last.score;

  return (
    <div className="animate-in">
      <SectionTitle note="uygunluk puanı">
        {data.results.length === 1 ? 'En uygun akademisyen' : `En uygun ${data.results.length} akademisyen`}
      </SectionTitle>
      <ScoreNote />
      {allEqual && (
        <p className="mt-2 max-w-2xl text-sm font-medium">
          Listedeki herkesin puanı aynı. Aralarındaki farkı görmek için bir alan daha ekleyin.
        </p>
      )}
      <ol className="mt-4 divide-y divide-line border-y border-line">
        {data.results.map((item, index) => (
          <AdvisorRow key={item.academic.id} rank={index + 1} item={item} />
        ))}
      </ol>
    </div>
  );
}

export function AdvisorView() {
  const overview = useOverview();
  const router = useRouter();
  const searchParams = useSearchParams();

  // Adresteki bilinmeyen ve tekrar eden alanlar atlanır
  const selected: string[] = [];
  for (const field of searchParams.getAll('alan')) {
    if (overview.fields.includes(field) && !selected.includes(field)) selected.push(field);
  }

  const options = useMemo(() => fieldOptions(overview), [overview]);
  const sortedFields = useMemo(() => countFields(overview).map((item) => item.field), [overview]);
  const availableOptions = options.filter((option) => !selected.includes(option.value));
  const popularFields = sortedFields
    .filter((field) => !selected.includes(field))
    .slice(0, POPULAR_COUNT);

  function changeFields(fields: string[]) {
    const params = new URLSearchParams();
    for (const field of fields) params.append('alan', field);
    const query = params.toString();
    router.replace(query ? `/danisman?${query}` : '/danisman', { scroll: false });
  }

  function addField(field: string) {
    changeFields([...selected, field]);
  }

  function removeField(field: string) {
    changeFields(selected.filter((item) => item !== field));
  }

  return (
    <>
      <PageHeader
        title="Danışman bul"
        description="İlgi duyduğunuz alanları seçin, çalışma alanları size en yakın akademisyenleri sırayla görün."
      />
      <div className="grid items-start gap-x-12 gap-y-8 xl:grid-cols-[23rem_minmax(0,1fr)]">
        <div>
          <Panel className="p-5">
            <div className="flex h-8 items-center justify-between gap-4">
              <h2 className="text-[1.0625rem] font-semibold tracking-[-0.01em]">İlgi alanlarınız</h2>
              {selected.length > 0 && (
                <Button variant="ghost" size="sm" onClick={() => changeFields([])}>
                  Temizle
                </Button>
              )}
            </div>
            <div className="mt-3">
              <Combobox
                label="Çalışma alanı ekle"
                placeholder="Alan adı yazın"
                options={availableOptions}
                onSelect={(option) => addField(option.value)}
              />
            </div>
            {selected.length > 0 && (
              <div className="mt-4">
                <SelectedFields fields={selected} onRemove={removeField} />
              </div>
            )}
            {/* Dar ekranda sonuçlar aşağıda kalmasın diye öneriler seçimden sonra gizlenir */}
            <div
              className={`mt-5 border-t border-line pt-4 ${selected.length > 0 ? 'hidden xl:block' : ''}`}
            >
              <h3 className="mb-2.5 text-sm text-ink-soft">En çok çalışılan alanlardan ekleyin</h3>
              <PopularFields fields={popularFields} onAdd={addField} />
            </div>
          </Panel>
        </div>

        <div className="min-w-0">
          {selected.length > 0 ? (
            <Results fields={selected} />
          ) : (
            <section>
              <SectionTitle>Başlamak için en az bir alan seçin</SectionTitle>
              <p className="mt-2 max-w-2xl text-pretty text-ink-soft">
                Alan adını arayın ya da en çok çalışılanlardan birine basın. Birden fazla alan seçerseniz
                hepsine birden yakın olan akademisyenler öne çıkar.
              </p>
              <h3 className="mt-6 font-semibold">Puan nasıl hesaplanıyor?</h3>
              <ScoreNote />
            </section>
          )}
        </div>
      </div>
    </>
  );
}
