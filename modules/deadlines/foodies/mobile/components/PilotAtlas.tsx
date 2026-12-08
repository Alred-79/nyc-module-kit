import { useState } from 'react';
import { Linking, Pressable, StyleSheet, Text, View } from 'react-native';
import Svg, { G, Path, Text as MapText } from 'react-native-svg';
import { Minus, Plus, Navigation2, Ban, MapPin } from 'lucide-react-native';
import { atlasFor, type MapProps } from './atlasData';
export type { MapProps, MapPoint } from './atlasData';
type Label = [number, number, string, number];

// Geographic labels on the fixed pilot map. Coordinates are longitude, latitude.
const names: Record<string, Label[]> = {
  Midtown: [
    [-73.98358, 40.75361, 'BRYANT PARK', -24],
    [-73.9773, 40.75276, 'GRAND CENTRAL', 0],
    [-73.98186, 40.75303, 'NEW YORK PUBLIC LIBRARY', 0],
    [-73.98258, 40.75126, 'FIFTH AVE', -61],
    [-73.98496, 40.75117, 'W 38 ST', 29],
    [-73.98569, 40.7548, 'W 43 ST', 29],
    [-73.97724, 40.75168, 'E 42 ST', 29],
    [-73.97837, 40.74943, 'PARK AVE', -61],
    [-73.98114, 40.75533, 'W 45 ST', 29],
    [-73.97881, 40.75388, 'MADISON AVE', -61],
  ],
  'Downtown Brooklyn': [
    [-73.9903, 40.6927, 'BOROUGH HALL', 0],
    [-73.9867, 40.6907, 'FULTON ST', 12],
    [-73.9899, 40.6885, 'ATLANTIC AVE', 25],
  ],
  'Long Island City': [
    [-73.9513, 40.7444, 'LONG ISLAND CITY', 0],
    [-73.9513, 40.7417, '50 AVE', 12],
    [-73.9478, 40.7416, 'HUNTERS POINT', 0],
  ],
  'Mott Haven': [
    [-73.9225, 40.8103, 'MOTT HAVEN', 0],
    [-73.9241, 40.8096, 'E 138 ST', 33],
  ],
  'St. George': [
    [-74.0785, 40.6427, 'ST. GEORGE', 0],
    [-74.073, 40.6444, 'UPPER BAY', 0],
  ],
};
const paper = '#ede8dc',
  ink = '#283722',
  red = '#c53a2a';

