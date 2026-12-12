import type { FieldCount, Overview } from './types';

// Her alanın akademisyen sayısı, çoktan aza
export function countFields(overview: Overview): FieldCount[] {
  const counts = new Map<string, number>();
  for (const field of overview.fields) counts.set(field, 0);
  for (const academic of overview.academics) {
    for (const field of academic.fields) counts.set(field, (counts.get(field) ?? 0) + 1);
  }
  const result: FieldCount[] = [];
  for (const [field, count] of counts) result.push({ field, count });
  return result.sort((a, b) => b.count - a.count || a.field.localeCompare(b.field, 'en'));
}
