// Aramada büyük/küçük harf ve Türkçe karakter farkını yok sayar: "cicek" -> "Çiçek"
export function normalize(text: string): string {
  return text
    .toLocaleLowerCase('tr')
    .replaceAll('ı', 'i')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '');
}

export function formatNumber(value: number, digits = 0): string {
  return value.toLocaleString('tr-TR', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function compareNames(a: string, b: string): number {
  return a.localeCompare(b, 'tr');
}

// 0.5904 -> "%59"
export function formatPercent(ratio: number): string {
  return `%${Math.round(ratio * 100)}`;
}
