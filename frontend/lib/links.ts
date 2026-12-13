// Sayfalar arası bağlantılar tek yerde dursun diye burada üretiliyor
export function academicLink(id: string): string {
  return `/akademisyen?id=${encodeURIComponent(id)}`;
}

export function fieldLink(field: string): string {
  return `/alanlar?alan=${encodeURIComponent(field)}`;
}

export function universityLink(university: string): string {
  return `/universiteler?universite=${encodeURIComponent(university)}`;
}

export function advisorLink(field: string): string {
  return `/danisman?alan=${encodeURIComponent(field)}`;
}

export function directoryLink(university: string): string {
  return `/akademisyenler?universite=${encodeURIComponent(university)}`;
}

export function networkLink(university: string, academicId?: string): string {
  let link = `/ag?universite=${encodeURIComponent(university)}`;
  if (academicId) link += `&kisi=${encodeURIComponent(academicId)}`;
  return link;
}

export function pathLink(startId: string, endId?: string): string {
  let link = `/yol?baslangic=${encodeURIComponent(startId)}`;
  if (endId) link += `&bitis=${encodeURIComponent(endId)}`;
  return link;
}
