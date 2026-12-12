'use client';

import type { ComponentProps, ReactNode } from 'react';
import Link from 'next/link';
import { ChevronDown, RotateCw } from 'lucide-react';
import { fieldLink } from '@/lib/links';

export type EntityKind = 'person' | 'field' | 'uni';

const MARK_COLORS = {
  person: 'fill-person',
  field: 'fill-field',
  uni: 'fill-uni',
};

// Akademisyen daire, alan kare, üniversite altıgen: renk ayırt edilemese de şekil anlatır
export function EntityMark({ kind, size = 10 }: { kind: EntityKind; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 10 10"
      aria-hidden="true"
      className={`shrink-0 ${MARK_COLORS[kind]}`}
    >
      {kind === 'person' && <circle cx="5" cy="5" r="4.5" />}
      {kind === 'field' && <rect x="0.8" y="0.8" width="8.4" height="8.4" rx="1.6" />}
      {kind === 'uni' && <path d="M5 0 9.5 2.5v5L5 10 0.5 7.5v-5Z" />}
    </svg>
  );
}

type ButtonVariant = 'primary' | 'secondary' | 'ghost';
type ButtonSize = 'md' | 'sm';

function buttonClass(variant: ButtonVariant, size: ButtonSize): string {
  let style =
    'inline-flex shrink-0 items-center justify-center gap-2 rounded-lg font-semibold whitespace-nowrap ' +
    'transition-[background-color,border-color,color,transform] duration-150 ease-out active:scale-[0.98] ' +
    'disabled:pointer-events-none disabled:opacity-50 ';
  style += size === 'md' ? 'h-10 px-4 text-sm ' : 'h-8 px-3 text-[0.8125rem] ';
  if (variant === 'primary') {
    style += 'bg-person text-white hover:bg-person-deep';
  } else if (variant === 'secondary') {
    style += 'border border-line-strong bg-surface text-ink hover:border-person hover:text-person';
  } else {
    style += 'text-person hover:bg-person-soft';
  }
  return style;
}

interface ButtonLook {
  variant?: ButtonVariant;
  size?: ButtonSize;
}

export function Button({
  variant = 'primary',
  size = 'md',
  className = '',
  ...rest
}: ButtonLook & ComponentProps<'button'>) {
  return <button type="button" className={`${buttonClass(variant, size)} ${className}`} {...rest} />;
}

export function ButtonLink({
  variant = 'primary',
  size = 'md',
  className = '',
  ...rest
}: ButtonLook & ComponentProps<typeof Link>) {
  return <Link className={`${buttonClass(variant, size)} ${className}`} {...rest} />;
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
}) {
  return (
    <header className="mb-7 flex flex-wrap items-end justify-between gap-x-8 gap-y-4">
      <div className="max-w-2xl">
        <h1 className="text-[1.75rem] leading-tight font-bold tracking-[-0.02em]">{title}</h1>
        {description && <p className="mt-2 text-pretty text-ink-soft">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </header>
  );
}

// Beyaz içerik yüzeyi. İç içe Panel kullanılmaz, içeride çizgiyle ayrılır.
export function Panel({ className = '', children }: { className?: string; children: ReactNode }) {
  return (
    <section className={`rounded-xl border border-line bg-surface shadow-raised ${className}`}>
      {children}
    </section>
  );
}

export function SectionTitle({ children, note }: { children: ReactNode; note?: ReactNode }) {
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
      <h2 className="text-[1.0625rem] font-semibold tracking-[-0.01em]">{children}</h2>
      {note && <span className="text-[0.8125rem] text-ink-soft">{note}</span>}
    </div>
  );
}

export function FieldTag({ field, highlighted = false }: { field: string; highlighted?: boolean }) {
  const colors = highlighted
    ? 'bg-field-soft text-field-deep hover:bg-field hover:text-ink'
    : 'bg-page text-ink-soft ring-1 ring-line ring-inset hover:text-field-deep hover:ring-field';
  return (
    <Link
      href={fieldLink(field)}
      className={`inline-block rounded-md px-2 py-0.5 text-[0.8125rem] transition-colors duration-150 ${colors}`}
    >
      {field}
    </Link>
  );
}

const BAR_COLORS = {
  person: 'bg-person',
  field: 'bg-field',
  uni: 'bg-uni',
};

// ratio 0-1 arası, çubuğun doluluk oranı
export function Bar({ ratio, kind }: { ratio: number; kind: EntityKind }) {
  const width = Math.max(1, Math.min(100, ratio * 100));
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-sand" aria-hidden="true">
      <div
        className={`animate-bar h-full rounded-full ${BAR_COLORS[kind]}`}
        style={{ width: `${width}%` }}
      />
    </div>
  );
}

export function Select({
  label,
  className = '',
  children,
  ...rest
}: { label: string } & ComponentProps<'select'>) {
  return (
    <div className={`relative ${className}`}>
      <select
        aria-label={label}
        className="h-10 w-full appearance-none truncate rounded-lg border border-line-strong bg-surface pr-9 pl-3 text-sm transition-colors duration-150 hover:border-person"
        {...rest}
      >
        {children}
      </select>
      <ChevronDown
        size={16}
        aria-hidden="true"
        className="pointer-events-none absolute top-3 right-3 text-ink-soft"
      />
    </div>
  );
}

export function Segmented<T extends string>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T;
  options: { value: T; label: string }[];
  onChange: (value: T) => void;
}) {
  return (
    <div role="group" aria-label={label} className="inline-flex rounded-lg bg-sand p-1">
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={option.value === value}
          onClick={() => onChange(option.value)}
          className={`h-8 rounded-md px-3 text-sm font-semibold transition-colors duration-150 ${
            option.value === value ? 'bg-surface text-ink shadow-raised' : 'text-ink-soft hover:text-ink'
          }`}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

export function Skeleton({ className = '' }: { className?: string }) {
  return <div aria-hidden="true" className={`animate-pulse rounded-md bg-sand ${className}`} />;
}

export function SkeletonRows({ count = 6 }: { count?: number }) {
  const rows = Array.from({ length: count }, (_, index) => index);
  return (
    <div role="status" className="space-y-4">
      <span className="sr-only">Yükleniyor</span>
      {rows.map((row) => (
        <Skeleton key={row} className="h-9" />
      ))}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="px-6 py-12 text-center">
      <p className="font-semibold">{title}</p>
      {children && <div className="mx-auto mt-1 max-w-md text-sm text-ink-soft">{children}</div>}
    </div>
  );
}

export function ErrorState({ onRetry, children }: { onRetry: () => void; children?: ReactNode }) {
  return (
    <div role="alert" className="flex flex-wrap items-center justify-between gap-4 rounded-lg bg-danger-soft px-5 py-4">
      <div className="text-sm text-danger">
        {children ?? 'Veri alınamadı. API sunucusunun çalıştığından emin olup yeniden deneyin.'}
      </div>
      <Button variant="secondary" size="sm" onClick={onRetry}>
        <RotateCw size={14} aria-hidden="true" />
        Yeniden dene
      </Button>
    </div>
  );
}
