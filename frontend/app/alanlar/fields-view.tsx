'use client';

import { useEffect, useMemo, useRef } from 'react';
import { useSearchParams } from 'next/navigation';
import { ArrowLeft } from 'lucide-react';
import { ButtonLink, PageHeader } from '@/components/ui';
import { countFields } from '@/lib/fields';
import { useOverview } from '@/lib/overview';
import { FieldDetail } from './field-detail';
import { FieldList } from './field-list';

export function FieldsView() {
  const overview = useOverview();
  const searchParams = useSearchParams();
  const fields = useMemo(() => countFields(overview), [overview]);

  const requested = searchParams.get('alan');
  const hasSelection = requested !== null && overview.fields.includes(requested);
  const selected = hasSelection ? requested : fields[0].field;

  // Uzun listenin altından alan seçilince ayrıntının başına döner
  const previous = useRef(requested);
  useEffect(() => {
    if (requested !== null && requested !== previous.current) window.scrollTo(0, 0);
    previous.current = requested;
  }, [requested]);

  // Dar ekranda liste ve ayrıntı yan yana sığmıyor: alan seçiliyse sadece ayrıntı görünür
  return (
    <>
      <div className={hasSelection ? 'hidden lg:block' : ''}>
        <PageHeader
          title="Çalışma alanları"
          description="Bir alan seçerek o alanda kimlerin çalıştığını ve hangi üniversitelerde yoğunlaştığını görün."
        />
      </div>
      {hasSelection && (
        <ButtonLink href="/alanlar" variant="ghost" className="mb-4 -ml-4 lg:hidden">
          <ArrowLeft size={16} aria-hidden="true" />
          Tüm çalışma alanları
        </ButtonLink>
      )}
      <div className="grid gap-x-10 lg:grid-cols-[20rem_minmax(0,1fr)] lg:items-start xl:grid-cols-[23rem_minmax(0,1fr)]">
        <div className={`min-w-0 lg:sticky lg:top-9 ${hasSelection ? 'hidden lg:block' : ''}`}>
          <FieldList fields={fields} selected={selected} hasSelection={hasSelection} />
        </div>
        <div className={`min-w-0 ${hasSelection ? '' : 'hidden lg:block'}`}>
          <FieldDetail key={selected} field={selected} />
        </div>
      </div>
    </>
  );
}
