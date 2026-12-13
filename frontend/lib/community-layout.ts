import type { Community } from './types';

export interface PlacedCommunity {
  community: Community;
  x: number;
  y: number;
  radius: number;
  dots: string;
}

const DOT_GAP = 7.2;
const DOT_RADIUS = 2.5;
const GOLDEN_ANGLE = Math.PI * (3 - Math.sqrt(5));

// Akademisyen başına bir nokta. Noktalar ayçiçeği dizilimiyle daireye dağıtılır.
function dotPath(cx: number, cy: number, count: number): string {
  let path = '';
  for (let i = 0; i < count; i++) {
    const distance = DOT_GAP * 0.56 * Math.sqrt(i + 0.5);
    const x = (cx + distance * Math.cos(i * GOLDEN_ANGLE) - DOT_RADIUS).toFixed(1);
    const y = (cy + distance * Math.sin(i * GOLDEN_ANGLE)).toFixed(1);
    const r = DOT_RADIUS;
    path += `M${x} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0`;
  }
  return path;
}

function overlaps(x: number, y: number, radius: number, placed: PlacedCommunity[]): boolean {
  for (const other of placed) {
    if (Math.hypot(x - other.x, y - other.y) < radius + other.radius + 14) return true;
  }
  return false;
}

// Büyükten küçüğe, merkezden dışa doğru sarmal üzerinde ilk boş yere koyar.
// stretch, haritayı enine yayar (1 = yuvarlak).
export function placeCommunities(communities: Community[], stretch: number): PlacedCommunity[] {
  const sorted = [...communities].sort((a, b) => b.size - a.size);
  const placed: PlacedCommunity[] = [];
  for (const community of sorted) {
    const radius = DOT_GAP * 0.56 * Math.sqrt(community.size) + DOT_RADIUS;
    let x = 0;
    let y = 0;
    let step = 0;
    while (overlaps(x, y, radius, placed)) {
      step += 1;
      const angle = step * 0.15;
      x = step * 0.35 * stretch * Math.cos(angle);
      y = step * 0.35 * Math.sin(angle);
    }
    placed.push({ community, x, y, radius, dots: dotPath(x, y, community.size) });
  }
  return placed;
}
