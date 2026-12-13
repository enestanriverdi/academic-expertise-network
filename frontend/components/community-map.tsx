'use client';

import { useMemo } from 'react';
import { formatNumber } from '@/lib/text';
import type { Community } from '@/lib/types';
import { placeCommunities } from '@/lib/community-layout';

// Uzun alan adını haritaya sığacak iki satıra böler
function splitLabel(text: string): string[] {
  const words = text.split(' ');
  const lines = [''];
  for (const word of words) {
    const current = lines[lines.length - 1];
    if (current !== '' && current.length + word.length > 17) lines.push(word);
    else lines[lines.length - 1] = `${current} ${word}`.trim();
  }
  if (lines.length > 2) return [lines[0], `${lines[1]}…`];
  return lines;
}

// Her nokta bir akademisyen, her küme bir topluluk
export function CommunityMap({
  communities,
  selectedId,
  onSelect,
  stretch = 1.35,
  className = '',
}: {
  communities: Community[];
  selectedId: number;
  onSelect: (id: number) => void;
  stretch?: number;
  className?: string;
}) {
  const placed = useMemo(() => placeCommunities(communities, stretch), [communities, stretch]);

  let minX = 0;
  let maxX = 0;
  let minY = 0;
  let maxY = 0;
  for (const item of placed) {
    minX = Math.min(minX, item.x - item.radius);
    maxX = Math.max(maxX, item.x + item.radius);
    minY = Math.min(minY, item.y - item.radius);
    maxY = Math.max(maxY, item.y + item.radius);
  }
  const viewBox = `${minX - 8} ${minY - 8} ${maxX - minX + 16} ${maxY - minY + 16}`;

  return (
    <svg viewBox={viewBox} role="group" aria-label="Topluluk haritası" className={className}>
      {placed.map((item) => {
        const { community, x, y, radius } = item;
        const selected = community.community_id === selectedId;
        const lines = splitLabel(community.top_fields[0] ?? '');
        return (
          <g
            key={community.community_id}
            role="button"
            tabIndex={0}
            aria-pressed={selected}
            aria-label={`${community.top_fields[0]}, ${formatNumber(community.size)} akademisyen`}
            onClick={() => onSelect(community.community_id)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                onSelect(community.community_id);
              }
            }}
            className="group cursor-pointer outline-none"
          >
            <circle
              cx={x}
              cy={y}
              r={radius + 4}
              className={`transition-colors duration-150 group-focus-visible:stroke-person ${
                selected ? 'fill-person-soft stroke-person' : 'fill-transparent group-hover:fill-person-soft'
              }`}
              strokeWidth="1.5"
            />
            <path
              d={item.dots}
              className={`transition-colors duration-150 ${selected ? 'fill-person' : 'fill-person-mid'}`}
            />
            {radius > 44 && (
              <text
                x={x}
                y={y - (lines.length - 1) * 7}
                textAnchor="middle"
                dominantBaseline="central"
                className="pointer-events-none fill-ink stroke-surface text-[13px] font-bold"
                strokeWidth="5"
                strokeLinejoin="round"
                paintOrder="stroke"
              >
                {lines.map((line, index) => (
                  <tspan key={line} x={x} dy={index === 0 ? 0 : 15}>
                    {line}
                  </tspan>
                ))}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}
