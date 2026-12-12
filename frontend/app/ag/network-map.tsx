'use client';

import { useEffect, useMemo, useRef, useState } from 'react';
import { Maximize, Minus, Plus } from 'lucide-react';
import { countDegrees, forceLayout, nodeRadius, type Point } from '@/lib/force-layout';
import { formatPercent } from '@/lib/text';
import type { Academic, NetworkEdge } from '@/lib/types';
import { placeLabels, type MapNode } from './labels';

interface View {
  scale: number;
  x: number;
  y: number;
}

const FIT: View = { scale: 1, x: 0, y: 0 };
const PADDING_X = 48;
const PADDING_Y = 40;
const DRAG_THRESHOLD = 5;

// Verilen noktayı ekranda sabit tutarak yakınlaştırır
function zoomAt(view: View, factor: number, x: number, y: number): View {
  const scale = Math.max(0.6, Math.min(6, view.scale * factor));
  const ratio = scale / view.scale;
  return { scale, x: x - (x - view.x) * ratio, y: y - (y - view.y) * ratio };
}

function edgeWidth(weight: number): number {
  return 0.6 + weight * 2.4;
}

function ZoomButton({
  label,
  hint,
  onClick,
  children,
}: {
  label: string;
  hint: string;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      aria-label={label}
      title={hint}
      onClick={onClick}
      className="grid size-10 place-items-center text-ink-soft transition-colors duration-150 first:rounded-l-lg last:rounded-r-lg hover:bg-person-soft hover:text-person"
    >
      {children}
    </button>
  );
}

function Legend() {
  return (
    <div className="flex flex-wrap items-center gap-x-6 gap-y-1.5 text-[0.8125rem] text-ink-soft">
      <span className="flex items-center gap-2">
        <svg width="44" height="20" viewBox="0 0 44 20" aria-hidden="true" className="fill-person">
          <circle cx="5" cy="10" r="4" />
          <circle cx="18" cy="10" r="6" />
          <circle cx="35" cy="10" r="9" />
        </svg>
        Bağlantı sayısı
      </span>
      <span className="flex items-center gap-2">
        <svg width="34" height="18" viewBox="0 0 34 18" aria-hidden="true" className="stroke-line-strong">
          <path d="M0 3h34" strokeWidth="1" />
          <path d="M0 9h34" strokeWidth="2" />
          <path d="M0 15h34" strokeWidth="3.5" />
        </svg>
        Benzerlik
      </span>
    </div>
  );
}

