'use client';

import Link from 'next/link';
import { EntityMark } from '@/components/ui';
import { academicLink, fieldLink } from '@/lib/links';
import { useOverview } from '@/lib/overview';
import type { PathStep } from '@/lib/types';

// Daha uzun yollar yan yana sığmadığı için hep alt alta çizilir
const MAX_HORIZONTAL_STEPS = 7;

function StepMark({ step }: { step: PathStep }) {
  if (step.type === 'field') return <EntityMark kind="field" size={26} />;
  return <EntityMark kind="person" size={32} />;
}

function StepText({ step }: { step: PathStep }) {
  const { academics } = useOverview();
  if (step.type === 'field') {
    return (
      <Link href={fieldLink(step.id)} className="block text-sm text-field-deep hover:underline">
        {step.label}
      </Link>
    );
  }
  const academic = academics.find((item) => item.id === step.id);
  return (
    <>
      <Link
        href={academicLink(step.id)}
        className="block font-semibold transition-colors duration-150 hover:text-person hover:underline"
      >
        {step.label}
      </Link>
      {academic && <span className="block text-[0.8125rem] text-ink-soft">{academic.university}</span>}
    </>
  );
}

function HorizontalChain({ steps }: { steps: PathStep[] }) {
  return (
    <ol className="flex px-4 py-10">
      {steps.map((step, index) => (
        <li key={step.id} className="relative min-w-0 flex-1 px-2 text-center">
          {index > 0 && (
            <span aria-hidden="true" className="absolute top-[15px] right-1/2 h-0.5 w-full bg-line-strong" />
          )}
          <span className="relative z-10 mb-3 flex h-8 items-center justify-center">
            <StepMark step={step} />
          </span>
          <StepText step={step} />
        </li>
      ))}
    </ol>
  );
}

function VerticalChain({ steps }: { steps: PathStep[] }) {
  return (
    <ol className="px-5 py-7 sm:px-7">
      {steps.map((step, index) => (
        <li key={step.id} className="relative flex items-center gap-4 py-2">
          {index > 0 && (
            <span aria-hidden="true" className="absolute top-0 bottom-1/2 left-[15px] w-0.5 bg-line-strong" />
          )}
          {index < steps.length - 1 && (
            <span aria-hidden="true" className="absolute top-1/2 bottom-0 left-[15px] w-0.5 bg-line-strong" />
          )}
          <span className="relative flex size-8 shrink-0 items-center justify-center">
            <StepMark step={step} />
          </span>
          <div className="min-w-0">
            <StepText step={step} />
          </div>
        </li>
      ))}
    </ol>
  );
}

export function PathChain({ steps }: { steps: PathStep[] }) {
  if (steps.length > MAX_HORIZONTAL_STEPS) return <VerticalChain steps={steps} />;
  return (
    <div className="@container">
      <div className="hidden @4xl:block">
        <HorizontalChain steps={steps} />
      </div>
      <div className="@4xl:hidden">
        <VerticalChain steps={steps} />
      </div>
    </div>
  );
}
