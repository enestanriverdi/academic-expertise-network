'use client';

import Link from 'next/link';
import { ErrorState, FieldTag, SectionTitle, SkeletonRows } from '@/components/ui';
import { academicLink } from '@/lib/links';
import { useOverview } from '@/lib/overview';
import { formatNumber, formatPercent } from '@/lib/text';
import type { ComponentsResult } from '@/lib/types';
import { useApi } from '@/lib/use-api';

type Member = ComponentsResult['components'][number][number];

function SmallPart({ members }: { members: Member[] }) {
  const overview = useOverview();
  const memberIds = members.map((member) => member.id);
  const fields: string[] = [];
  for (const academic of overview.academics) {
    if (!memberIds.includes(academic.id)) continue;
    for (const field of academic.fields) {
      if (!fields.includes(field)) fields.push(field);
    }
  }

  return (
    <li className="py-4">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <h3 className="text-sm font-semibold tabular-nums">
          {members.length === 1 ? 'Tek başına 1 kişi' : `${members.length} kişi`}
        </h3>
        <div className="flex flex-wrap gap-1.5">
          {fields.map((field) => (
            <FieldTag key={field} field={field} highlighted />
          ))}
        </div>
      </div>
      <ul className="mt-2 grid gap-x-8 gap-y-2 text-sm sm:grid-cols-2">
        {members.map((member) => (
          <li key={member.id}>
            <Link href={academicLink(member.id)} className="font-medium text-person hover:underline">
              {member.full_name}
            </Link>
            <span className="block text-[0.8125rem] text-ink-soft">{member.university}</span>
          </li>
        ))}
      </ul>
    </li>
  );
}

function PartsContent({ data }: { data: ComponentsResult }) {
  const overview = useOverview();
  const smallParts = data.components.filter((members) => members.length < data.largest_size);

  return (
    <div className="mt-4 grid gap-x-12 gap-y-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <div>
        <dl className="divide-y divide-line border-y border-line text-sm">
          <div className="flex justify-between gap-4 py-3">
            <dt className="text-ink-soft">Parça sayısı</dt>
            <dd className="font-semibold tabular-nums">{data.count}</dd>
          </div>
          <div className="flex justify-between gap-4 py-3">
            <dt className="text-ink-soft">En büyük parça</dt>
            <dd className="text-right font-semibold">
              {formatNumber(data.largest_size)} akademisyen
              <span className="block font-normal text-ink-soft">
                tüm akademisyenlere oranı {formatPercent(data.largest_size / overview.stats.academics)}
              </span>
            </dd>
          </div>
          <div className="flex justify-between gap-4 py-3">
            <dt className="text-ink-soft">Kimseyle ortak alanı olmayan</dt>
            <dd className="font-semibold tabular-nums">{data.isolated_count} akademisyen</dd>
          </div>
        </dl>
        <div className="mt-5 space-y-3 text-sm text-pretty text-ink-soft">
          <p>
            <strong className="font-semibold text-ink">Parça</strong>, ağın geri kalanından tamamen kopuk bir
            gruptur. Aynı parçadaki herkes doğrudan ya da başkaları üzerinden birbirine ulaşır, farklı
            parçalardaki iki kişi arasında ise hiçbir yol yoktur.
          </p>
          <p>
            <strong className="font-semibold text-ink">Topluluk</strong> ise ağın içindeki sık bağlı bir
            bölgedir. Kendi içindeki bağlar daha güçlüdür ama başka topluluklarla da bağlantısı olabilir.
          </p>
        </div>
      </div>
      <div>
        <p className="text-sm font-semibold">Ana ağdan kopuk küçük parçalar</p>
        {smallParts.length === 0 ? (
          <p className="mt-2 text-sm text-ink-soft">Yok, bütün akademisyenler aynı parçada.</p>
        ) : (
          <ul className="mt-3 divide-y divide-line border-y border-line">
            {smallParts.map((members) => (
              <SmallPart key={members[0].id} members={members} />
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}

export function NetworkParts() {
  const { data, failed, retry } = useApi<ComponentsResult>('/api/queries/components');

  return (
    <section className="mt-14">
      <SectionTitle>Ağın parçaları</SectionTitle>
      {failed && (
        <div className="mt-4">
          <ErrorState onRetry={retry} />
        </div>
      )}
      {!failed && !data && (
        <div className="mt-4">
          <SkeletonRows count={6} />
        </div>
      )}
      {data && <PartsContent data={data} />}
    </section>
  );
}