export function NetworkMap({
  academics,
  allEdges,
  edges,
  selectedId,
  onSelect,
}: {
  academics: Academic[];
  allEdges: NetworkEdge[];
  edges: NetworkEdge[];
  selectedId: string | null;
  onSelect: (id: string | null) => void;
}) {
  const svgRef = useRef<SVGSVGElement>(null);
  const [size, setSize] = useState({ width: 0, height: 0 });
  const [view, setView] = useState(FIT);
  const [dragged, setDragged] = useState<Record<string, Point>>({});
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const [activeEdge, setActiveEdge] = useState<NetworkEdge | null>(null);
  const [lastSelectedId, setLastSelectedId] = useState(selectedId);

  const pointers = useRef(new Map<number, Point>());
  const gesture = useRef({ nodeId: null as string | null, startX: 0, startY: 0, moved: false });

  // Yerleşim tüm bağlantılarla hesaplanır, zayıfları gizlemek haritayı oynatmaz
  const layout = useMemo(
    () => forceLayout(academics.map((academic) => academic.id), allEdges),
    [academics, allEdges]
  );
  const degrees = useMemo(() => countDegrees(edges), [edges]);

  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return;
    const observer = new ResizeObserver(() => {
      setSize({ width: svg.clientWidth, height: svg.clientHeight });
    });
    observer.observe(svg);

    // React'in onWheel'i passive olduğu için preventDefault burada çağrılıyor
    function handleWheel(event: WheelEvent) {
      if (!svg || (!event.ctrlKey && !event.metaKey)) return;
      event.preventDefault();
      const rect = svg.getBoundingClientRect();
      const delta = Math.max(-40, Math.min(40, event.deltaY));
      setView((current) =>
        zoomAt(current, Math.exp(-delta * 0.01), event.clientX - rect.left, event.clientY - rect.top)
      );
    }
    svg.addEventListener('wheel', handleWheel, { passive: false });
    return () => {
      observer.disconnect();
      svg.removeEventListener('wheel', handleWheel);
    };
  }, []);

  const innerWidth = Math.max(size.width - 2 * PADDING_X, 1);
  const innerHeight = Math.max(size.height - 2 * PADDING_Y, 1);
  const radiusScale = (size.width < 520 ? 0.7 : 1) * Math.min(1.5, Math.sqrt(view.scale));

  // Çok bağlantılı olanlar başta: hem isim önceliği hem klavye sırası
  const nodes: MapNode[] = [];
  const nodeById = new Map<string, MapNode>();
  const sorted = [...academics].sort((a, b) => (degrees.get(b.id) ?? 0) - (degrees.get(a.id) ?? 0));
  for (const academic of sorted) {
    const point = dragged[academic.id] ?? layout.get(academic.id) ?? { x: 0.5, y: 0.5 };
    const node = {
      id: academic.id,
      name: academic.full_name,
      radius: nodeRadius(degrees.get(academic.id) ?? 0) * radiusScale,
      x: (PADDING_X + point.x * innerWidth) * view.scale + view.x,
      y: (PADDING_Y + point.y * innerHeight) * view.scale + view.y,
    };
    nodes.push(node);
    nodeById.set(node.id, node);
  }

  // Listeden seçilen kişi görünen alanın dışındaysa harita baştan sığdırılır
  if (selectedId !== lastSelectedId) {
    setLastSelectedId(selectedId);
    const node = selectedId ? nodeById.get(selectedId) : undefined;
    if (node && (node.x < 0 || node.x > size.width || node.y < 0 || node.y > size.height)) setView(FIT);
  }

  let focusId = hoveredId ?? selectedId;
  if (focusId && !nodeById.has(focusId)) focusId = null;

  const strongIds = new Set<string>();
  if (focusId) {
    strongIds.add(focusId);
    for (const edge of edges) {
      if (edge.source === focusId) strongIds.add(edge.target);
      if (edge.target === focusId) strongIds.add(edge.source);
    }
  }

  const strongNodes = focusId ? nodes.filter((node) => strongIds.has(node.id)) : nodes;
  const labelNodes = focusId ? [...strongNodes] : nodes.slice(0, Math.round(16 * view.scale * view.scale));
  // Seçili ve üzerine gelinen kişi isim yerini ilk alır
  labelNodes.sort((a, b) => Number(b.id === focusId) - Number(a.id === focusId));
  const labels = placeLabels(labelNodes, strongNodes, [focusId], size.width, size.height);

  // Çok bağlantılı üniversitelerde çizgiler birikip daireleri kapatmasın
  const density = Math.min(1, Math.sqrt(160 / Math.max(edges.length, 1)));

  function pointerPosition(event: React.PointerEvent<SVGSVGElement>): Point {
    const rect = event.currentTarget.getBoundingClientRect();
    return { x: event.clientX - rect.left, y: event.clientY - rect.top };
  }

  function handlePointerDown(event: React.PointerEvent<SVGSVGElement>) {
    if (event.pointerType === 'mouse' && event.button !== 0) return;
    const position = pointerPosition(event);
    pointers.current.set(event.pointerId, position);
    const element = event.target as Element;
    const nodeId = element.closest('[data-node]')?.getAttribute('data-node') ?? null;
    if (pointers.current.size === 1) {
      gesture.current = { nodeId, startX: position.x, startY: position.y, moved: false };
    } else {
      gesture.current.nodeId = null;
      gesture.current.moved = true;
    }
  }

  function handlePointerMove(event: React.PointerEvent<SVGSVGElement>) {
    const previous = pointers.current.get(event.pointerId);
    if (!previous) return;
    if (event.buttons === 0) {
      pointers.current.delete(event.pointerId);
      return;
    }
    const position = pointerPosition(event);
    const current = gesture.current;
    if (!current.moved) {
      if (Math.hypot(position.x - current.startX, position.y - current.startY) < DRAG_THRESHOLD) return;
      current.moved = true;
      setActiveEdge(null);
    }
    event.currentTarget.setPointerCapture(event.pointerId);
    pointers.current.set(event.pointerId, position);

    if (pointers.current.size === 2) {
      // İki parmak: aradaki mesafe yakınlaştırır
      for (const [id, other] of pointers.current) {
        if (id === event.pointerId) continue;
        const before = Math.max(Math.hypot(previous.x - other.x, previous.y - other.y), 1);
        const after = Math.max(Math.hypot(position.x - other.x, position.y - other.y), 1);
        const middleX = (position.x + other.x) / 2;
        const middleY = (position.y + other.y) / 2;
        setView((old) => zoomAt(old, after / before, middleX, middleY));
      }
    } else if (current.nodeId) {
      const point = {
        x: ((position.x - view.x) / view.scale - PADDING_X) / innerWidth,
        y: ((position.y - view.y) / view.scale - PADDING_Y) / innerHeight,
      };
      const id = current.nodeId;
      setDragged((old) => ({ ...old, [id]: point }));
    } else {
      const dx = position.x - previous.x;
      const dy = position.y - previous.y;
      setView((old) => ({ ...old, x: old.x + dx, y: old.y + dy }));
    }
  }

  function handlePointerEnd(event: React.PointerEvent<SVGSVGElement>) {
    pointers.current.delete(event.pointerId);
  }

  function handleClick(event: React.MouseEvent<SVGSVGElement>) {
    // Sürüklemenin sonundaki tıklama seçim sayılmaz
    if (gesture.current.moved) {
      gesture.current.moved = false;
      return;
    }
    const element = event.target as Element;
    const nodeId = element.closest('[data-node]')?.getAttribute('data-node');
    if (nodeId) {
      setActiveEdge(null);
      onSelect(nodeId);
    } else if (!element.closest('[data-edge]')) {
      setActiveEdge(null);
      onSelect(null);
    }
  }

  function zoomBy(factor: number) {
    // Seçili kişi varsa yakınlaşırken ekrandan çıkmasın
    const center = (selectedId && nodeById.get(selectedId)) || { x: size.width / 2, y: size.height / 2 };
    setView((current) => zoomAt(current, factor, center.x, center.y));
  }

  function reset() {
    setView(FIT);
    setDragged({});
  }

  const tipEdge = activeEdge && edges.includes(activeEdge) ? activeEdge : null;
  const tipSource = tipEdge && nodeById.get(tipEdge.source);
  const tipTarget = tipEdge && nodeById.get(tipEdge.target);

  return (
    <div className="flex h-full flex-col">
      <div className="relative min-h-0 flex-1">
        <svg
          ref={svgRef}
          role="group"
          aria-label="Akademisyen ağı"
          className="absolute inset-0 size-full cursor-grab touch-pan-y select-none active:cursor-grabbing"
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerEnd}
          onPointerCancel={handlePointerEnd}
          onClick={handleClick}
        >
          {size.width > 0 && (
            <>
              <g aria-hidden="true">
                {edges.map((edge) => {
                  const source = nodeById.get(edge.source);
                  const target = nodeById.get(edge.target);
                  if (!source || !target) return null;
                  const strong = edge.source === focusId || edge.target === focusId;
                  const active = edge === tipEdge;
                  const ends = { x1: source.x, y1: source.y, x2: target.x, y2: target.y };
                  let opacity = (0.4 + edge.weight * 0.6) * density;
                  let color = 'stroke-line-strong';
                  if (focusId) opacity = strong ? 0.5 + edge.weight * 0.5 : 0.12 * density;
                  if (strong) color = 'stroke-person-mid';
                  if (active) {
                    opacity = 1;
                    color = 'stroke-field';
                  }
                  return (
                    <g
                      key={`${edge.source}-${edge.target}`}
                      data-edge
                      onPointerEnter={(event) => {
                        if (event.pointerType === 'mouse' && event.buttons === 0) setActiveEdge(edge);
                      }}
                      onPointerLeave={(event) => {
                        if (event.pointerType === 'mouse') setActiveEdge(null);
                      }}
                      onClick={() => setActiveEdge(edge)}
                    >
                      <line
                        {...ends}
                        strokeWidth={edgeWidth(edge.weight) + (active ? 1 : 0)}
                        strokeOpacity={opacity}
                        className={`transition-[stroke,stroke-opacity] duration-150 ${color}`}
                      />
                      {(!focusId || strong) && (
                        <line {...ends} stroke="transparent" strokeWidth="10" className="cursor-pointer" />
                      )}
                    </g>
                  );
                })}
              </g>

              {nodes.map((node) => {
                const selected = node.id === selectedId;
                const degree = degrees.get(node.id) ?? 0;
                const faded = focusId !== null && !strongIds.has(node.id);
                return (
                  <g
                    key={node.id}
                    data-node={node.id}
                    role="button"
                    tabIndex={0}
                    aria-pressed={selected}
                    aria-label={`${node.name}, ${degree} bağlantı`}
                    onPointerEnter={(event) => {
                      if (event.pointerType === 'mouse' && event.buttons === 0) setHoveredId(node.id);
                    }}
                    onPointerLeave={() => setHoveredId(null)}
                    onFocus={(event) => {
                      if (event.currentTarget.matches(':focus-visible')) setHoveredId(node.id);
                    }}
                    onBlur={() => setHoveredId(null)}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter' || event.key === ' ') {
                        event.preventDefault();
                        onSelect(node.id);
                      }
                    }}
                    className="group cursor-pointer outline-none"
                  >
                    <circle
                      cx={node.x}
                      cy={node.y}
                      r={node.radius + 4}
                      strokeWidth="2"
                      className={`fill-transparent group-focus-visible:stroke-person ${selected ? 'stroke-person' : ''}`}
                    />
                    <circle
                      cx={node.x}
                      cy={node.y}
                      r={node.radius}
                      strokeWidth="1.5"
                      className={`stroke-surface transition-opacity duration-150 ${
                        degree === 0 ? 'fill-person-mid' : 'fill-person'
                      } ${faded ? 'opacity-15' : ''}`}
                    />
                  </g>
                );
              })}

              <g aria-hidden="true" className="pointer-events-none">
                {labels.map((label) => (
                  <text
                    key={label.id}
                    x={label.x}
                    y={label.y}
                    textAnchor="middle"
                    dominantBaseline="central"
                    strokeWidth="4"
                    strokeLinejoin="round"
                    paintOrder="stroke"
                    className={`fill-ink stroke-surface text-[12px] ${
                      label.id === focusId ? 'font-bold' : 'font-medium'
                    }`}
                  >
                    {label.text}
                  </text>
                ))}
              </g>
            </>
          )}
        </svg>

        {tipEdge && tipSource && tipTarget && (
          <EdgeTip edge={tipEdge} source={tipSource} target={tipTarget} width={size.width} height={size.height} />
        )}
      </div>
      <div className="flex items-center justify-between gap-4 border-t border-line px-5 py-2.5">
        <Legend />
        <div className="flex shrink-0 divide-x divide-line rounded-lg border border-line-strong">
          <ZoomButton label="Yakınlaştır" hint="Ctrl ya da ⌘ ile kaydırarak da yakınlaşır" onClick={() => zoomBy(1.4)}>
            <Plus size={17} aria-hidden="true" />
          </ZoomButton>
          <ZoomButton label="Uzaklaştır" hint="Ctrl ya da ⌘ ile kaydırarak da uzaklaşır" onClick={() => zoomBy(1 / 1.4)}>
            <Minus size={17} aria-hidden="true" />
          </ZoomButton>
          <ZoomButton label="Haritayı sığdır" hint="Haritayı sığdır" onClick={reset}>
            <Maximize size={16} aria-hidden="true" />
          </ZoomButton>
        </div>
      </div>
    </div>
  );
}

