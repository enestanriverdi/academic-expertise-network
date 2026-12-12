'use client';

import { useEffect, useRef, useState } from 'react';
import { formatNumber } from '@/lib/text';
import type { Benchmark } from '@/lib/types';

const HEIGHT = 320;
const LEFT = 40;
const RIGHT = 88;
const TOP = 28;
const BOTTOM = 48;

// Eksen aralığını 1, 2, 5, 10, 20, 50 gibi yuvarlak bir sayı yapar
function axisStep(max: number): number {
  let power = 10 ** Math.floor(Math.log10(max / 4));
  for (const factor of [1, 2, 5]) {
    if (factor * power * 4 >= max) return factor * power;
  }
  power *= 10;
  return power;
}

export function ScalingChart({ results }: { results: Benchmark[] }) {
  const boxRef = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(640);
  const [activeIndex, setActiveIndex] = useState<number | null>(null);

  // Yazılar ekranla birlikte küçülmesin diye çizim gerçek piksel genişliğinde yapılır
  useEffect(() => {
    if (!boxRef.current) return;
    const observer = new ResizeObserver((entries) => {
      const boxWidth = entries[0].contentRect.width;
      if (boxWidth > 0) setWidth(boxWidth);
    });
    observer.observe(boxRef.current);
    return () => observer.disconnect();
  }, []);

  const last = results[results.length - 1];
  const active = results[activeIndex ?? results.length - 1];

  let highest = 0;
  for (const item of results) {
    highest = Math.max(highest, item.all_pairs_ms, item.inverted_index_ms);
  }
  const step = axisStep(highest);
  const tickCount = Math.ceil(highest / step);
  const ticks: number[] = [];
  for (let i = 0; i <= tickCount; i++) ticks.push(i * step);

  const plotWidth = width - LEFT - RIGHT;
  const plotHeight = HEIGHT - TOP - BOTTOM;
  const bottomY = TOP + plotHeight;

  function xOf(count: number): number {
    return LEFT + (count / last.academic_count) * plotWidth;
  }
  function yOf(ms: number): number {
    return bottomY - (ms / (tickCount * step)) * plotHeight;
  }

  const allPairsPoints = results.map((item) => `${xOf(item.academic_count)},${yOf(item.all_pairs_ms)}`);
  const indexPoints = results.map((item) => `${xOf(item.academic_count)},${yOf(item.inverted_index_ms)}`);

  return (
    <div ref={boxRef}>
      <p className="text-sm">
        <strong className="font-semibold">{active.academic_count} akademisyen:</strong> tüm çiftler{' '}
        {formatNumber(active.all_pairs_ms, 2)} ms, ters dizin {formatNumber(active.inverted_index_ms, 2)} ms
      </p>
      <svg
        width={width}
        height={HEIGHT}
        role="group"
        aria-label="Akademisyen sayısına göre iki yöntemin süresi"
        className="mt-2 block"
        onMouseLeave={() => setActiveIndex(null)}
      >
        <g className="fill-ink-soft text-[12px] tabular-nums">
          {ticks.map((tick) => (
            <g key={tick}>
              <line
                x1={LEFT}
                x2={LEFT + plotWidth}
                y1={yOf(tick)}
                y2={yOf(tick)}
                className={tick === 0 ? 'stroke-line-strong' : 'stroke-line'}
              />
              <text x={LEFT - 8} y={yOf(tick) + 4} textAnchor="end">
                {formatNumber(tick, step < 1 ? 1 : 0)}
              </text>
            </g>
          ))}
          {results.map((item) => (
            <text key={item.academic_count} x={xOf(item.academic_count)} y={bottomY + 18} textAnchor="middle">
              {item.academic_count}
            </text>
          ))}
          <text x="0" y="12">
            Süre (ms)
          </text>
          <text x={LEFT + plotWidth / 2} y={HEIGHT - 6} textAnchor="middle">
            Akademisyen sayısı
          </text>
        </g>

        <line
          x1={xOf(active.academic_count)}
          x2={xOf(active.academic_count)}
          y1={TOP}
          y2={bottomY}
          className="stroke-line-strong"
        />

        <polyline
          points={allPairsPoints.join(' ')}
          className="fill-none stroke-ink-soft"
          strokeWidth="2"
          strokeDasharray="6 4"
        />
        <polyline points={indexPoints.join(' ')} className="fill-none stroke-person" strokeWidth="2" />
        {results.map((item) => {
          const radius = item === active ? 5.5 : 4;
          const x = xOf(item.academic_count);
          return (
            <g key={item.academic_count} strokeWidth="2">
              <circle cx={x} cy={yOf(item.all_pairs_ms)} r={radius} className="fill-surface stroke-ink-soft" />
              <circle cx={x} cy={yOf(item.inverted_index_ms)} r={radius} className="fill-person stroke-surface" />
            </g>
          );
        })}

        <g className="text-[13px] font-semibold">
          <text x={LEFT + plotWidth + 12} y={yOf(last.all_pairs_ms) + 4} className="fill-ink-soft">
            Tüm çiftler
          </text>
          <text x={LEFT + plotWidth + 12} y={yOf(last.inverted_index_ms) + 4} className="fill-person">
            Ters dizin
          </text>
        </g>

        {results.map((item, index) => {
          const x = xOf(item.academic_count);
          const previous = index === 0 ? LEFT : (x + xOf(results[index - 1].academic_count)) / 2;
          const next =
            index === results.length - 1 ? x + 12 : (x + xOf(results[index + 1].academic_count)) / 2;
          return (
            <rect
              key={item.academic_count}
              x={previous}
              y={TOP}
              width={next - previous}
              height={plotHeight}
              tabIndex={0}
              role="img"
              aria-label={`${item.academic_count} akademisyen: tüm çiftler ${formatNumber(item.all_pairs_ms, 2)} ms, ters dizin ${formatNumber(item.inverted_index_ms, 2)} ms`}
              onMouseEnter={() => setActiveIndex(index)}
              onClick={() => setActiveIndex(index)}
              onFocus={() => setActiveIndex(index)}
              onBlur={() => setActiveIndex(null)}
              className="fill-transparent"
            />
          );
        })}
      </svg>
    </div>
  );
}
