import React, { useMemo, useState } from 'react';
import { Pressable, View, useWindowDimensions } from 'react-native';
import { router } from 'expo-router';
import {
  ArrowRight,
  ArrowUpRight,
  Ban,
  Bookmark,
  CalendarDays,
  Check,
  ChevronRight,
  Clock,
  Columns2,
  List,
  Map,
  MapPin,
  MessageCircle,
  Pencil,
  RefreshCw,
  SlidersHorizontal,
  Search,
  Utensils,
} from 'lucide-react-native';
import AreaMap from '../../components/AreaMap';
import LiveMap from '../../components/LiveMap';
import {
  SearchArea,
  isNycCoordinate,
  type SearchScope,
} from '../../components/SearchArea';
import { ModelMetrics } from '../../components/LocationModel';
import { PlannerReading } from '../../components/PlannerReading';
import {
  Button,
  Notice,
  Pill,
  T,
  card,
  dateLabel,
  scanTime,
  errorText,
  heading,
  row,
  theme,
} from '../../components/ui';
import { useWorkspace } from '../../lib/workspace';
import {
  catalog,
  quickStartShift,
  demoShift,
  type Candidate,
} from '../../lib/types';

const status = (c: Candidate) =>
  c.discovery_source === 'official_station' && c.legal_status === 'needs_review'
    ? 'Check curb eligibility'
    : c.legal_status === 'blocked'
      ? 'Blocked'
      : c.ranking_status === 'insufficient_data'
        ? c.health?.status === 'partial'
          ? 'Partial health assessment'
          : 'Limited evidence'
        : c.legal_status === 'needs_review'
          ? 'Needs review'
          : 'No known conflict';
