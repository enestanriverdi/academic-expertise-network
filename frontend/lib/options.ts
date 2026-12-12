import type { ComboOption } from '@/components/combobox';
import type { Overview } from './types';

const DEFAULT_UNIVERSITY = 'Bursa Teknik Üniversitesi';

export function defaultUniversity(overview: Overview): string {
  if (overview.universities.includes(DEFAULT_UNIVERSITY)) return DEFAULT_UNIVERSITY;
  return overview.universities[0] ?? '';
}

export function academicOptions(overview: Overview): ComboOption[] {
  return overview.academics.map((academic) => ({
    value: academic.id,
    label: academic.full_name,
    hint: academic.university,
    kind: 'person',
  }));
}

export function fieldOptions(overview: Overview): ComboOption[] {
  return overview.fields.map((field) => ({ value: field, label: field, kind: 'field' }));
}

export function universityOptions(overview: Overview): ComboOption[] {
  return overview.universities.map((name) => ({ value: name, label: name, kind: 'uni' }));
}
