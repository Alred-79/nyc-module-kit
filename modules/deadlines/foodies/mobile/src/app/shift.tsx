import React, { useState } from 'react';
import { View } from 'react-native';
import { router } from 'expo-router';
import * as Location from 'expo-location';
import {
  ArrowLeft,
  CalendarDays,
  Navigation,
  Route,
  Truck,
  ChartColumnIncreasing,
} from 'lucide-react-native';
import {
  Button,
  Field,
  Notice,
  Panel,
  Title,
  errorText,
  row,
  T,
  theme,
} from '../../components/ui';
import {
  Choices,
  OperatorFields,
  initialProfile,
} from '../../components/OperatorForm';
import { useWorkspace } from '../../lib/workspace';
import {
  quickStartShift,
  defaultScenario,
  type Profile,
} from '../../lib/types';
import {
  SearchArea,
  type SearchScope,
  isNycCoordinate,
} from '../../components/SearchArea';
import catalog from '../../lib/catalog.json';
const areas = [...new Set(catalog.map((p) => p.area))];
export default function ShiftEditor() {
  const w = useWorkspace(),
    demo = w.dataMode === 'fixture',
    prior = w.plan?.request;
  const [draft, setProfile] = useState<Profile | null>(null);
  const profile = draft || initialProfile(demo, w.profile || prior);
  const [area, setArea] = useState(prior?.area || 'Midtown'),
    [radius, setRadius] = useState(String(prior?.radius_m || 1000));
  const [center, setCenter] = useState<{
    latitude?: number | null;
    longitude?: number | null;
  }>({ latitude: prior?.latitude, longitude: prior?.longitude });
  const [unresolved, setUnresolved] = useState(false);
  const [date, setDate] = useState(prior?.date || quickStartShift(!demo).date);
  function applyScope(scope: SearchScope) {
    setUnresolved(false);
    setArea(scope.area);
    setRadius(String(scope.radius_m));
    setCenter({ latitude: scope.latitude, longitude: scope.longitude });
    setSalePoint('');
  }
  const [start, setStart] = useState(prior?.start_time || '12:00'),
    [end, setEnd] = useState(prior?.end_time || '14:00');
  const [loc, setLoc] = useState(''),
    [err, setErr] = useState(''),
    [fetching, setFetching] = useState(false);
  const [showTruck, setShowTruck] = useState(!demo && !profile.cuisine);
  const inputScenario = prior?.sales_scenario || defaultScenario;
  const [ticket, setTicket] = useState(
    String(inputScenario.average_ticket_usd)
  );
  const [capture, setCapture] = useState(String(inputScenario.capture_percent));
  const [capacity, setCapacity] = useState(
    String(inputScenario.max_orders_per_hour)
  );
  const [sales, setSales] = useState(false),
    [sold, setSold] = useState(''),
    [hours, setHours] = useState(''),
    [saleDate, setSaleDate] = useState(''),
    [salePoint, setSalePoint] = useState('');
  const local =
    w.plan?.request.area === area && w.plan.candidates.length
      ? w.plan.candidates
      : catalog.filter((c) => c.area === area);
  async function gps() {
    setFetching(true);
    try {
      const grant = await Location.requestForegroundPermissionsAsync();
      if (!grant.granted) {
        setLoc('Location was declined. Select a pilot area below.');
        return;
      }
      const p = await Location.getCurrentPositionAsync({
        accuracy: Location.Accuracy.Balanced,
      });
      if (!demo) {
        if (!isNycCoordinate(p.coords.latitude, p.coords.longitude)) {
          setLoc(
            'Your device is outside the New York City search area. Enter an NYC address instead.'
          );
          return;
        }
        applyScope({
          area: 'Device location',
          latitude: p.coords.latitude,
          longitude: p.coords.longitude,
          radius_m: Number(radius),
        });
        setLoc('Your location is set as the search center.');
        return;
      }
      const distances = catalog
        .map((c) => ({
          c,
          km: Math.hypot(
            (c.latitude - p.coords.latitude) * 111,
            (c.longitude - p.coords.longitude) * 84
          ),
        }))
        .sort((a, b) => a.km - b.km);
      if (distances[0].km > 3) {
        setLoc('You are outside the pilot areas. Choose an area manually.');
        return;
      }
      setArea(distances[0].c.area);
      setLoc(
        'Nearest pilot area selected. Your device coordinates were used locally.'
      );
    } catch {
      setLoc('Location unavailable. Choose an area manually.');
    } finally {
      setFetching(false);
    }
  }
  async function submit() {
    setErr('');
    w.setError('');
    try {
      if (unresolved)
        throw Error(
          'Set your coordinates or select an address result before comparing locations.'
        );
      if (w.profileLoading)
        throw Error('Your saved truck details are still loading.');
      if (!profile.cuisine.trim())
        throw Error('Enter the cuisine you plan to serve.');
      if (
        !/^\d{4}-\d{2}-\d{2}$/.test(date) ||
        !/^([01]\d|2[0-3]):[0-5]\d$/.test(start) ||
        !/^([01]\d|2[0-3]):[0-5]\d$/.test(end)
      )
        throw Error('Use YYYY-MM-DD for the date and 24-hour HH:MM for times.');
      if (!Number.isInteger(Number(radius)) || +radius < 100 || +radius > 3000)
        throw Error('Choose a radius from 100 to 3,000 metres.');
      if (
        sales &&
        (!sold.trim() ||
          !Number.isInteger(+sold) ||
          +sold < 0 ||
          !hours.trim() ||
          +hours <= 0 ||
          +hours > 24 ||
          !/^\d{4}-\d{2}-\d{2}$/.test(saleDate))
      )
        throw Error(
          'Enter a valid past sale date, number of units and service duration.'
        );
      if (sales && !local.length)
        throw Error(
          'Run a location search first to attach past sales to a specific stop.'
        );
      const values = [ticket, capture, capacity];
      if (
        values.some(
          (value, i) =>
            !value.trim() ||
            !Number.isFinite(Number(value)) ||
            +value < 0 ||
            +value > [1000, 100, 600][i]
        )
      )
        throw Error(
          'Enter a ticket from $0–1,000, capture from 0–100%, and capacity from 0–600 orders per hour.'
        );
      const payload = {
        sales_scenario: {
          average_ticket_usd: +ticket,
          capture_percent: +capture,
          max_orders_per_hour: +capacity,
        },
        ...profile,
        area,
        ...center,
        radius_m: Number(radius),
        date,
        start_time: start,
        end_time: end,
        ...(sales
          ? {
              past_sales: [
                {
                  candidate_id:
                    local.find((c) => c.name === salePoint)?.id || local[0].id,
                  cuisine: profile.cuisine,
                  units_sold: +sold,
                  service_hours: +hours,
                  date: saleDate,
                  consented: true,
                },
              ],
            }
          : {}),
      };
      await w.job('recommendation', payload);
      router.replace('/');
    } catch (e) {
      setErr(errorText(e));
    }
  }
  return (
    <View style={{ gap: 17, maxWidth: 850 }}>
      <Button
        small
        variant="link"
        icon={ArrowLeft}
        onPress={() => router.replace('/')}
      >
        Shift planner
      </Button>
      <Title
        title="Plan a shift"
        description="Choose where and when you want to serve."
      />
      <Panel title="Location and service window" icon={CalendarDays}>
        <Choices
          label="Where would you like to serve?"
          value={area}
          onChange={(v) => {
            setUnresolved(false);
            setArea(v);
            setCenter({});
            setLoc('');
            setSalePoint('');
          }}
          options={areas}
        />
        {!demo && (
          <SearchArea
            key={area + String(center.latitude)}
            scope={{ area, ...center, radius_m: Number(radius) }}
            onApply={applyScope}
            onRadiusChange={setRadius}
            onQueryChange={setUnresolved}
            editOnly
          />
        )}
        <Button
          small
          icon={Navigation}
          disabled={fetching}
          onPress={() => void gps()}
        >
          {fetching
            ? 'Locating…'
            : demo
              ? 'Find my nearest pilot area'
              : 'Use my current location'}
        </Button>
        {!!loc && <T style={{ fontSize: 12, color: theme.muted }}>{loc}</T>}
        <View style={{ ...row, flexWrap: 'wrap', alignItems: 'flex-start' }}>
          {demo && (
            <Field
              label="Search radius (metres)"
              value={radius}
              onChange={setRadius}
              keyboardType="numeric"
            />
          )}
          <Field
            label="Service date (YYYY-MM-DD)"
            value={date}
            onChange={setDate}
          />
        </View>
        <View style={{ ...row, flexWrap: 'wrap', alignItems: 'flex-start' }}>
          <Field
            label="Start time (24-hour)"
            value={start}
            onChange={setStart}
          />
          <Field label="End time (24-hour)" value={end} onChange={setEnd} />
        </View>
        <T style={{ fontSize: 12, color: theme.muted }}>
          All service times use America/New_York.
        </T>
      </Panel>
      <Panel
        title="Menu and permit"
        icon={Truck}
        action={
          <Button small variant="link" onPress={() => setShowTruck(!showTruck)}>
            {showTruck ? 'Collapse' : 'Edit details'}
          </Button>
        }
      >
        {showTruck ? (
          <OperatorFields data={profile} onChange={setProfile} />
        ) : (
          <T>
            {[
              profile.cuisine,
              profile.menu,
              profile.price_band,
              profile.vehicle,
              profile.permit_borough,
            ]
              .filter(Boolean)
              .join(' · ')}
          </T>
        )}
      </Panel>
      <Panel title="Sales model assumptions" icon={ChartColumnIncreasing}>
        <T style={{ color: theme.secondary }}>
          Model gross sales using the share of nearby activity you expect to
          convert to orders. These are operator assumptions.
        </T>
        <View style={{ ...row, alignItems: 'flex-start', flexWrap: 'wrap' }}>
          <Field
            label="Average ticket ($)"
            value={ticket}
            onChange={setTicket}
            keyboardType="numeric"
          />
          <Field
            label="Capture rate (%)"
            value={capture}
            onChange={setCapture}
            keyboardType="numeric"
          />
          <Field
            label="Capacity (orders/hour)"
            value={capacity}
            onChange={setCapacity}
            keyboardType="numeric"
          />
        </View>
      </Panel>
      <Panel title="Past sales" icon={ChartColumnIncreasing}>
        <T>Include aggregate sales from a comparable shift?</T>
        <Choices
          label="Sales input"
          options={['Skip', 'Include a shift']}
          value={sales ? 'Include a shift' : 'Skip'}
          onChange={(v) => setSales(v !== 'Skip')}
        />
        {sales && (
          <>
            <Choices
              label="Previous service area"
              value={salePoint || local[0]?.name}
              onChange={setSalePoint}
              options={local.map((c) => c.name)}
            />
            <Field
              label="Previous shift date (YYYY-MM-DD)"
              value={saleDate}
              onChange={setSaleDate}
            />
            <Field
              label="Units sold of this cuisine"
              value={sold}
              onChange={setSold}
              keyboardType="numeric"
            />
            <Field
              label="Hours served"
              value={hours}
              onChange={setHours}
              keyboardType="numeric"
            />
          </>
        )}
      </Panel>
      {!!err && <Notice>{err}</Notice>}
      <Button
        icon={Route}
        variant="primary"
        disabled={!!w.stage || !w.session}
        onPress={() => void submit()}
      >
        {w.stage || 'Compare locations'}
      </Button>
    </View>
  );
}
