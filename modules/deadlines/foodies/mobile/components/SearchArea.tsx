import { useRef, useState } from 'react';
import { View } from 'react-native';
import { MapPin, Search } from 'lucide-react-native';
import { useWorkspace } from '../lib/workspace';
import type { Shift } from '../lib/types';
import { Button, Field, Notice, T, errorText, row, theme } from './ui';

export type SearchScope = Pick<
  Shift,
  'area' | 'latitude' | 'longitude' | 'radius_m'
>;
type Address = { label: string; latitude: number; longitude: number };
export function isNycCoordinate(latitude: number, longitude: number) {
  return (
    Number.isFinite(latitude) &&
    Number.isFinite(longitude) &&
    latitude >= 40.49 &&
    latitude <= 40.92 &&
    longitude >= -74.26 &&
    longitude <= -73.7
  );
}
export function SearchArea({
  scope,
  onApply,
  disabled = false,
  editOnly = false,
  onRadiusChange,
  onQueryChange,
}: {
  scope: SearchScope;
  onApply: (scope: SearchScope) => Promise<void> | void;
  disabled?: boolean;
  editOnly?: boolean;
  onRadiusChange?: (radius: string) => void;
  onQueryChange?: (dirty: boolean) => void;
}) {
  const w = useWorkspace();
  const [query, setQuery] = useState(''),
    [radius, setRadius] = useState(String(scope.radius_m));
  const [matches, setMatches] = useState<Address[]>([]),
    [busy, setBusy] = useState(false);
  const [err, setErr] = useState(''),
    [note, setNote] = useState('');
  const sequence = useRef(0);
  const clean = query.trim();
  const coordinates = /^(-?\d+(?:\.\d+)?)\s*[,;]\s*(-?\d+(?:\.\d+)?)$/.exec(
    clean
  );
  const action =
    clean && !coordinates
      ? 'Find address'
      : editOnly
        ? 'Set search area'
        : 'Find locations';
  async function submit(match?: Address) {
    const id = ++sequence.current;
    setErr('');
    setNote('');
    setBusy(true);
    try {
      const metres = Number(radius);
      if (!Number.isInteger(metres) || metres < 100 || metres > 3000)
        throw Error('Enter a search radius between 100 and 3,000 metres.');
      if (!match && clean && !coordinates) {
        if (/^[\d.,;\s-]+$/.test(clean))
          throw Error('Enter latitude and longitude separated by a comma.');
        if (clean.length < 3 || clean.length > 120)
          throw Error(
            'Enter a New York City address between 3 and 120 characters.'
          );
        const found = await w.request<{ results: Address[] }>(
          '/v1/location-search?q=' + encodeURIComponent(clean)
        );
        if (sequence.current !== id) return;
        setMatches(found.results);
        setNote(
          found.results.length
            ? 'Choose the address to use as your search center.'
            : 'No NYC address matched. Include a street number and borough, or enter coordinates.'
        );
        return;
      }
      const coordinatesScope = match
        ? {
            area: match.label,
            latitude: match.latitude,
            longitude: match.longitude,
          }
        : coordinates
          ? {
              area: 'Custom search center',
              latitude: Number(coordinates[1]),
              longitude: Number(coordinates[2]),
            }
          : scope;
      if (
        coordinatesScope.latitude != null &&
        !isNycCoordinate(
          coordinatesScope.latitude,
          coordinatesScope.longitude ?? NaN
        )
      )
        throw Error('Choose coordinates inside the New York City search area.');
      await onApply({
        latitude: coordinatesScope.latitude,
        longitude: coordinatesScope.longitude,
        area: coordinatesScope.area.slice(0, 100),
        radius_m: metres,
      });
      if (sequence.current !== id) return;
      setQuery('');
      onQueryChange?.(false);
      setMatches([]);
      if (editOnly) setNote('Search center set for this shift.');
    } catch (e) {
      if (sequence.current === id) setErr(errorText(e));
    } finally {
      if (sequence.current === id) setBusy(false);
    }
  }
  return (
    <View style={{ gap: 8 }}>
      <View style={{ ...row, alignItems: 'flex-end', flexWrap: 'wrap' }}>
        <View style={{ flexGrow: 3, flexBasis: 235 }}>
          <Field
            label="NYC address or coordinates"
            placeholder="e.g. 200 Broadway, Manhattan"
            value={query}
            onChange={(q) => {
              ++sequence.current;
              setQuery(q);
              onQueryChange?.(!!q.trim());
              setMatches([]);
              setNote('');
              setErr('');
              setBusy(false);
            }}
            onSubmit={() => {
              if (!busy && !disabled) void submit();
            }}
          />
        </View>
        <View style={{ flexGrow: 1, flexBasis: 120, maxWidth: 180 }}>
          <Field
            label="Radius (metres)"
            keyboardType="numeric"
            value={radius}
            onChange={(v) => {
              setRadius(v);
              onRadiusChange?.(v);
            }}
          />
        </View>
        <Button
          icon={Search}
          variant="dark"
          disabled={disabled || busy}
          onPress={() => void submit()}
        >
          {busy ? w.stage || 'Searching…' : action}
        </Button>
      </View>
      <T style={{ fontSize: 12, color: theme.muted }}>
        Current center · {scope.area}
        {scope.latitude != null && scope.longitude != null
          ? ' · ' +
            scope.latitude.toFixed(5) +
            ', ' +
            scope.longitude.toFixed(5)
          : ''}{' '}
        · {scope.radius_m.toLocaleString()} m
      </T>
      {!!err && <Notice>{err}</Notice>}
      {!!note && <T style={{ fontSize: 12, color: theme.secondary }}>{note}</T>}
      {matches.map((m) => (
        <Button
          small
          key={m.label + m.latitude + m.longitude}
          icon={MapPin}
          disabled={disabled || busy}
          onPress={() => void submit(m)}
        >
          {m.label}
        </Button>
      ))}
    </View>
  );
}