export default function PilotAtlas({ points, selectedId, onSelect }: MapProps) {
  const [[width, height], setSize] = useState([600, 350]);
  const [zoom, setZoom] = useState(1);
  const hasHealth = points.some(
    (p) => p.legal_status !== 'blocked' && p.health?.score != null
  );
  const [area, atlas] = atlasFor(points);
  const project = (lng: number, lat: number) => [
    (lng - atlas.center[0]) * atlas.mx,
    (atlas.center[1] - lat) * 111320,
  ];
  const extent = points.map((p) => project(p.longitude, p.latitude));
  const halfWidth = Math.max(385, ...extent.map(([x]) => Math.abs(x)));
  const halfHeight = Math.max(165, ...extent.map(([, y]) => Math.abs(y)));
  const scale =
    Math.min(width / (halfWidth * 2 + 170), height / (halfHeight * 2 + 120)) *
    zoom;
  const screen = (lng: number, lat: number) => {
    const [x, y] = project(lng, lat);
    return [width / 2 + x * scale, height / 2 + y * scale];
  };
  return (
    <View
      style={s.sheet}
      onLayout={({ nativeEvent: { layout } }) => {
        if (
          layout.width > 0 &&
          layout.height > 0 &&
          (width !== layout.width || height !== layout.height)
        )
          setSize([layout.width, layout.height]);
      }}
    >
      <Svg width="100%" height="100%" viewBox={`0 0 ${width} ${height}`}>
        <G transform={`translate(${width / 2} ${height / 2}) scale(${scale})`}>
          <Path
            d={atlas.buildings}
            fill="#ddd6c7"
            stroke="#cbc3b3"
            strokeWidth="0.9"
          />
          <Path
            d={atlas.streets}
            fill="none"
            stroke="#cbc9be"
            strokeWidth="15"
            strokeLinejoin="round"
          />
          <Path
            d={atlas.streets}
            fill="none"
            stroke="#fffdf5"
            strokeWidth="12"
            strokeLinejoin="round"
          />
          <Path
            d={atlas.parks}
            fill="#b9d7a4"
            stroke="#9db98c"
            strokeWidth="1.5"
            fillRule="evenodd"
          />
        </G>
        {(names[area] || []).map(([lng, lat, label, angle]) => {
          const [x, y] = screen(lng, lat);
          const landmark =
            label.includes('PARK') ||
            label.includes('CENTRAL') ||
            label.includes('LIBRARY');
          if (label.includes('LIBRARY') && width < 520) return null;
          return (
            <MapText
              key={label}
              x={x}
              y={y}
              transform={`rotate(${angle} ${x} ${y})`}
              textAnchor="middle"
              fill={landmark ? '#496239' : '#6e7462'}
              fontSize={landmark ? 9 : 8}
              fontWeight="bold"
              letterSpacing={landmark ? 1.1 : 0.7}
            >
              {label}
            </MapText>
          );
        })}
      </Svg>
      {points.map((p) => {
        const [x, y] = screen(p.longitude, p.latitude);
        const blocked = p.legal_status === 'blocked';
        const active = selectedId === p.id;
        return (
          <Pressable
            key={p.id}
            accessibilityRole="button"
            accessibilityLabel={`Show ${p.name}`}
            accessibilityState={{ selected: active }}
            onPress={() => onSelect(p.id)}
            style={[
              s.pinTarget,
              { left: x - 22, top: y - 39, zIndex: active ? 2 : 1 },
            ]}
          >
            <View
              style={[
                s.pin,
                {
                  backgroundColor: blocked ? '#f4d99c' : active ? red : ink,
                  borderColor: blocked ? ink : active ? red : ink,
                },
              ]}
            >
              {blocked ? (
                <Ban size={16} color={ink} strokeWidth={2.2} />
              ) : p.health?.score != null ? (
                <Text style={[s.pinText, { color: '#fff' }]}>
                  {Math.round(p.health.score)}
                </Text>
              ) : (
                <MapPin size={15} color="#fff" />
              )}
            </View>
            <View
              style={[
                s.tip,
                { borderTopColor: active && !blocked ? red : ink },
              ]}
            />
            <View style={s.dot} />
          </Pressable>
        );
      })}
      {points
        .filter((p) => p.id === selectedId)
        .map((p) => {
          const [x, y] = screen(p.longitude, p.latitude);
          if (x < 0 || x > width || y < 0 || y > height) return null;
          const sales =
            p.legal_status === 'blocked'
              ? null
              : p.sales_estimate?.gross_usd_per_minute;
          const labelWidth = Math.min(
            width - 12,
            Math.max(102, p.name.length * 7.1 + 19)
          );
          return (
            <View
              key={p.id}
              pointerEvents="none"
              style={{
                position: 'absolute',
                left: Math.max(
                  5,
                  Math.min(width - labelWidth - 5, x - labelWidth / 2)
                ),
                top:
                  y > (sales != null ? 87 : 72)
                    ? y - (sales != null ? 83 : 68)
                    : y + 7,
                width: labelWidth,
                alignItems: 'center',
                zIndex: 3,
              }}
            >
              <View
                style={{
                  borderWidth: 1,
                  borderColor: '#cbc4b7',
                  borderRadius: 6,
                  paddingHorizontal: 7,
                  paddingVertical: 3,
                  alignItems: 'center',
                  backgroundColor: '#fffdf9',
                }}
              >
                <Text
                  numberOfLines={1}
                  style={{ fontFamily: 'DMBold', fontSize: 12, color: ink }}
                >
                  {p.name}
                </Text>
                {sales != null && (
                  <Text
                    style={{ fontFamily: 'DMBold', color: red, fontSize: 11 }}
                  >
                    {'$' + sales.toFixed(2) + '/min modeled'}
                  </Text>
                )}
              </View>
            </View>
          );
        })}
      <View style={s.north} pointerEvents="none">
        <Navigation2 size={14} fill={ink} color={ink} />
        <Text style={s.small}>N</Text>
      </View>
      {hasHealth && (
        <View pointerEvents="none" style={s.legend}>
          <Text style={{ fontFamily: 'DMBold', color: ink, fontSize: 11 }}>
            Pins · health / 100
          </Text>
        </View>
      )}
      <View style={s.controls}>
        {[1, -1].map((step) => (
          <Pressable
            key={step}
            accessibilityRole="button"
            accessibilityLabel={step === 1 ? 'Zoom in' : 'Zoom out'}
            disabled={step === 1 ? zoom >= 1.6 : zoom <= 0.8}
            onPress={() =>
              setZoom((z) =>
                Math.max(
                  0.8,
                  Math.min(1.6, Math.round((z + step * 0.2) * 10) / 10)
                )
              )
            }
            style={s.control}
          >
            {step === 1 ? (
              <Plus color={ink} size={18} />
            ) : (
              <Minus color={ink} size={18} />
            )}
          </Pressable>
        ))}
      </View>
      <View style={s.scale} pointerEvents="none">
        <Text style={s.small}>100 m</Text>
        <View
          style={{
            width: 100 * scale,
            borderWidth: 1,
            borderTopWidth: 0,
            height: 4,
            borderColor: ink,
          }}
        />
      </View>
      <Text
        accessibilityRole="link"
        onPress={() =>
          Linking.openURL('https://data.cityofnewyork.us/d/inkn-q76z')
        }
        style={s.credit}
      >
        NYC Open Data · Street basemap
      </Text>
    </View>
  );
}
const s = StyleSheet.create({
  sheet: {
    flex: 1,
    width: '100%',
    minHeight: 100,
    backgroundColor: paper,
    overflow: 'hidden',
    position: 'relative',
  },
  pinTarget: {
    position: 'absolute',
    width: 44,
    height: 44,
    alignItems: 'center',
    justifyContent: 'flex-start',
  },
  pin: {
    width: 32,
    height: 32,
    borderWidth: 2,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  pinText: { fontWeight: '900', fontSize: 13, fontVariant: ['tabular-nums'] },
  tip: {
    marginTop: -2,
    width: 0,
    height: 0,
    borderLeftWidth: 5,
    borderRightWidth: 5,
    borderTopWidth: 8,
    borderLeftColor: 'transparent',
    borderRightColor: 'transparent',
    borderTopColor: ink,
  },
  dot: { width: 4, height: 4, borderRadius: 2, backgroundColor: ink },
  north: {
    position: 'absolute',
    left: 12,
    top: 12,
    alignItems: 'center',
    paddingHorizontal: 5,
    paddingVertical: 3,
    backgroundColor: '#f7f7e9e8',
    borderRadius: 4,
  },
  small: { fontSize: 9, color: ink, fontWeight: '700' },
  legend: {
    position: 'absolute',
    top: 12,
    left: 47,
    paddingHorizontal: 8,
    paddingVertical: 5,
    borderRadius: 5,
    borderWidth: 1,
    borderColor: '#c6c7b7',
    backgroundColor: '#fffdf9f2',
  },
  controls: {
    position: 'absolute',
    right: 12,
    top: 12,
    backgroundColor: '#fafbef',
    borderWidth: 1,
    borderColor: '#a6af97',
    borderRadius: 6,
    overflow: 'hidden',
  },
  control: {
    alignItems: 'center',
    justifyContent: 'center',
    width: 34,
    height: 34,
  },
  scale: {
    position: 'absolute',
    bottom: 9,
    left: 12,
    alignItems: 'center',
    backgroundColor: '#f7f7e9dc',
    paddingHorizontal: 4,
    paddingVertical: 1,
  },
  credit: {
    position: 'absolute',
    bottom: 5,
    right: 5,
    backgroundColor: '#f7f7e9ed',
    fontSize: 9,
    color: '#444f3c',
    paddingHorizontal: 3,
  },
});
