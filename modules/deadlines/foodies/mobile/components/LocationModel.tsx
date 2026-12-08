import React from 'react';
import { View } from 'react-native';
import {
  Activity,
  CircleDollarSign,
  SlidersHorizontal,
} from 'lucide-react-native';
import { router } from 'expo-router';
import type { Candidate, Evidence } from '../lib/types';
import { Button, Panel, T, theme, row } from './ui';
import { Citation } from './EvidenceList';

export function ModelMetrics({
  candidate,
  compact = false,
}: {
  candidate: Candidate;
  compact?: boolean;
}) {
  const health = candidate.health,
    sales = candidate.sales_estimate;
  const healthValue =
    health?.score == null ? '—' : String(Math.round(health.score));
  const gross = sales?.gross_usd_per_minute;
  return (
    <View style={{ ...row, gap: compact ? 17 : 28, flexWrap: 'wrap' }}>
      <View style={{ gap: 2 }}>
        <T style={{ fontSize: 11, color: theme.muted, lineHeight: 15 }}>
          Operating health
        </T>
        <View style={{ ...row, gap: 4 }}>
          <Activity size={compact ? 13 : 16} color={theme.green} />
          <T
            style={{
              fontFamily: 'DMBold',
              fontSize: compact ? 16 : 23,
              lineHeight: compact ? 20 : 28,
              color: theme.green,
            }}
          >
            {healthValue}
            <T style={{ fontSize: 11, color: theme.muted }}>
              {health?.score != null ? ' / 100' : ''}
            </T>
          </T>
        </View>
      </View>
      <View style={{ gap: 2 }}>
        <T style={{ fontSize: 11, color: theme.muted, lineHeight: 15 }}>
          Modeled gross / min
        </T>
        <T
          style={{
            fontFamily: 'DMBold',
            fontSize: compact ? 16 : 23,
            lineHeight: compact ? 20 : 28,
          }}
        >
          {gross == null ? '—' : '$' + gross.toFixed(2)}
        </T>
      </View>
    </View>
  );
}

export function ModelDetails({
  candidate,
  evidence,
}: {
  candidate: Candidate;
  evidence: Evidence[];
}) {
  const health = candidate.health,
    sales = candidate.sales_estimate;
  const refs = new Set([
    ...(health?.evidence_ids || []),
    ...(sales?.evidence_ids || []),
  ]);
  return (
    <Panel title="Location model" icon={CircleDollarSign}>
      <ModelMetrics candidate={candidate} />
      <T>
        {health?.basis ||
          'Refresh this report to calculate operating health from the available shift evidence.'}
      </T>
      {!!health?.label && (
        <T style={{ fontSize: 12, color: theme.secondary }}>
          {health.label} · {health.status.replaceAll('_', ' ')}
          {typeof health.coverage === 'number'
            ? ' · ' + Math.round(health.coverage * 100) + '% coverage'
            : ''}
        </T>
      )}
      {sales ? (
        <>
          <T>{sales.reason}</T>
          <View
            style={{
              padding: 12,
              gap: 4,
              borderRadius: 7,
              backgroundColor: theme.bg,
            }}
          >
            <T style={{ fontFamily: 'DMBold' }}>Sales assumptions</T>
            <T>
              {'$' + sales.assumptions.average_ticket_usd.toFixed(2)} per order
              · {sales.assumptions.capture_percent}% capture ·{' '}
              {sales.assumptions.max_orders_per_hour} orders/hour capacity
            </T>
            {sales.estimated_orders_per_hour != null && (
              <T style={{ fontSize: 12, color: theme.secondary }}>
                {sales.estimated_orders_per_hour.toFixed(1)} modeled orders/hour
                {sales.capacity_limited ? ' · Limited by truck capacity' : ''}
              </T>
            )}
            {!!sales.signal && (
              <T style={{ fontSize: 12, color: theme.secondary }}>
                {sales.signal.replaceAll('_', ' ')}
                {sales.source_window ? ' · ' + sales.source_window : ''}
              </T>
            )}
          </View>
        </>
      ) : (
        <T>Sales estimates are unavailable in this saved report.</T>
      )}
      <Button
        small
        icon={SlidersHorizontal}
        onPress={() => router.push('/shift')}
      >
        Edit shift assumptions
      </Button>
      {evidence
        .filter((e) => refs.has(e.id))
        .map((e) => (
          <Citation key={e.id} item={e} />
        ))}
    </Panel>
  );
}
