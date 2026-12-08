import React from 'react';
import { Pressable, View } from 'react-native';
import { Check } from 'lucide-react-native';
import { Field, T, theme, row } from './ui';
import { demoShift, type Profile } from '../lib/types';
export const boroughs = [
  'All boroughs',
  'Manhattan',
  'Brooklyn',
  'Queens',
  'Bronx',
  'Staten Island',
  'Unknown',
];
export function Choices({
  label,
  options,
  value,
  onChange,
}: {
  label: string;
  options: string[];
  value: string;
  onChange: (v: string) => void;
}) {
  return (
    <View style={{ gap: 6 }}>
      <T style={{ fontFamily: 'DMBold', fontSize: 13 }}>{label}</T>
      <View style={{ ...row, gap: 6, flexWrap: 'wrap' }}>
        {options.map((v) => (
          <Pressable
            key={v}
            accessibilityRole="radio"
            accessibilityState={{ checked: v === value }}
            onPress={() => onChange(v)}
            style={({ pressed }) => [
              {
                ...row,
                gap: 5,
                minHeight: 36,
                paddingHorizontal: 10,
                borderRadius: 7,
                borderWidth: 1,
                borderColor: v === value ? '#83985b' : theme.line,
                backgroundColor: v === value ? theme.pale : theme.paper,
                opacity: pressed ? 0.7 : 1,
              },
            ]}
          >
            {v === value && <Check size={13} color={theme.green} />}
            <T
              style={{
                fontSize: 12,
                color: theme.ink,
                fontFamily: v === value ? 'DMBold' : 'DMSans',
              }}
            >
              {v}
            </T>
          </Pressable>
        ))}
      </View>
    </View>
  );
}
export function initialProfile(
  demo: boolean,
  profile?: Partial<Profile> | null
): Profile {
  const def = demo
    ? demoShift
    : {
        cuisine: '',
        menu: '',
        price_band: '',
        vehicle: 'Truck',
        permit_borough: 'Unknown',
        permit_category: 'Unknown',
        service_hours: '',
      };
  return Object.fromEntries(
    [
      'cuisine',
      'menu',
      'price_band',
      'vehicle',
      'permit_borough',
      'permit_category',
      'service_hours',
    ].map((k) => [k, profile?.[k as keyof Profile] ?? def[k as keyof Profile]])
  ) as Profile;
}
export function OperatorFields({
  data,
  onChange,
}: {
  data: Profile;
  onChange: (d: Profile) => void;
}) {
  const set = (k: keyof Profile) => (v: string) =>
    onChange({ ...data, [k]: v });
  return (
    <View style={{ gap: 13 }}>
      <Field
        label="What cuisine do you sell?"
        value={data.cuisine}
        onChange={set('cuisine')}
        placeholder="e.g. Vegetarian"
      />
      <Field
        label="What’s on your menu?"
        value={data.menu}
        onChange={set('menu')}
        placeholder="e.g. Rice bowls and seasonal sides"
      />
      <View style={{ ...row, alignItems: 'flex-start', flexWrap: 'wrap' }}>
        <Field
          label="Typical price range"
          value={data.price_band}
          onChange={set('price_band')}
          placeholder="e.g. $10–15"
        />
        <Field
          label="Usual service hours"
          value={data.service_hours || ''}
          onChange={set('service_hours')}
          placeholder="e.g. 11:00–15:00"
        />
      </View>
      <Choices
        label="What kind of unit do you operate?"
        value={data.vehicle}
        onChange={set('vehicle')}
        options={['Truck', 'Cart', 'Trailer', 'Other']}
      />
      <Choices
        label="Which boroughs does your permit cover?"
        value={data.permit_borough}
        onChange={set('permit_borough')}
        options={boroughs}
      />
      <Field
        label="What permit category is listed on your permit?"
        value={data.permit_category}
        onChange={set('permit_category')}
        placeholder="Enter category or Unknown"
        help="Use the category only. Leave out names and permit numbers."
      />
    </View>
  );
}
