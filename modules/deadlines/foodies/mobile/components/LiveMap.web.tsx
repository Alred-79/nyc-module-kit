import { useEffect, useRef, useState } from 'react';
import type * as Leaflet from 'leaflet';
import 'leaflet/dist/leaflet.css';
import './live-map.css';
import type { LiveMapProps } from './LiveMap';

type MapState = { map: Leaflet.Map; L: typeof Leaflet };
export default function LiveMap(props: LiveMapProps) {
  const container = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState<MapState | null>(null),
    [moved, setMoved] = useState(false),
    [failed, setFailed] = useState(false);
  const onSelect = useRef(props.onSelect);
  useEffect(() => {
    onSelect.current = props.onSelect;
  }, [props.onSelect]);
  useEffect(() => {
    let alive = true;
    let map: Leaflet.Map | undefined, observer: ResizeObserver | undefined;
    void import('leaflet').then((L) => {
      if (!alive || !container.current) return;
      map = L.map(container.current, {
        scrollWheelZoom: false,
        minZoom: 10,
        maxZoom: 19,
        maxBounds: [
          [40.43, -74.3],
          [40.98, -73.64],
        ],
        attributionControl: true,
      });
      map.attributionControl.setPrefix(false);
      map.on('dragend', () => setMoved(true));
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution:
          '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a>',
        maxZoom: 19,
      })
        .on('tileerror', () => setFailed(true))
        .on('tileload', () => setFailed(false))
        .addTo(map);
      observer = new ResizeObserver(() => map?.invalidateSize());
      observer.observe(container.current);
      setReady({ map, L });
    });
    return () => {
      alive = false;
      observer?.disconnect();
      map?.remove();
    };
  }, []);
  const { latitude, longitude } = props.center;
  const mapPoints = props.points;
  useEffect(() => {
    if (!ready) return;
    const { L, map } = ready;
    const circle = L.circle([latitude, longitude], {
      radius: props.radius,
      color: '#73755f',
      weight: 1.5,
      dashArray: '5 5',
      fill: false,
      interactive: false,
    }).addTo(map);
    const origin = L.circleMarker([latitude, longitude], {
      radius: 4,
      color: 'white',
      weight: 2,
      fillColor: '#574f46',
      fillOpacity: 1,
      interactive: false,
    }).addTo(map);
    const bounds = L.latLngBounds([[latitude, longitude]]);
    // Fit the returned stops; when none are found, show the requested search circle.
    mapPoints.forEach((p) => bounds.extend([p.latitude, p.longitude]));
    map.fitBounds(mapPoints.length ? bounds : circle.getBounds(), {
      padding: [50, 65],
      maxZoom: 16,
      animate: false,
    });
    return () => {
      circle.remove();
      origin.remove();
    };
  }, [ready, latitude, longitude, props.radius, mapPoints]);
  useEffect(() => {
    if (!ready) return;
    const { L, map } = ready,
      markers = L.layerGroup().addTo(map);
    props.points.forEach((p) => {
      const blocked = p.legal_status === 'blocked',
        picked = p.id === props.selectedId;
      const icon = document.createElement('div');
      icon.className =
        'foodies-pin' +
        (picked ? ' selected' : '') +
        (blocked ? ' blocked' : '');
      const value = document.createElement('span');
      value.textContent = blocked
        ? '⊘'
        : p.health?.score != null
          ? String(Math.round(p.health.score))
          : '•';
      icon.append(value);
      const marker = L.marker([p.latitude, p.longitude], {
        title: 'Show ' + p.name,
        alt: 'Show ' + p.name,
        zIndexOffset: picked ? 1000 : 0,
        icon: L.divIcon({
          html: icon,
          className: '',
          iconSize: [34, 34],
          iconAnchor: [10, 34],
        }),
      }).addTo(markers);
      marker.on('click', () => onSelect.current(p.id));
      if (picked) {
        const text = document.createElement('div');
        text.textContent = p.name;
        const gross = p.sales_estimate?.gross_usd_per_minute;
        if (!blocked && gross != null) {
          const sales = document.createElement('strong');
          sales.textContent = '$' + gross.toFixed(2) + '/min modeled';
          text.append(sales);
        }
        marker.bindTooltip(text, {
          permanent: true,
          direction: 'top',
          offset: [5, -34],
          className: 'foodies-pin-label',
        });
      }
    });
    return () => {
      markers.remove();
    };
  }, [ready, props.points, props.selectedId]);
  return (
    <div
      style={{
        position: 'relative',
        flex: 1,
        display: 'flex',
        width: '100%',
        minHeight: 230,
      }}
    >
      <div
        className="foodies-live-map"
        ref={container}
        role="region"
        aria-label="NYC location discovery map"
      />
      {moved && ready && (
        <button
          className="foodies-map-control"
          disabled={props.disabled}
          onClick={() => {
            setMoved(false);
            const c = ready.map.getCenter();
            props.onSearchCenter({ latitude: c.lat, longitude: c.lng });
          }}
        >
          Search this map area
        </button>
      )}
      {props.points.some((p) => p.health?.score != null) && (
        <span className="foodies-map-legend">Pins · health / 100</span>
      )}
      {failed && (
        <span className="foodies-map-failure">Street tiles unavailable</span>
      )}
    </div>
  );
}
