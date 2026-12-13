import type { NetworkEdge } from './types';

export interface Point {
  x: number;
  y: number;
}

const WIDTH = 760;
const HEIGHT = 560;
const ITERATIONS = 320;

export function countDegrees(edges: NetworkEdge[]): Map<string, number> {
  const degrees = new Map<string, number>();
  for (const edge of edges) {
    degrees.set(edge.source, (degrees.get(edge.source) ?? 0) + 1);
    degrees.set(edge.target, (degrees.get(edge.target) ?? 0) + 1);
  }
  return degrees;
}

export function nodeRadius(degree: number): number {
  return 4.5 + 2 * Math.sqrt(degree);
}

// Noktaları verilen genişlik ve yüksekliği dolduracak şekilde yayar
function fitToBox(points: Point[], width: number, height: number) {
  const xs = points.map((point) => point.x);
  const ys = points.map((point) => point.y);
  const minX = Math.min(...xs);
  const minY = Math.min(...ys);
  const spanX = Math.max(...xs) - minX;
  const spanY = Math.max(...ys) - minY;
  for (const point of points) {
    point.x = spanX === 0 ? width / 2 : ((point.x - minX) / spanX) * width;
    point.y = spanY === 0 ? height / 2 : ((point.y - minY) / spanY) * height;
  }
}

// Üst üste binen daireleri birbirinden uzaklaştırır
function separate(points: Point[], radii: number[]) {
  for (let round = 0; round < 60; round++) {
    for (let i = 0; i < points.length; i++) {
      for (let j = i + 1; j < points.length; j++) {
        const dx = points[i].x - points[j].x;
        const dy = points[i].y - points[j].y;
        const distance = Math.max(Math.hypot(dx, dy), 0.1);
        const overlap = radii[i] + radii[j] + 12 - distance;
        if (overlap <= 0) continue;
        const moveX = ((dx / distance) * overlap) / 2;
        const moveY = ((dy / distance) * overlap) / 2;
        points[i].x += moveX;
        points[i].y += moveY;
        points[j].x -= moveX;
        points[j].y -= moveY;
      }
    }
  }
}

// Fruchterman-Reingold yerleşimi. Rastgelelik yok, aynı veri hep aynı haritayı verir.
// Sonuç 0-1 arasındadır, böylece harita her ekran boyutuna yayılabilir.
export function forceLayout(ids: string[], edges: NetworkEdge[]): Map<string, Point> {
  const degrees = countDegrees(edges);
  const indexes = new Map<string, number>();
  const points: Point[] = [];
  const radii: number[] = [];
  for (let i = 0; i < ids.length; i++) {
    const angle = (2 * Math.PI * i) / ids.length;
    indexes.set(ids[i], i);
    radii.push(nodeRadius(degrees.get(ids[i]) ?? 0));
    points.push({ x: WIDTH * 0.35 * Math.cos(angle), y: HEIGHT * 0.35 * Math.sin(angle) });
  }

  const k = Math.sqrt((WIDTH * HEIGHT) / Math.max(ids.length, 1)) * 0.6;
  for (let step = 0; step < ITERATIONS; step++) {
    const moves: Point[] = points.map(() => ({ x: 0, y: 0 }));

    for (let i = 0; i < points.length; i++) {
      for (let j = i + 1; j < points.length; j++) {
        const dx = points[i].x - points[j].x;
        const dy = points[i].y - points[j].y;
        const distance = Math.max(Math.hypot(dx, dy), 1);
        const push = (k * k) / distance;
        moves[i].x += (dx / distance) * push;
        moves[i].y += (dy / distance) * push;
        moves[j].x -= (dx / distance) * push;
        moves[j].y -= (dy / distance) * push;
      }
      // Merkeze hafif çekim, kopuk grupların uzaklaşmasını önler
      moves[i].x -= points[i].x * 0.7;
      moves[i].y -= points[i].y;
    }

    for (const edge of edges) {
      const i = indexes.get(edge.source);
      const j = indexes.get(edge.target);
      if (i === undefined || j === undefined) continue;
      const dx = points[i].x - points[j].x;
      const dy = points[i].y - points[j].y;
      const distance = Math.max(Math.hypot(dx, dy), 1);
      // Çok bağlantılı kişilerde çekim bölünür, yoksa kalabalık gruplar tek noktaya çöker
      const crowd = Math.min(degrees.get(edge.source) ?? 1, degrees.get(edge.target) ?? 1);
      const pull = ((distance * distance) / k) * ((0.6 + edge.weight) / Math.pow(crowd, 0.8));
      moves[i].x -= (dx / distance) * pull;
      moves[i].y -= (dy / distance) * pull;
      moves[j].x += (dx / distance) * pull;
      moves[j].y += (dy / distance) * pull;
    }

    const limit = 30 * (1 - step / ITERATIONS);
    for (let i = 0; i < points.length; i++) {
      const length = Math.max(Math.hypot(moves[i].x, moves[i].y), 0.01);
      points[i].x += (moves[i].x / length) * Math.min(length, limit);
      points[i].y += (moves[i].y / length) * Math.min(length, limit);
    }
  }

  const positions = new Map<string, Point>();
  if (points.length === 0) return positions;
  fitToBox(points, WIDTH, HEIGHT);
  separate(points, radii);
  fitToBox(points, 1, 1);
  for (let i = 0; i < ids.length; i++) positions.set(ids[i], points[i]);
  return positions;
}
