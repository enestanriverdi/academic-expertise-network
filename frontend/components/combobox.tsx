'use client';

import { useId, useMemo, useRef, useState } from 'react';
import { Search } from 'lucide-react';
import { normalize } from '@/lib/text';
import { EntityMark, type EntityKind } from './ui';

export interface ComboOption {
  value: string;
  label: string;
  hint?: string;
  kind: EntityKind;
}

const MAX_RESULTS = 40;

// Uzun listelerde yazarak seçim yapmak için. selectedLabel, kutu kapalıyken görünen metindir.
export function Combobox({
  label,
  placeholder,
  options,
  selectedLabel = '',
  onSelect,
  large = false,
}: {
  label: string;
  placeholder: string;
  options: ComboOption[];
  selectedLabel?: string;
  onSelect: (option: ComboOption) => void;
  large?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const listId = useId();

  const searchable = useMemo(
    () => options.map((option) => ({ option, text: normalize(option.label) })),
    [options]
  );

  // Aranan metinle başlayanlar önce, içinde geçenler sonra gelir
  const results = useMemo(() => {
    const text = normalize(query.trim());
    const starting: ComboOption[] = [];
    const containing: ComboOption[] = [];
    for (const item of searchable) {
      if (item.text.startsWith(text)) starting.push(item.option);
      else if (item.text.includes(text)) containing.push(item.option);
    }
    return starting.concat(containing).slice(0, MAX_RESULTS);
  }, [searchable, query]);

  function close() {
    setOpen(false);
    setQuery('');
    setActiveIndex(0);
  }

  function choose(option: ComboOption) {
    onSelect(option);
    close();
    inputRef.current?.blur();
  }

  function moveTo(index: number) {
    if (results.length === 0) return;
    const next = (index + results.length) % results.length;
    setActiveIndex(next);
    document.getElementById(`${listId}-${next}`)?.scrollIntoView({ block: 'nearest' });
  }

  function handleKeyDown(event: React.KeyboardEvent) {
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      if (open) moveTo(activeIndex + 1);
      else setOpen(true);
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      if (open) moveTo(activeIndex - 1);
    } else if (event.key === 'Enter' && open && results[activeIndex]) {
      event.preventDefault();
      choose(results[activeIndex]);
    } else if (event.key === 'Escape') {
      close();
      inputRef.current?.blur();
    }
  }

  return (
    <div className="relative w-full">
      <Search
        size={large ? 20 : 16}
        aria-hidden="true"
        className={`pointer-events-none absolute text-ink-soft ${large ? 'top-[18px] left-4' : 'top-3 left-3'}`}
      />
      <input
        ref={inputRef}
        type="text"
        role="combobox"
        aria-label={label}
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={open && results.length > 0 ? `${listId}-${activeIndex}` : undefined}
        autoComplete="off"
        placeholder={open && selectedLabel ? selectedLabel : placeholder}
        value={open ? query : selectedLabel}
        onFocus={() => setOpen(true)}
        onClick={() => setOpen(true)}
        onBlur={close}
        onChange={(event) => {
          setQuery(event.target.value);
          setActiveIndex(0);
          setOpen(true);
        }}
        onKeyDown={handleKeyDown}
        className={`w-full truncate border border-line-strong bg-surface transition-colors duration-150 hover:border-person ${
          large ? 'h-14 rounded-xl pr-4 pl-12 text-base shadow-raised' : 'h-10 rounded-lg pr-3 pl-9 text-sm'
        }`}
      />
      {open && (
        <ul
          id={listId}
          role="listbox"
          aria-label={label}
          // Kaydırılabilir liste Tab sırasına girmesin
          tabIndex={-1}
          // Listeye basınca input odağı kaybedip listeyi kapatmasın
          onMouseDown={(event) => event.preventDefault()}
          className="animate-in absolute z-30 mt-1.5 max-h-80 w-full overflow-y-auto rounded-xl border border-line bg-surface p-1.5 shadow-popover"
        >
          {results.length === 0 && (
            <li className="px-3 py-4 text-sm text-ink-soft">“{query}” için sonuç yok.</li>
          )}
          {results.map((option, index) => (
            <li
              key={`${option.kind}-${option.value}`}
              id={`${listId}-${index}`}
              role="option"
              aria-selected={index === activeIndex}
              onMouseMove={() => setActiveIndex(index)}
              onClick={() => choose(option)}
              className={`flex cursor-pointer items-center gap-2.5 rounded-lg px-3 py-2 text-sm ${
                index === activeIndex ? 'bg-sand' : ''
              }`}
            >
              <EntityMark kind={option.kind} />
              <span className="min-w-0 truncate font-medium">{option.label}</span>
              {option.hint && (
                <span className="ml-auto max-w-[45%] shrink-0 truncate text-[0.8125rem] text-ink-soft">
                  {option.hint}
                </span>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
