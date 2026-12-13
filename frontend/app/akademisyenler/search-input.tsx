'use client';

import { useEffect, useState } from 'react';
import { Search } from 'lucide-react';

// Yazılan metin burada tutulur, adrese kısa bir beklemeden sonra yazılır.
// Böylece hızlı yazarken harf kaybolmaz ve tablo her harfte yeniden çizilmez.
export function SearchInput({ value, onChange }: { value: string; onChange: (text: string) => void }) {
  const [text, setText] = useState(value);
  const [sentText, setSentText] = useState(value);
  const [lastValue, setLastValue] = useState(value);

  if (value !== lastValue) {
    setLastValue(value);
    // Adres bizim dışımızda değiştiyse (geri tuşu, filtre temizleme) kutuyu ona uydur
    if (value !== sentText) {
      setText(value);
      setSentText(value);
    }
  }

  useEffect(() => {
    if (text === sentText) return;
    const timer = setTimeout(() => {
      setSentText(text);
      onChange(text);
    }, 200);
    return () => clearTimeout(timer);
  }, [text, sentText, onChange]);

  return (
    <div className="relative">
      <Search size={16} aria-hidden="true" className="pointer-events-none absolute top-3 left-3 text-ink-soft" />
      <input
        type="text"
        aria-label="İsim, üniversite veya alan ara"
        placeholder="İsim, üniversite veya alan ara"
        autoComplete="off"
        value={text}
        onChange={(event) => setText(event.target.value)}
        className="h-10 w-full rounded-lg border border-line-strong bg-surface pr-3 pl-9 text-sm transition-colors duration-150 hover:border-person"
      />
    </div>
  );
}
