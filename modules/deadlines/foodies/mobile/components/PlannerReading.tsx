import React, { useState } from 'react';
import { Pressable, View } from 'react-native';
import { ChevronDown, ChevronUp } from 'lucide-react-native';
import type { PlannerSource } from '../lib/types';
import { T, card, row, theme } from './ui';

export function SourceLine({ source }: { source?: PlannerSource }) {
  const label =
    source?.source === 'bedrock'
      ? ['Amazon Bedrock', source.model_id, source.region]
          .filter(Boolean)
          .join(' · ')
      : source?.source === 'fixture'
        ? 'Fixture replay'
        : source?.source === 'fallback'
          ? 'Evidence summary · Model fallback'
          : 'Source unavailable for this response';
  return <T style={{ fontSize: 12, color: theme.muted }}>{label}</T>;
}

export function PlannerReading({
  text,
  source,
}: {
  text?: string;
  source?: PlannerSource;
}) {
  const [open, setOpen] = useState(false);
  if (!text) return null;
  const Icon = open ? ChevronUp : ChevronDown;
  return (
    <View style={{ ...card, padding: 16, gap: open ? 10 : 0 }}>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Report explanation"
        accessibilityState={{ expanded: open }}
        onPress={() => setOpen(!open)}
        style={{ ...row, justifyContent: 'space-between' }}
      >
        <View style={{ flex: 1 }}>
          <T style={{ fontFamily: 'DMBold' }}>Report explanation</T>
          <SourceLine source={source} />
        </View>
        <Icon color={theme.green} size={18} />
      </Pressable>
      {open && <T>{text}</T>}
    </View>
  );
}