function salesDifference(selected: Candidate, cohort: Candidate[]) {
  const estimate = selected.sales_estimate;
  if (
    selected.legal_status === 'blocked' ||
    estimate?.gross_usd_per_minute == null ||
    !estimate.signal ||
    !estimate.source_window
  )
    return '';
  const idx = cohort.indexOf(selected);
  const next = [
    ...cohort.slice(idx + 1),
    ...cohort.slice(0, idx).reverse(),
  ].find((other) => {
    const e = other.sales_estimate;
    return (
      other.legal_status !== 'blocked' &&
      e?.gross_usd_per_minute != null &&
      e.signal === estimate.signal &&
      e.source_window === estimate.source_window &&
      e.assumptions.average_ticket_usd ===
        estimate.assumptions.average_ticket_usd &&
      e.assumptions.capture_percent === estimate.assumptions.capture_percent &&
      e.assumptions.max_orders_per_hour ===
        estimate.assumptions.max_orders_per_hour
    );
  });
  if (!next)
    return 'No other location has a comparable sales estimate for this window.';
  const cents =
    Math.round(estimate.gross_usd_per_minute * 100) -
    Math.round(next.sales_estimate!.gross_usd_per_minute! * 100);
  if (!cents)
    return (
      'Matches ' +
      next.name +
      ' in modeled gross sales per minute under these assumptions.'
    );
  return (
    '$' +
    (Math.abs(cents) / 100).toFixed(2) +
    '/min ' +
    (cents > 0 ? 'more' : 'less') +
    ' than ' +
    next.name +
    ' in modeled gross sales under these assumptions.'
  );
}
function LocationRow({
  candidate: c,
  delta,
  index,
  active,
  onSelect,
  narrow,
}: {
  candidate: Candidate;
  delta: string;
  index: number;
  active: boolean;
  onSelect: () => void;
  narrow: boolean;
}) {
  const blocked = c.legal_status === 'blocked';
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={'Select ' + c.name}
      accessibilityState={{ selected: active }}
      onPress={onSelect}
      style={({ pressed }) => [
        {
          padding: 12,
          gap: 9,
          borderRadius: 10,
          borderWidth: active ? 1.5 : 1,
          borderColor: active ? theme.red : theme.line,
          backgroundColor: active ? theme.blush : theme.paper,
          opacity: pressed ? 0.8 : 1,
        },
      ]}
    >
      <View
        style={{
          ...row,
          alignItems: 'center',
          gap: 9,
          flexWrap: narrow ? 'wrap' : 'nowrap',
        }}
      >
        <View
          style={{
            ...row,
            gap: 8,
            flexGrow: 1,
            flexBasis: narrow ? '100%' : 112,
            minWidth: 0,
          }}
        >
          <View
            style={{
              width: 29,
              height: 29,
              borderRadius: 15,
              alignItems: 'center',
              justifyContent: 'center',
              backgroundColor: blocked
                ? '#e4b956'
                : active
                  ? theme.red
                  : theme.green,
            }}
          >
            {blocked ? (
              <Ban size={15} color={theme.ink} />
            ) : (
              <T style={{ fontSize: 14, fontFamily: 'DMBold', color: 'white' }}>
                {c.ranking_status === 'ranked' ? index + 1 : '?'}
              </T>
            )}
          </View>
          <View style={{ flex: 1, minWidth: 0 }}>
            <T style={{ fontFamily: 'DMBold', fontSize: 15, lineHeight: 18 }}>
              {c.name}
            </T>
            <T style={{ color: theme.muted, fontSize: 11.5, lineHeight: 16 }}>
              {c.street}
              {c.distance_m != null
                ? ' · ' + Math.round(c.distance_m) + ' m'
                : ''}
            </T>
          </View>
        </View>
        <ModelMetrics candidate={c} compact />
      </View>
      {(active || blocked) && (
        <View
          style={{
            borderTopWidth: 1,
            borderColor: active ? '#e8c9bb' : theme.line,
            paddingTop: 8,
            gap: 5,
          }}
        >
          <View
            style={{
              ...row,
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: 4,
            }}
          >
            <Pill
              tone={
                blocked || c.ranking_status === 'insufficient_data'
                  ? 'amber'
                  : 'green'
              }
            >
              {status(c)}
            </Pill>
            <T style={{ fontSize: 11, color: theme.muted }}>
              {c.score == null
                ? 'Score unavailable'
                : Math.round(c.score) + ' opportunity score'}{' '}
              · {Math.round(c.score_coverage * 100)}% coverage
            </T>
          </View>
          {active && !!delta && (
            <T
              style={{
                color: theme.ink,
                fontFamily: 'DMBold',
                fontSize: 13,
                lineHeight: 18,
              }}
            >
              {delta}
            </T>
          )}
          {active && (
            <T
              numberOfLines={3}
              style={{ fontSize: 12, lineHeight: 16, color: theme.secondary }}
            >
              {blocked ? c.restrictions[0] : c.health?.basis || c.summary}
            </T>
          )}
        </View>
      )}
    </Pressable>
  );
}
export default function Planner() {
  const w = useWorkspace(),
    { width } = useWindowDimensions(),
    split = width >= 940;
  const [view, setView] = useState<'map' | 'list'>('map'),
    [pending, setPending] = useState(''),
    [searchOpen, setSearchOpen] = useState(false),
    [previewId, setPreviewId] = useState(catalog[0].id);
  const report = w.plan,
    shift = report?.request || demoShift,
    candidates = report?.candidates || [],
    selected = candidates.find((c) => c.id === w.selected) || candidates[0];
  const ranked = candidates.filter((c) => c.ranking_status === 'ranked').length;
  const blocked = candidates.filter((c) => c.legal_status === 'blocked').length;
  const estimates = candidates.filter(
    (c) => c.sales_estimate?.gross_usd_per_minute != null
  ).length;
  const showComparisonHeading =
    !ranked || candidates.some((c) => c.ranking_status === 'insufficient_data');
  const points = useMemo(
    () =>
      report
        ? report.candidates.map((c, i) => ({
            ...c,
            rank: c.ranking_status === 'ranked' ? i + 1 : null,
          }))
        : catalog,
    [report]
  );
  const show = (id: string) => {
    if (report) w.setSelected(id);
    else setPreviewId(id);
  };
  async function discover(scope: SearchScope) {
    w.setError('');
    w.setNote('');
    const base =
      report?.request || quickStartShift(w.dataMode === 'live', w.profile);
    await w.job('recommendation', { ...base, ...(w.profile || {}), ...scope });
    setSearchOpen(false);
  }
  const profileChanged =
    !!report &&
    !!w.profile &&
    Object.entries(w.profile).some(
      ([key, value]) =>
        value !== report.request[key as keyof typeof report.request]
    );
  const busy = !!pending || !!w.stage || !w.session;
  const picked = selected?.name || points.find((p) => p.id === previewId)?.name;
  const scenario =
    selected?.sales_estimate?.assumptions || report?.shift.sales_scenario;
  async function action(tag: string, fn: () => Promise<unknown>) {
    setPending(tag);
    w.setError('');
    w.setNote('');
    try {
      await fn();
    } catch (e) {
      w.setError(errorText(e));
    } finally {
      setPending('');
    }
  }
  function compare() {
    if (report)
      router.push({ pathname: '/compare', params: { first: report.id } });
  }
  function ask(question?: string) {
    router.push({ pathname: '/ask', params: question ? { question } : {} });
  }
  async function sample() {
    await w.job(
      'recommendation',
      quickStartShift(w.dataMode === 'live', w.profile)
    );
  }
  return (
    <View style={{ gap: 16 }}>
      <View
        style={{
          ...row,
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: 10,
        }}
      >
        <T
          accessibilityRole="header"
          style={{ ...heading(width >= 940 ? 61 : 42), letterSpacing: -2.9 }}
        >
          Service planner
        </T>
        <View style={{ ...row, gap: 8, flexWrap: 'wrap' }}>
          <Button
            icon={Pencil}
            variant="primary"
            onPress={() => router.push('/shift')}
          >
            {report ? 'Edit shift' : 'Plan a shift'}
          </Button>
          {w.dataMode === 'live' && (
            <Button icon={Search} onPress={() => setSearchOpen(!searchOpen)}>
              {searchOpen ? 'Close search' : 'Find locations'}
            </Button>
          )}
          {report && (
            <Button icon={Columns2} onPress={compare}>
              Compare shifts
            </Button>
          )}
        </View>
      </View>
      <View
        style={{
          ...row,
          flexWrap: 'wrap',
          columnGap: width >= 940 ? 22 : 12,
          rowGap: 5,
          marginBottom: 3,
        }}
      >
        {[
          {
            Icon: MapPin,
            value: 'New York, NY · ' + (report ? shift.area : 'Midtown pilot'),
          },
          ...(report
            ? [
                { Icon: CalendarDays, value: dateLabel(shift.date, true) },
                {
                  Icon: Clock,
                  value: shift.start_time + ' – ' + shift.end_time + ' ET',
                },
                { Icon: Utensils, value: shift.menu || shift.cuisine },
              ]
            : []),
        ].map(({ Icon, value }, i) => (
          <View
            key={i}
            style={{
              ...row,
              gap: 6,
              borderLeftWidth: i && width >= 940 ? 1 : 0,
              borderColor: '#c8c8bd',
              paddingLeft: i && width >= 940 ? 18 : 0,
              flexShrink: 1,
            }}
          >
            <Icon size={16} color={theme.ink} />
            <T
              style={{
                color: theme.secondary,
                fontSize: 13,
                fontFamily: 'DMBold',
                flexShrink: 1,
              }}
            >
              {value}
            </T>
          </View>
        ))}
      </View>
      {profileChanged && (
        <View
          style={{
            ...row,
            flexWrap: 'wrap',
            paddingHorizontal: 12,
            paddingVertical: 6,
            borderRadius: 8,
            backgroundColor: theme.pale,
          }}
        >
          <T style={{ flexGrow: 1 }}>
            Your saved truck details have changed since this report.
          </T>
          <Button
            small
            disabled={busy}
            onPress={() =>
              void action('apply', () =>
                discover({
                  area: shift.area,
                  radius_m: shift.radius_m,
                  latitude: shift.latitude,
                  longitude: shift.longitude,
                })
              )
            }
          >
            Apply truck profile
          </Button>
        </View>
      )}
      {searchOpen && (
        <View style={{ ...card, padding: 15, gap: 9 }}>
          <T style={heading(22)}>Find nearby locations</T>
          <SearchArea
            key={report?.id || 'initial'}
            scope={report?.request || quickStartShift(true, w.profile)}
            onApply={discover}
            disabled={busy}
          />
        </View>
      )}
      {w.cached && (
        <Notice>Cached report · Evidence retains its original dates.</Notice>
      )}
      <View
        style={{
          flexDirection: split ? 'row' : 'column',
          alignItems: 'stretch',
          gap: 14,
        }}
      >
        <View style={{ ...card, flex: split ? 1.32 : undefined, minWidth: 0 }}>
          <View
            style={{
              ...row,
              paddingHorizontal: 16,
              paddingVertical: 12,
              justifyContent: 'space-between',
              gap: 6,
            }}
          >
            <T style={heading(24)}>{report ? shift.area : 'Midtown'} map</T>
            <View
              style={{
                ...row,
                gap: 1,
                padding: 2,
                backgroundColor: theme.bg,
                borderRadius: 7,
                borderWidth: 1,
                borderColor: theme.line,
              }}
            >
              {(['map', 'list'] as const).map((v) => {
                const Icon = v === 'map' ? Map : List;
                return (
                  <Pressable
                    key={v}
                    accessibilityRole="button"
                    accessibilityLabel={v + ' view'}
                    accessibilityState={{ selected: view === v }}
                    onPress={() => setView(v)}
                    style={{
                      ...row,
                      gap: 4,
                      paddingHorizontal: 8,
                      paddingVertical: 4,
                      borderRadius: 5,
                      backgroundColor: view === v ? theme.ink : 'transparent',
                    }}
                  >
                    <Icon size={13} color={view === v ? 'white' : theme.ink} />
                    <T
                      style={{
                        fontSize: 11,
                        fontFamily: 'DMBold',
                        lineHeight: 15,
                        color: view === v ? 'white' : theme.ink,
                        textTransform: 'capitalize',
                      }}
                    >
                      {v}
                    </T>
                  </Pressable>
                );
              })}
            </View>
          </View>
          {view === 'map' ? (
            <View
              style={{
                height: width >= 1240 ? 352 : width >= 940 ? 330 : 290,
                flexGrow: split ? 1 : 0,
                minHeight: width >= 940 ? 330 : 290,
              }}
            >
              {report?.discovery?.center ? (
                <LiveMap
                  key={report.id}
                  points={points}
                  selectedId={selected?.id}
                  onSelect={show}
                  center={report.discovery.center}
                  radius={report.discovery.radius_m}
                  disabled={busy}
                  onSearchCenter={(center) => {
                    if (!isNycCoordinate(center.latitude, center.longitude)) {
                      w.setError('Move the map center inside New York City.');
                      return;
                    }
                    void action('search', () =>
                      discover({
                        ...center,
                        area: 'Map search center',
                        radius_m: shift.radius_m,
                      })
                    );
                  }}
                />
              ) : (
                <AreaMap
                  points={points}
                  selectedId={selected?.id || previewId}
                  onSelect={show}
                />
              )}
            </View>
          ) : (
            <View
              style={{
                gap: 0,
                paddingHorizontal: 16,
                minHeight: 290,
                flexGrow: 1,
              }}
            >
              {points.map((p) => (
                <Pressable
                  key={p.id}
                  accessibilityRole="button"
                  onPress={() => show(p.id)}
                  style={{
                    ...row,
                    borderBottomWidth: 1,
                    borderColor: theme.line,
                    paddingVertical: 14,
                  }}
                >
                  <MapPin
                    size={16}
                    color={
                      (selected?.id || previewId) === p.id
                        ? theme.red
                        : theme.green
                    }
                  />
                  <T style={{ fontFamily: 'DMBold', flex: 1 }}>{p.name}</T>
                  {(selected?.id || previewId) === p.id ? (
                    <Check size={16} color={theme.green} />
                  ) : (
                    <ChevronRight size={15} color={theme.muted} />
                  )}
                </Pressable>
              ))}
              {!points.length && <T>No pins within this search radius.</T>}
            </View>
          )}
          <View
            style={{
              ...row,
              paddingHorizontal: 14,
              paddingVertical: 11,
              justifyContent: 'space-between',
              flexWrap: 'wrap',
              gap: 6,
            }}
          >
            <View style={{ ...row, gap: 6, flexShrink: 1 }}>
              <MapPin color={theme.red} size={17} />
              <T style={{ fontFamily: 'DMBold', fontSize: 13, flexShrink: 1 }}>
                {picked || 'No location selected'}
              </T>
            </View>
            <View style={{ ...row, gap: 6, flexWrap: 'wrap' }}>
              {report?.mode === 'live' && (
                <Button
                  small
                  icon={RefreshCw}
                  disabled={busy}
                  onPress={() =>
                    void action('refresh', () =>
                      discover({
                        area: shift.area,
                        latitude: shift.latitude,
                        longitude: shift.longitude,
                        radius_m: shift.radius_m,
                      })
                    )
                  }
                >
                  {w.stage || 'Scan nearby'}
                </Button>
              )}
              {selected && (
                <Button
                  small
                  icon={ArrowUpRight}
                  onPress={() => router.push('/area')}
                >
                  Inspect location
                </Button>
              )}
            </View>
          </View>
          {report?.discovery && (
            <View style={{ paddingHorizontal: 14, paddingBottom: 11 }}>
              <T
                style={{ fontSize: 12, lineHeight: 16, color: theme.secondary }}
              >
                {report.discovery.detail} ·{' '}
                {scanTime(report.discovery.retrieved_at)}
              </T>
            </View>
          )}
        </View>
        <View
          style={{
            ...card,
            flex: split ? 1 : undefined,
            minWidth: 0,
            padding: 13,
            gap: 9,
          }}
        >
          <View
            style={{
              ...row,
              justifyContent: 'space-between',
              paddingHorizontal: 2,
              paddingBottom: 2,
            }}
          >
            <T style={heading(26)}>
              {showComparisonHeading ? 'Compare locations' : 'Ranked locations'}
            </T>
            {report && (
              <T style={{ color: theme.muted, fontSize: 11 }}>
                {showComparisonHeading
                  ? `${estimates} sales estimate${estimates === 1 ? '' : 's'}${blocked ? ' · ' + blocked + ' blocked' : ''}`
                  : `${ranked} of ${candidates.length} ranked`}
              </T>
            )}
          </View>
          {candidates.map((c, i) => (
            <LocationRow
              key={c.id}
              candidate={c}
              delta={
                selected?.id === c.id ? salesDifference(c, candidates) : ''
              }
              index={i}
              active={selected?.id === c.id}
              onSelect={() => show(c.id)}
              narrow={width < 480}
            />
          ))}
          {!candidates.length && (
            <View
              style={{
                flex: 1,
                justifyContent: 'center',
                padding: 14,
                gap: 11,
              }}
            >
              <T style={heading(24)}>
                {w.stage
                  ? 'Preparing your report…'
                  : report
                    ? 'No locations in range'
                    : 'Choose a service window'}
              </T>
              <T style={{ color: theme.secondary }}>
                {w.stage ||
                  (report
                    ? 'Widen the radius or try another pilot area.'
                    : 'Compare locations for your menu, permit and service hours. Start with Midtown lunch or enter your own shift.')}
              </T>
              {!report && (
                <Button
                  disabled={!!pending || !!w.stage || !w.session}
                  variant="primary"
                  icon={ArrowRight}
                  onPress={() => void action('sample', sample)}
                >
                  Try Midtown lunch
                </Button>
              )}
              <Button
                small
                variant="link"
                onPress={() => router.push('/shift')}
              >
                {report ? 'Edit search area' : 'Enter shift details'}
              </Button>
            </View>
          )}
        </View>
      </View>
      {report && (
        <>
          <View
            style={{
              flexDirection: width >= 900 ? 'row' : 'column',
              gap: 14,
              alignItems: 'stretch',
            }}
          >
            <View style={{ ...card, padding: 16, flex: 1.13, gap: 9 }}>
              <View
                style={{
                  ...row,
                  justifyContent: 'space-between',
                  flexWrap: 'wrap',
                }}
              >
                <T style={heading(22)}>Sales assumptions</T>
                <Button
                  icon={SlidersHorizontal}
                  small
                  variant="link"
                  onPress={() => router.push('/shift')}
                >
                  Edit
                </Button>
              </View>
              {scenario ? (
                <View style={{ ...row, flexWrap: 'wrap', gap: 18 }}>
                  {[
                    [
                      'Average ticket',
                      '$' + scenario.average_ticket_usd.toFixed(2),
                    ],
                    ['Capture rate', scenario.capture_percent + '%'],
                    [
                      'Truck capacity',
                      scenario.max_orders_per_hour + ' orders/hour',
                    ],
                  ].map(([name, val]) => (
                    <View key={name}>
                      <T style={{ fontSize: 11, color: theme.muted }}>{name}</T>
                      <T style={{ fontFamily: 'DMBold' }}>{val}</T>
                    </View>
                  ))}
                </View>
              ) : (
                <T style={{ fontSize: 12, color: theme.muted }}>
                  Refresh this saved report to calculate location health and
                  modeled sales.
                </T>
              )}
            </View>
            <View style={{ ...card, padding: 16, flex: 1, gap: 10 }}>
              <T style={heading(22)}>Ask the planner</T>
              <View style={{ ...row, flexWrap: 'wrap', gap: 7 }}>
                <Button
                  icon={MessageCircle}
                  small
                  onPress={() =>
                    ask('What traffic evidence supports the leading location?')
                  }
                >
                  Explain the top stop
                </Button>
                <Button icon={ArrowRight} small onPress={() => ask()}>
                  Ask a question
                </Button>
              </View>
            </View>
          </View>
          <PlannerReading text={report.narrative} source={report.planner} />
          <View style={{ ...row, flexWrap: 'wrap' }}>
            <Button
              small
              icon={Bookmark}
              disabled={!!pending}
              onPress={() => void action('save', () => w.save(report))}
            >
              {w.saved.some((r) => r.id === report.id)
                ? 'Saved report'
                : 'Save report'}
            </Button>
            <Button
              small
              icon={RefreshCw}
              disabled={!!pending || !!w.stage}
              onPress={() =>
                void action('refresh', () =>
                  w.job('recommendation', { ...shift, ...(w.profile || {}) })
                )
              }
            >
              {w.stage || 'Refresh evidence'}
            </Button>
            <T style={{ fontSize: 11, color: theme.muted }}>
              Report from {dateLabel(report.created_at, true)}
            </T>
          </View>
        </>
      )}
    </View>
  );
}
