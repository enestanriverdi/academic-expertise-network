'use client';

import { useMemo } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { Combobox } from '@/components/combobox';
import { PageHeader } from '@/components/ui';
import { universityLink } from '@/lib/links';
import { defaultUniversity, universityOptions } from '@/lib/options';
import { useOverview } from '@/lib/overview';
import { Collaborations } from './collaborations';
import { UniversityProfile } from './university-profile';

export function UniversitiesView() {
  const overview = useOverview();
  const router = useRouter();
  const searchParams = useSearchParams();
  const options = useMemo(() => universityOptions(overview), [overview]);

  const requested = searchParams.get('universite');
  let university = defaultUniversity(overview);
  if (requested !== null && overview.universities.includes(requested)) university = requested;

  return (
    <>
      <PageHeader
        title="Üniversiteler"
        description="Bir üniversitenin hangi alanlarda öne çıktığını, kimlerin çalıştığını ve hangi üniversitelere benzediğini görün."
      />
      <div className="max-w-md">
        <Combobox
          label="Üniversite seç"
          placeholder="Üniversite adı yazın"
          options={options}
          selectedLabel={university}
          onSelect={(option) => router.replace(universityLink(option.value), { scroll: false })}
        />
      </div>
      <UniversityProfile key={university} university={university} />
      <Collaborations />
    </>
  );
}
