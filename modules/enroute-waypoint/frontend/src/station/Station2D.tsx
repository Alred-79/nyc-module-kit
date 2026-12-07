import { legendFor, LEGEND, hhmm, type Level, type StationModel } from "./model";

const ROWS: { level: Level; label: string; y: number }[] = [
  { level: "street", label: "Street", y: 34 },
  { level: "mezzanine", label: "Mezzanine", y: 104 },
  { level: "platform", label: "Platforms", y: 174 },
];
const yOf = (l: Level) => ROWS.find((r) => r.level === l)?.y ?? 104;

/**
 * 2D version of the station layer: a side view with the station's levels as bands and each
 * elevator as a shaft between the levels it serves, coloured by what we know. Plain SVG, no map.
 */
export function Station2D({ model }: { model: StationModel }) {
  if (model.unknown) return null;
  const n = model.elevators.length;
  const left = 92;
  const width = Math.max(320, left + n * 54 + 16);
  const col = (i: number) => left + 24 + i * 54;
  return (
    <figure className="station-2d">
      <svg viewBox={`0 0 ${width} 250`} role="img" aria-label={`Side view of ${model.station} with ${n} elevators`}>
        {ROWS.map((r) => (
          <g key={r.level}>
            <rect x={0} y={r.y - 22} width={width} height={44} rx={8} className={`band band-${r.level}`} />
            <text x={10} y={r.y + 5} className="band-label">
              {r.label}
            </text>
          </g>
        ))}
        {model.elevators.map((e, i) => {
          const a = yOf(e.from);
          const b = yOf(e.to);
          const top = Math.min(a, b);
          const h = Math.max(Math.abs(a - b), 14);
          const color = legendFor(e.status).color;
          return (
            <g key={e.id} aria-label={`${e.id}: ${e.serving} ${legendFor(e.status).label}`}>
              <rect x={col(i) - 9} y={top - 7} width={18} height={h + 14} rx={9} fill={color} />
              <circle cx={col(i)} cy={a} r={4} fill="#fff" />
              <circle cx={col(i)} cy={b} r={4} fill="#fff" />
              <text x={col(i)} y={226} textAnchor="middle" className="shaft-id">
                {e.id}
              </text>
              <text x={col(i)} y={241} textAnchor="middle" className="shaft-lines">
                {e.lines}
              </text>
            </g>
          );
        })}
      </svg>
      <figcaption>
        <ul className="legend">
          {LEGEND.filter((l) => model.elevators.some((e) => e.status === l.key)).map((l) => (
            <li key={l.key}>
              <span className="swatch" style={{ background: l.color }} aria-hidden />
              {l.label}
            </li>
          ))}
        </ul>
        <span className="fine">Unofficial summary of public records · MTA data as of {hhmm(model.asOf)}</span>
      </figcaption>
    </figure>
  );
}
