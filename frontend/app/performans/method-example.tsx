import { EntityMark } from '@/components/ui';

const PEOPLE = [
  { name: 'Ayşe', fields: ['Topic Modeling'] },
  { name: 'Bora', fields: ['AI in Cancer Detection'] },
  { name: 'Cem', fields: ['Topic Modeling', 'Semantic Web and Ontologies'] },
  { name: 'Derya', fields: ['AI in Cancer Detection'] },
  { name: 'Elif', fields: ['Topic Modeling'] },
];

const CELL = 34;
const LABEL_WIDTH = 46;

function hasSharedField(first: string[], second: string[]): boolean {
  for (const field of first) {
    if (second.includes(field)) return true;
  }
  return false;
}

// Her kare bir akademisyen çifti, dolu kareler yöntemin karşılaştırdığı çiftler
function PairGrid({ onlyShared }: { onlyShared: boolean }) {
  const cells = [];
  let checkedCount = 0;
  for (let row = 1; row < PEOPLE.length; row++) {
    for (let column = 0; column < row; column++) {
      const checked = !onlyShared || hasSharedField(PEOPLE[row].fields, PEOPLE[column].fields);
      if (checked) checkedCount += 1;
      let color = 'fill-surface stroke-line-strong';
      if (checked) color = onlyShared ? 'fill-person stroke-person' : 'fill-ink-soft stroke-ink-soft';
      cells.push(
        <rect
          key={`${row}-${column}`}
          x={LABEL_WIDTH + column * CELL + 2}
          y={(row - 1) * CELL + 2}
          width={CELL - 4}
          height={CELL - 4}
          rx="4"
          className={color}
        />
      );
    }
  }

  const gridHeight = (PEOPLE.length - 1) * CELL;
  const width = LABEL_WIDTH + gridHeight + 4;
  return (
    <div className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-3">
      <svg width={width} height={gridHeight + 22} aria-hidden="true" className="shrink-0">
        {cells}
        {PEOPLE.slice(1).map((person, index) => (
          <text key={person.name} x="0" y={index * CELL + CELL / 2 + 4} className="fill-ink-soft text-[12px]">
            {person.name}
          </text>
        ))}
        {PEOPLE.slice(0, -1).map((person, index) => (
          <text
            key={person.name}
            x={LABEL_WIDTH + index * CELL + CELL / 2}
            y={gridHeight + 16}
            textAnchor="middle"
            className="fill-ink-soft text-[12px]"
          >
            {person.name}
          </text>
        ))}
      </svg>
      <p className="text-sm">
        <strong className="block text-[1.375rem] leading-tight font-bold tabular-nums">
          {checkedCount} karşılaştırma
        </strong>
        <span className="text-ink-soft">{cells.length} olası çift içinden</span>
      </p>
    </div>
  );
}

export function MethodExample() {
  return (
    <div className="mt-4 grid gap-x-10 gap-y-8 border-t border-line pt-5 md:grid-cols-2 xl:grid-cols-3">
      <div className="md:col-span-2 xl:col-span-1">
        <h3 className="font-semibold">Beş kişilik örnek</h3>
        <p className="mt-1 text-sm text-pretty text-ink-soft">
          Amaç, en az bir ortak alanı olan çiftleri bulup aralarına bağlantı koymak.
        </p>
        <ul className="mt-3 space-y-2 text-sm">
          {PEOPLE.map((person) => (
            <li key={person.name} className="flex items-baseline gap-2.5">
              <EntityMark kind="person" />
              <span className="w-12 shrink-0 font-medium">{person.name}</span>
              <span className="text-ink-soft">{person.fields.join(', ')}</span>
            </li>
          ))}
        </ul>
      </div>
      <div>
        <h3 className="font-semibold">Tüm çiftler</h3>
        <p className="mt-1 text-sm text-pretty text-ink-soft">
          Herkesi herkesle karşılaştırır. Kişi sayısı iki katına çıkınca iş yaklaşık dört katına çıkar, O(N²).
        </p>
        <PairGrid onlyShared={false} />
      </div>
      <div>
        <h3 className="font-semibold">Ters dizin (inverted index)</h3>
        <p className="mt-1 text-sm text-pretty text-ink-soft">
          Önce her alanda kimlerin çalıştığını listeler, sonra yalnızca aynı listede olanları karşılaştırır.
        </p>
        <PairGrid onlyShared />
      </div>
    </div>
  );
}
