import React, { useState } from 'react';
import { Linking, View } from 'react-native';
import { router } from 'expo-router';
import {
  ArrowLeft,
  BarChart3,
  Bookmark,
  ClipboardCheck,
  Eye,
  ShieldCheck,
  Truck,
} from 'lucide-react-native';
import {
  Button,
  Field,
  Notice,
  Panel,
  Pill,
  T,
  Title,
  dateLabel,
  scanTime,
  errorText,
  heading,
  row,
  theme,
} from '../../components/ui';
import { Citation, EvidenceList } from '../../components/EvidenceList';
import { ModelDetails } from '../../components/LocationModel';
import { useWorkspace } from '../../lib/workspace';
const names: Record<string, string> = {
  traffic: 'Traffic signal',
  competition: 'Competition opportunity',
  cuisine: 'Cuisine opportunity',
  weather: 'Weather suitability',
};
const rawNames: Record<string, string> = {
  station_entries: 'Station entries · historical transit proxy',
  pedestrian_count: 'Sampled pedestrian count',
  fixed_listings: 'Listed food establishments',
  mobile_listings: 'Listed mobile vendors',
  observed_trucks: 'Recently observed trucks',
  cuisine_listings: 'Comparable cuisine listings',
  weather: 'Weather forecast',
};
function show(value: unknown): string {
  if (value == null || value === '') return 'Unknown';
  if (Array.isArray(value))
    return value.map(show).join(', ') || 'None returned';
  if (typeof value === 'object')
    return Object.entries(value)
      .map(([k, v]) => k.replaceAll('_', ' ') + ' ' + show(v))
      .join(' · ');
  return typeof value === 'number'
    ? value.toLocaleString('en-US')
    : String(value);
}
export default function Area() {
  const w = useWorkspace(),
    r = w.plan,
    c = r?.candidates.find((c) => c.id === w.selected) || r?.candidates[0];
  const [obs, setObs] = useState(false),
    [count, setCount] = useState(''),
    [busy, setBusy] = useState(false),
    [err, setErr] = useState('');
  async function record() {
    if (!c) return;
    setBusy(true);
    setErr('');
    try {
      if (!/^\d{1,3}$/.test(count) || +count > 200)
        throw Error('Enter a whole count between 0 and 200.');
      const at = new Date();
      await w.request('/v1/observations', 'POST', {
        candidate_id: c.id,
        count: +count,
        observed_at: at.toISOString(),
        expires_at: new Date(+at + 3600000).toISOString(),
      });
      setObs(false);
      w.setNote(
        'Aggregate count recorded for one hour. Refresh the shift to evaluate it.'
      );
    } catch (e) {
      setErr(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  if (!r || !c)
    return (
      <View style={{ gap: 16 }}>
        <Title title="Area detail" />
        <Button onPress={() => router.replace('/')}>
          Return to shift planner
        </Button>
      </View>
    );
  return (
    <View style={{ gap: 16, maxWidth: 900 }}>
      <Button
        small
        variant="link"
        icon={ArrowLeft}
        onPress={() => router.replace('/')}
      >
        Shift planner
      </Button>
      <Title
        title={c.name}
        description={c.street + ' · ' + r.shift.area}
        action={
          <Button
            icon={Bookmark}
            small
            disabled={busy}
            onPress={() => {
              setBusy(true);
              void w
                .save(r)
                .catch((e) => setErr(errorText(e)))
                .finally(() => setBusy(false));
            }}
          >
            Save report
          </Button>
        }
      />
      {w.cached && (
        <Notice>Cached report · Original evidence dates shown.</Notice>
      )}
      {c.discovery_source === 'official_station' && (
        <Notice>
          Station area to scout · Verify curb restrictions and permit conditions
          on site.
        </Notice>
      )}
      <ModelDetails candidate={c} evidence={r.evidence} />
      {r.transit_now && (
        <Panel title="Route-wide transit alerts" icon={Eye}>
          {r.transit_now.status === 'current' ? (
            r.transit_now.by_candidate[c.id]?.length ? (
              r.transit_now.by_candidate[c.id].map((alert, i) => (
                <T key={i}>
                  {alert.routes.join(', ')} · {alert.text}
                </T>
              ))
            ) : (
              <T>No matched route-wide alerts in this snapshot.</T>
            )
          ) : (
            <T>The transit alert feed was unavailable for this scan.</T>
          )}
          <T style={{ fontSize: 12, color: theme.secondary }}>
            {r.transit_now.retrieved_at &&
              'Checked ' + scanTime(r.transit_now.retrieved_at)}
          </T>
          <Button
            small
            variant="link"
            onPress={() => void Linking.openURL('https://www.mta.info/alerts')}
          >
            MTA service alerts
          </Button>
        </Panel>
      )}
      <Panel title="Opportunity score" icon={BarChart3}>
        <View style={{ ...row, alignItems: 'baseline', flexWrap: 'wrap' }}>
          <T style={heading(45)}>
            {c.score === null ? '—' : Math.round(c.score)}
          </T>
          <T>/ 100</T>
          <Pill tone="green">
            {Math.round(100 * c.score_coverage)}% evidence coverage
          </Pill>
          <Pill tone={c.ranking_status === 'blocked' ? 'amber' : 'neutral'}>
            {c.ranking_status.replaceAll('_', ' ')}
          </Pill>
        </View>
        <T>{c.summary}</T>
        {Object.entries(c.components).map(([k, val]) => (
          <View key={k} style={{ gap: 4 }}>
            <View style={{ ...row, justifyContent: 'space-between' }}>
              <T style={{ fontSize: 13 }}>{names[k] || k}</T>
              <T style={{ fontSize: 13, fontFamily: 'DMBold' }}>
                {val === null ? 'Unknown' : Math.round(val)}
              </T>
            </View>
            <View
              style={{
                height: 5,
                backgroundColor: theme.pale,
                borderRadius: 3,
                overflow: 'hidden',
              }}
            >
              {val !== null && (
                <View
                  style={{
                    width: (Math.min(val, 100) + '%') as `${number}%`,
                    height: 5,
                    backgroundColor: '#7b964c',
                  }}
                />
              )}
            </View>
          </View>
        ))}
        <T style={{ fontSize: 11, color: theme.muted }}>
          Model {r.score_version} · Shift on {dateLabel(r.shift.date, true)}
        </T>
      </Panel>
      <Panel title="Access and restrictions" icon={ShieldCheck}>
        <Pill tone={c.legal_status === 'blocked' ? 'amber' : 'neutral'}>
          {c.legal_status.replaceAll('_', ' ')}
        </Pill>
        {c.restrictions.map((s, i) => (
          <T key={i}>{s}</T>
        ))}
        {c.restriction_evidence_ids?.map((id) => (
          <Citation key={id} item={r.evidence.find((e) => e.id === id)} />
        ))}
        <T style={{ fontSize: 12, color: theme.muted }}>
          Confirm permit conditions, current signage, and placement on site.
        </T>
      </Panel>
      <Panel title="Traffic and market evidence" icon={Eye}>
        {Object.entries(c.raw).map(([k, v]) => (
          <View
            key={k}
            style={{
              gap: 3,
              borderBottomWidth: 1,
              borderColor: theme.line,
              paddingBottom: 7,
            }}
          >
            <T style={{ fontSize: 12, color: theme.muted }}>
              {rawNames[k] || k.replaceAll('_', ' ')}
            </T>
            <T style={{ fontFamily: 'DMBold' }}>{show(v)}</T>
            <Citation
              item={r.evidence.find((e) => e.id === c.field_evidence?.[k])}
            />
          </View>
        ))}
      </Panel>
      {c.gaps.length > 0 && (
        <Panel title="Unresolved checks" icon={ClipboardCheck}>
          {c.gaps.map((s, i) => (
            <T key={i}>• {s}</T>
          ))}
        </Panel>
      )}
      <EvidenceList
        items={r.evidence.filter((e) => c.evidence_ids.includes(e.id))}
      />
      <Panel title="Truck observation" icon={Truck}>
        {obs ? (
          <>
            <Field
              label="How many trucks can you see here now?"
              keyboardType="numeric"
              value={count}
              onChange={setCount}
              help="Aggregate count only. This observation expires after one hour."
            />
            <Button
              small
              variant="primary"
              disabled={busy}
              onPress={() => void record()}
            >
              Submit observation
            </Button>
          </>
        ) : (
          <Button small onPress={() => setObs(true)}>
            Record a voluntary count
          </Button>
        )}
      </Panel>
      {!!err && <Notice>{err}</Notice>}
    </View>
  );
}
