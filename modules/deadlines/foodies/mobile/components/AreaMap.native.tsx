import { useMemo, useState } from 'react';
import { Linking, Text, View } from 'react-native';
import {
  Camera,
  Map,
  Marker,
  type StyleSpecification,
} from '@maplibre/maplibre-react-native';
import PilotAtlas from './PilotAtlas';
import { atlasFor, type Atlas, type MapProps } from './atlasData';

// The same meter-grid paths drive the web drawing and MapLibre's offline GeoJSON sources.
function localStyle(atlas: Atlas): StyleSpecification {
  const sources: StyleSpecification['sources'] = {};
  for (const name of ['buildings', 'streets', 'parks'] as const) {
    const paths = atlas[name]
      .split('M')
      .filter(Boolean)
      .map((path) => {
        const coords = path
          .replace('Z', '')
          .split(' ')
          .map((pair) => {
            const [x, y] = pair.split(',').map(Number);
            return [
              atlas.center[0] + x / atlas.mx,
              atlas.center[1] - y / 111320,
            ];
          });
        if (name !== 'streets') coords.push(coords[0]);
        return coords;
      });
    sources[name] = {
      type: 'geojson',
      data: {
        type: 'Feature',
        properties: {},
        geometry:
          name === 'streets'
            ? { type: 'MultiLineString', coordinates: paths }
            : {
                type: 'MultiPolygon',
                coordinates: paths.map((ring) => [ring]),
              },
      },
    };
  }
  return {
    version: 8,
    sources,
    layers: [
      {
        id: 'paper',
        type: 'background',
        paint: { 'background-color': '#ede8dc' },
      },
      {
        id: 'buildings',
        type: 'fill',
        source: 'buildings',
        paint: { 'fill-color': '#ddd6c7', 'fill-outline-color': '#b6bca6' },
      },
      {
        id: 'streets',
        type: 'line',
        source: 'streets',
        paint: {
          'line-width': [
            'interpolate',
            ['exponential', 2],
            ['zoom'],
            13,
            1.4,
            18,
            44.8,
          ],
          'line-color': '#fbfaed',
        },
      },
      {
        id: 'parks',
        type: 'fill',
        source: 'parks',
        paint: { 'fill-color': '#b9d7a4', 'fill-outline-color': '#91b374' },
      },
    ],
  };
}

export default function AreaMap(props: MapProps) {
  const [onlineFailed, setOnlineFailed] = useState(false);
  const [offlineFailed, setOfflineFailed] = useState(false);
  const key = process.env.EXPO_PUBLIC_LOCATION_MAP_KEY;
  const remote = Boolean(key) && !onlineFailed;
  const [area, atlas] = atlasFor(props.points);
  const style = useMemo(
    () =>
      remote
        ? `https://maps.geo.us-east-2.amazonaws.com/v2/styles/Standard/descriptor?key=${encodeURIComponent(key!)}`
        : localStyle(atlas),
    [key, remote, atlas]
  );
  if (offlineFailed || !props.points.length) return <PilotAtlas {...props} />;
  const xs = props.points.map((p) => p.longitude),
    ys = props.points.map((p) => p.latitude);
  const bounds: [number, number, number, number] = [
    Math.min(...xs) - 0.001,
    Math.min(...ys) - 0.001,
    Math.max(...xs) + 0.001,
    Math.max(...ys) + 0.001,
  ];
  return (
    <View style={{ flex: 1 }}>
      <Map
        key={area + String(remote)}
        mapStyle={style}
        style={{ flex: 1 }}
        onDidFailLoadingMap={() =>
          remote ? setOnlineFailed(true) : setOfflineFailed(true)
        }
      >
        <Camera
          initialViewState={{
            bounds,
            padding: { left: 28, top: 32, right: 28, bottom: 32 },
          }}
        />
        {props.points.map((p, i) => (
          <Marker
            key={p.id}
            id={p.id}
            lngLat={[p.longitude, p.latitude]}
            onPress={() => props.onSelect(p.id)}
          >
            <View
              accessible
              accessibilityLabel={`Show ${p.name}`}
              style={{
                height: 34,
                minWidth: 34,
                borderRadius: 17,
                justifyContent: 'center',
                alignItems: 'center',
                borderWidth: 2,
                borderColor: '#283722',
                backgroundColor:
                  p.legal_status === 'blocked'
                    ? '#f4d99c'
                    : p.id === props.selectedId
                      ? '#c53a2a'
                      : '#fff',
              }}
            >
              <Text style={{ color: '#283722', fontWeight: '800' }}>
                {p.legal_status === 'blocked'
                  ? '×'
                  : p.rank === null
                    ? '?'
                    : (p.rank ?? i + 1)}
              </Text>
            </View>
          </Marker>
        ))}
      </Map>
      {!remote && (
        <Text
          accessibilityRole="link"
          onPress={() =>
            Linking.openURL('https://data.cityofnewyork.us/d/inkn-q76z')
          }
          style={{
            position: 'absolute',
            top: 6,
            left: 6,
            fontSize: 10,
            color: '#283722',
            backgroundColor: '#f7f7e9ed',
          }}
        >
          NYC Open Data · Offline atlas
        </Text>
      )}
    </View>
  );
}
