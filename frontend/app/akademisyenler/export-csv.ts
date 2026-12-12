import type { Academic } from '@/lib/types';

function csvCell(value: string): string {
  return `"${value.replaceAll('"', '""')}"`;
}

export function exportCsv(academics: Academic[]) {
  const lines = ['Ad,Üniversite,Bölüm,Çalışma alanları'];
  for (const academic of academics) {
    const cells = [
      csvCell(academic.full_name),
      csvCell(academic.university),
      csvCell(academic.department),
      csvCell(academic.fields.join('; ')),
    ];
    lines.push(cells.join(','));
  }
  // Baştaki BOM, Excel'in Türkçe karakterleri doğru açması için
  const blob = new Blob(['﻿' + lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = 'akademisyenler.csv';
  link.click();
  URL.revokeObjectURL(url);
}
