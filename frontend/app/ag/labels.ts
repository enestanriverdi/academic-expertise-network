import type { Point } from '@/lib/force-layout';

export interface MapNode extends Point {
  id: string;
  name: string;
  radius: number;
}

export interface Label extends Point {
  id: string;
  text: string;
}

interface Box {
  left: number;
  right: number;
  top: number;
  bottom: number;
}

const CHAR_WIDTH = 6.2;
const LINE_HEIGHT = 15;

function boxAt(x: number, y: number, text: string): Box {
  const half = (text.length * CHAR_WIDTH) / 2;
  return { left: x - half, right: x + half, top: y - LINE_HEIGHT / 2, bottom: y + LINE_HEIGHT / 2 };
}

function boxesOverlap(a: Box, b: Box): boolean {
  return a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
}

function isFree(box: Box, ownId: string, taken: Box[], obstacles: MapNode[], width: number, height: number) {
  if (box.left < 4 || box.right > width - 4 || box.top < 4 || box.bottom > height - 4) return false;
  for (const other of taken) {
    if (boxesOverlap(box, other)) return false;
  }
  for (const node of obstacles) {
    if (node.id === ownId) continue;
    const r = node.radius;
    const around = { left: node.x - r, right: node.x + r, top: node.y - r, bottom: node.y + r };
    if (boxesOverlap(box, around)) return false;
  }
  return true;
}

// İsimleri önem sırasıyla yerleştirir, sığmayan isim yazılmaz.
// requiredIds içindekiler (seçili ve üzerine gelinen kişi) her durumda yazılır.
export function placeLabels(
  ordered: MapNode[],
  obstacles: MapNode[],
  requiredIds: (string | null)[],
  width: number,
  height: number
): Label[] {
  const labels: Label[] = [];
  const taken: Box[] = [];
  for (const node of ordered) {
    const half = (node.name.length * CHAR_WIDTH) / 2;
    const gap = node.radius + 10;
    const spots: Point[] = [
      { x: node.x, y: node.y + gap },
      { x: node.x, y: node.y - gap },
      { x: node.x + node.radius + half + 5, y: node.y },
      { x: node.x - node.radius - half - 5, y: node.y },
    ];
    let spot = spots.find((item) =>
      isFree(boxAt(item.x, item.y, node.name), node.id, taken, obstacles, width, height)
    );
    if (!spot && requiredIds.includes(node.id)) {
      const x = Math.max(half + 4, Math.min(width - half - 4, node.x));
      spot = { x, y: node.y + gap > height - 12 ? node.y - gap : node.y + gap };
    }
    if (!spot) continue;
    labels.push({ id: node.id, text: node.name, x: spot.x, y: spot.y });
    taken.push(boxAt(spot.x, spot.y, node.name));
  }
  return labels;
}
