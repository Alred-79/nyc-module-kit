import React from 'react';
import { Linking, Pressable, View } from 'react-native';
import { ArrowUpRight, BookOpen } from 'lucide-react-native';
import type { Evidence } from '../lib/types';
import { Panel, T, theme, row } from './ui';
export function Citation({ item }: { item?: Evidence }) {
  if (!item) return null;
  const label =
    '[' +
    item.id +
    '] ' +
    item.source +
    ' · ' +
    (item.observed_at || item.retrieved_at || 'date unknown');
  const url = item.url;
  if (url?.startsWith('https://'))
    return (
      <Pressable
        accessibilityRole="link"
        onPress={() => void Linking.openURL(url)}
      >
        <T
          style={{
            fontSize: 11,
            color: theme.green,
            textDecorationLine: 'underline',
          }}
        >
          {label}
        </T>
      </Pressable>
    );
  return <T style={{ fontSize: 11, color: theme.muted }}>{label}</T>;
}
export function EvidenceList({
  items,
  title = 'Evidence and sources',
}: {
  items: Evidence[];
  title?: string;
}) {
  return (
    <Panel title={title} icon={BookOpen}>
      {items.length === 0 ? (
        <T>No evidence returned.</T>
      ) : (
        items.map((e) => {
          const web = /^https:\/\//.test(e.url || '');
          return (
            <View
              key={e.id}
              style={{
                gap: 3,
                paddingBottom: 9,
                borderBottomWidth: 1,
                borderColor: theme.line,
              }}
            >
              <Pressable
                accessibilityRole={web ? 'link' : 'text'}
                disabled={!web}
                onPress={() => void Linking.openURL(e.url!)}
                style={{
                  ...row,
                  alignSelf: 'flex-start',
                  gap: 4,
                  maxWidth: '100%',
                }}
              >
                <T
                  style={{
                    fontFamily: 'DMBold',
                    fontSize: 13,
                    flexShrink: 1,
                    color: web ? theme.green : theme.ink,
                    textDecorationLine: web ? 'underline' : 'none',
                  }}
                >
                  {e.source}
                </T>
                {web && <ArrowUpRight size={14} color={theme.green} />}
              </Pressable>
              <T style={{ fontSize: 11, color: theme.green }}>[{e.id}]</T>
              {!!e.section && <T style={{ fontSize: 12 }}>{e.section}</T>}
              <T style={{ fontSize: 12, color: theme.muted }}>
                {[e.kind, e.freshness, e.scope].filter(Boolean).join(' · ')}
              </T>
              <T style={{ fontSize: 11, color: theme.muted }}>
                Observed {e.observed_at || 'date unknown'} · Retrieved{' '}
                {e.retrieved_at || 'date unknown'}
              </T>
            </View>
          );
        })
      )}
    </Panel>
  );
}
