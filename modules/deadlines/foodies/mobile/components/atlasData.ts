import atlases from '../assets/atlas.json';
export type MapPoint = {
  id: string;
  name: string;
  latitude: number;
  longitude: number;
  legal_status?: string;
  rank?: number | null;
  health?: { score: number | null };
  sales_estimate?: { gross_usd_per_minute: number | null };
};
export type MapProps = {
  points: MapPoint[];
  selectedId?: string;
  onSelect: (id: string) => void;
};
export type Atlas = (typeof atlases)['Midtown'];
export function atlasFor(points: MapPoint[]): [string, Atlas] {
  const p = points[0];
  if (!p) return ['Midtown', atlases.Midtown];
  const distance = (c: number[]) =>
    (c[0] - p.longitude) ** 2 + (c[1] - p.latitude) ** 2;
  return Object.entries(atlases).sort(
    ([, a], [, b]) => distance(a.center) - distance(b.center)
  )[0];
}
