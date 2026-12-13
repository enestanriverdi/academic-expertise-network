'use client';

import { useState } from 'react';
import { LoaderCircle, Play, RotateCw } from 'lucide-react';
import { Button, ErrorState, PageHeader, Panel, SectionTitle } from '@/components/ui';
import { useOverview } from '@/lib/overview';
import { formatNumber } from '@/lib/text';
import type { Benchmark } from '@/lib/types';
import { useApi } from '@/lib/use-api';
import { MethodExample } from './method-example';
import { ScalingChart } from './scaling-chart';

function RunButton({
  started,
  running,
  disabled,
  onClick,
}: {
  started: boolean;
  running: boolean;
  disabled: boolean;
  onClick: () => void;
}) {
  if (running) {
    return (
      <Button disabled>
        <LoaderCircle size={16} aria-hidden="true" className="animate-spin" />
        Çalışıyor
      </Button>
    );
  }
  return (
    <Button variant={started ? 'secondary' : 'primary'} disabled={disabled} onClick={onClick}>
      {started ? <RotateCw size={16} aria-hidden="true" /> : <Play size={16} aria-hidden="true" />}
      {started ? 'Yeniden çalıştır' : 'Testi çalıştır'}
    </Button>
  );
}

function RunningNote({ children }: { children: string }) {
  return (
    <p role="status" className="border-t border-line px-5 py-10 text-center text-sm text-ink-soft">
      {children}
    </p>
  );
}

function ResultBar({
  label,
  ms,
  comparisons,
  longest,
  color,
}: {
  label: string;
  ms: number;
  comparisons: number;
  longest: number;
  color: string;
}) {
  return (
    <div>
      <div className="flex items-baseline justify-between gap-x-4 text-sm">
        <span>
          <span className="font-semibold">{label}</span>
          <span className="text-ink-soft">, {formatNumber(comparisons)} karşılaştırma</span>
        </span>
        <span className="shrink-0 font-semibold">{formatNumber(ms)} ms</span>
      </div>
      <div
        aria-hidden="true"
        className={`animate-bar mt-1.5 h-5 rounded-sm ${color}`}
        style={{ width: `${Math.max(0.5, (ms / longest) * 100)}%` }}
      />
    </div>
  );
}

function SingleResult({ result }: { result: Benchmark }) {
  const longest = Math.max(result.all_pairs_ms, result.inverted_index_ms);
  return (
    <div className="animate-in border-t border-line p-5">
      <p className="text-[1.0625rem] font-semibold">
        Ters dizin aynı işi {formatNumber(result.speedup_ratio, 1)} kat hızlı bitirdi.
      </p>
      <div className="mt-5 space-y-5">
        <ResultBar
          label="Tüm çiftler"
          ms={result.all_pairs_ms}
          comparisons={result.all_pairs_comparisons}
          longest={longest}
          color="bg-ink-soft"
        />
        <ResultBar
          label="Ters dizin"
          ms={result.inverted_index_ms}
          comparisons={result.inverted_index_candidates}
          longest={longest}
          color="bg-person"
        />
      </div>
      <p className="mt-5 text-sm text-pretty text-ink-soft">
        {result.results_identical
          ? `İki yöntem de aynı ${formatNumber(result.similar_pairs_found)} bağlantıyı buldu, benzerlik değerleri de birebir aynı.`
          : 'Dikkat: İki yöntemin bulduğu bağlantılar birbirinden farklı çıktı.'}{' '}
        Süreler üç çalıştırmanın ortalamasıdır, her denemede biraz değişir.
      </p>
    </div>
  );
}