// İki kişi arasındaki çizginin açıklaması
function EdgeTip({
  edge,
  source,
  target,
  width,
  height,
}: {
  edge: NetworkEdge;
  source: MapNode;
  target: MapNode;
  width: number;
  height: number;
}) {
  const tipWidth = 264;
  const middleX = (source.x + target.x) / 2;
  const middleY = (source.y + target.y) / 2;
  const left = Math.max(8, Math.min(width - tipWidth - 8, middleX - tipWidth / 2));
  // Haritanın alt yarısındaki çizgilerde kutu yukarı açılır
  const place = middleY > height / 2 ? { bottom: height - middleY + 14 } : { top: middleY + 14 };
  return (
    <div
      role="status"
      style={{ left, width: tipWidth, ...place }}
      className="pointer-events-none absolute z-10 rounded-lg border border-line bg-surface px-3.5 py-3 text-[0.8125rem] shadow-popover"
    >
      <p className="font-semibold">
        {source.name} ve {target.name}
      </p>
      <p className="mt-0.5 text-ink-soft">{formatPercent(edge.weight)} benzerlik, ortak alanlar:</p>
      <ul className="mt-1 text-field-deep">
        {edge.shared_fields.map((field) => (
          <li key={field}>{field}</li>
        ))}
      </ul>
    </div>
  );
}