function ScalingTable({ results }: { results: Benchmark[] }) {
  return (
    <div className="overflow-x-auto border-t border-line">
      <table className="w-full min-w-[44rem] text-right text-sm tabular-nums">
        <thead className="border-b border-line text-[0.8125rem] text-ink-soft">
          <tr>
            <th scope="col" className="px-5 py-3 text-left font-medium">Akademisyen</th>
            <th scope="col" className="px-3 py-3 font-medium">Tüm çiftler</th>
            <th scope="col" className="px-3 py-3 font-medium">Karşılaştırma</th>
            <th scope="col" className="px-3 py-3 font-medium">Ters dizin</th>
            <th scope="col" className="px-3 py-3 font-medium">Karşılaştırma</th>
            <th scope="col" className="px-5 py-3 font-medium">Hız farkı</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {results.map((item) => (
            <tr key={item.academic_count}>
              <th scope="row" className="px-5 py-3 text-left font-medium">{item.academic_count}</th>
              <td className="px-3 py-3">{formatNumber(item.all_pairs_ms, 2)} ms</td>
              <td className="px-3 py-3 text-ink-soft">{formatNumber(item.all_pairs_comparisons)}</td>
              <td className="px-3 py-3">{formatNumber(item.inverted_index_ms, 2)} ms</td>
              <td className="px-3 py-3 text-ink-soft">{formatNumber(item.inverted_index_candidates)}</td>
              <td className="px-5 py-3 font-semibold">{formatNumber(item.speedup_ratio, 1)} kat</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ScalingResult({ results }: { results: Benchmark[] }) {
  const first = results[0];
  const last = results[results.length - 1];
  const sizeGrowth = last.academic_count / first.academic_count;
  const allPairsGrowth = last.all_pairs_comparisons / first.all_pairs_comparisons;
  const indexGrowth = last.inverted_index_candidates / first.inverted_index_candidates;

  return (
    <div className="animate-in">
      <div className="border-t border-line p-5">
        <ScalingChart results={results} />
        <p className="mt-4 max-w-3xl text-sm text-pretty text-ink-soft">
          Akademisyen sayısı {formatNumber(sizeGrowth)} katına çıkınca karşılaştırma sayısı tüm çiftlerde{' '}
          {formatNumber(allPairsGrowth)}, ters dizinde {formatNumber(indexGrowth)} katına çıktı. Yapay veride alan
          sayısı en fazla 60 olduğu için ortak alanı olan çiftler de hızla çoğalıyor. Ters dizin bu artışı
          durdurmuyor, ama her boyutta çok daha az çifte bakıyor. Süreler bilgisayarın o anki yükünden
          etkilenir, beklenmedik bir sıçrama görürseniz testi yeniden çalıştırın.
        </p>
      </div>
      <ScalingTable results={results} />
    </div>
  );
}

export function PerformanceView() {
  const { stats } = useOverview();
  const [singleStarted, setSingleStarted] = useState(false);
  const [scalingStarted, setScalingStarted] = useState(false);
  const single = useApi<{ results: Benchmark }>(singleStarted ? '/api/benchmark?mode=single' : null);
  const scaling = useApi<{ results: Benchmark[] }>(scalingStarted ? '/api/benchmark?mode=scaling' : null);

  // İki test aynı anda çalışırsa birbirinin süresini bozar
  const anyRunning = single.loading || scaling.loading;
  const pairCount = (stats.academics * (stats.academics - 1)) / 2;

  function runSingle() {
    if (singleStarted) single.retry();
    else setSingleStarted(true);
  }

  function runScaling() {
    if (scalingStarted) scaling.retry();
    else setScalingStarted(true);
  }

  return (
    <>
      <PageHeader
        title="Performans testi"
        description="Ağı kurmak için ortak alanı olan akademisyen çiftlerini bulmak gerekir. Burada aynı sonucu veren iki yöntemin ne kadar iş yaptığını ve ne kadar sürdüğünü karşılaştırabilirsiniz."
      />

      <section>
        <SectionTitle>İki yöntem nasıl çalışır?</SectionTitle>
        <MethodExample />
      </section>

      <Panel className="mt-12">
        <div className="flex flex-wrap items-center justify-between gap-4 p-5">
          <div className="max-w-2xl">
            <SectionTitle>Gerçek veriyle ölç</SectionTitle>
            <p className="mt-1 text-sm text-pretty text-ink-soft">
              {formatNumber(stats.academics)} akademisyen, {formatNumber(pairCount)} olası çift demek. İki yöntem de
              bu veriyle üçer kez çalıştırılır, yaklaşık 5 saniye sürer.
            </p>
          </div>
          <RunButton
            started={singleStarted}
            running={single.loading}
            disabled={anyRunning}
            onClick={runSingle}
          />
        </div>
        {single.loading && <RunningNote>İki yöntem gerçek veriyle çalıştırılıyor, birkaç saniye sürer.</RunningNote>}
        {single.failed && (
          <div className="border-t border-line p-5">
            <ErrorState onRetry={single.retry} />
          </div>
        )}
        {single.data && <SingleResult result={single.data.results} />}
      </Panel>

      <Panel className="mt-6">
        <div className="flex flex-wrap items-center justify-between gap-4 p-5">
          <div className="max-w-2xl">
            <SectionTitle>Veri büyüdükçe ne oluyor?</SectionTitle>
            <p className="mt-1 text-sm text-pretty text-ink-soft">
              Aynı test 50, 100, 200 ve 400 kişilik yapay listelerle tekrarlanır. Listelerdeki kişiler ve alanlar
              rastgele üretilir, gerçek akademisyenler değildir.
            </p>
          </div>
          <RunButton
            started={scalingStarted}
            running={scaling.loading}
            disabled={anyRunning}
            onClick={runScaling}
          />
        </div>
        {scaling.loading && <RunningNote>Dört farklı boyut sırayla ölçülüyor.</RunningNote>}
        {scaling.failed && (
          <div className="border-t border-line p-5">
            <ErrorState onRetry={scaling.retry} />
          </div>
        )}
        {scaling.data && <ScalingResult results={scaling.data.results} />}
      </Panel>
    </>
  );
}
