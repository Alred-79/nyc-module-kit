import { useEffect, useRef, useState } from "react";
import maplibregl, { type GeoJSONSource, type Map as MlMap } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import type { LatLng, Recommendation, Route } from "../api/types";
import { formatDistance, formatDuration } from "../lib/format";
import { bearingDeg, columnFeatures } from "../lib/map3d";

const STYLE_SETTING: string = import.meta.env.VITE_MAP_STYLE_URL ?? "https://tiles.openfreemap.org/styles/positron";
// "blank" = no basemap tiles at all (offline demos, or networks that block the tile host).
const BLANK_STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {},
  layers: [{ id: "bg", type: "background", paint: { "background-color": "#e9ece6" } }],
};
const STYLE = STYLE_SETTING === "blank" ? BLANK_STYLE : STYLE_SETTING;
const NYC: [number, number] = [-73.9857, 40.7484];

type Props = {
  route: Route | null;
  position: LatLng | null;
  recommendations: Recommendation[];
  focusedId: string | null;
  onSelect: (placeId: string) => void;
  /** Tilted 3D view: buildings (when the basemap has them) and places as coloured columns. */
  view3d?: boolean;
  /** In 3D, keep the camera behind the walker, facing the next step. */
  follow?: boolean;
  stepTarget?: LatLng | null;
};

const PITCH_3D = 64;
const EMPTY: GeoJSON.FeatureCollection = { type: "FeatureCollection", features: [] };

/** The basemap's building layer, if it has one (OpenFreeMap styles do), so we can extrude it. */
function findBuildingSource(m: MlMap): { source: string; sourceLayer: string } | null {
  for (const layer of m.getStyle().layers ?? []) {
    const l = layer as { source?: string; "source-layer"?: string };
    if (l.source && l["source-layer"] === "building") return { source: l.source, sourceLayer: "building" };
  }
  return null;
}

const lngLat = (p: LatLng): [number, number] => [p.lng, p.lat];

function lineFeature(route: Route | null): GeoJSON.FeatureCollection {
  return {
    type: "FeatureCollection",
    features: route ? [{ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: route.polyline.map(lngLat) } }] : [],
  };
}

function pointFeatures(route: Route | null, recs: Recommendation[], focusedId: string | null): GeoJSON.FeatureCollection {
  const features: GeoJSON.Feature[] = [];
  if (route) {
    features.push({ type: "Feature", properties: { kind: "dest" }, geometry: { type: "Point", coordinates: lngLat(route.destination.location) } });
    route.stops.forEach((s) =>
      features.push({ type: "Feature", properties: { kind: "stop", id: s.place_id }, geometry: { type: "Point", coordinates: lngLat(s.location) } }),
    );
  }
  recs.forEach((r) =>
    features.push({
      type: "Feature",
      properties: { kind: r.place_id === focusedId ? "focus" : "rec", id: r.place_id },
      geometry: { type: "Point", coordinates: lngLat(r.location) },
    }),
  );
  return { type: "FeatureCollection", features };
}

export function MapView({ route, position, recommendations, focusedId, onSelect, view3d = false, follow = false, stepTarget = null }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<MlMap | null>(null);
  const me = useRef<maplibregl.Marker | null>(null);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;

  useEffect(() => {
    if (!box.current) return;
    let m: MlMap;
    try {
      m = new maplibregl.Map({ container: box.current, style: STYLE, center: NYC, zoom: 13, maxPitch: 75, attributionControl: { compact: true } });
    } catch {
      setFailed(true); // no WebGL on this device
      return;
    }
    map.current = m;
    if (import.meta.env.DEV) (window as unknown as { __waypointMap?: MlMap }).__waypointMap = m; // for debugging only
    m.on("error", (e) => {
      // A failed style or tile load should not blank the app; the text route stays usable.
      if (!m.isStyleLoaded() && String(e.error?.message ?? "").includes("style")) setFailed(true);
    });
    m.on("load", () => {
      m.addSource("route", { type: "geojson", data: lineFeature(null) });
      m.addLayer({ id: "route-casing", type: "line", source: "route", paint: { "line-color": "#ffffff", "line-width": 9 }, layout: { "line-cap": "round", "line-join": "round" } });
      m.addLayer({ id: "route-line", type: "line", source: "route", paint: { "line-color": "#16794f", "line-width": 5 }, layout: { "line-cap": "round", "line-join": "round" } });
      m.addSource("points", { type: "geojson", data: pointFeatures(null, [], null) });
      m.addLayer({
        id: "points",
        type: "circle",
        source: "points",
        paint: {
          "circle-radius": ["match", ["get", "kind"], "dest", 9, "focus", 10, "stop", 8, 7],
          "circle-color": ["match", ["get", "kind"], "dest", "#0f3d2e", "stop", "#16794f", "focus", "#e2683c", "#f2a65a"],
          "circle-stroke-color": "#ffffff",
          "circle-stroke-width": 2.5,
        },
      });
      m.on("click", "points", (e) => {
        const id = e.features?.[0]?.properties?.id;
        if (typeof id === "string") onSelectRef.current(id);
      });

      // 3D layers start hidden; the view3d effect turns them on.
      const buildings = findBuildingSource(m);
      if (buildings) {
        try {
          m.addLayer(
            {
              id: "wp-buildings-3d",
              type: "fill-extrusion",
              source: buildings.source,
              "source-layer": buildings.sourceLayer,
              minzoom: 14,
              layout: { visibility: "none" },
              paint: {
                "fill-extrusion-color": "#d9dcd6",
                "fill-extrusion-height": ["coalesce", ["get", "render_height"], ["get", "height"], 12],
                "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], ["get", "min_height"], 0],
                "fill-extrusion-opacity": 0.75,
              },
            },
            "route-casing",
          );
        } catch {
          /* basemap without usable heights: the columns and tilt still work */
        }
      }
      // A sky and haze toward the horizon, so the tilt reads as depth even before buildings load.
      try {
        m.setSky({ "sky-color": "#bcd7ec", "horizon-color": "#eef3f5", "fog-color": "#eef3f5", "sky-horizon-blend": 0.6, "horizon-fog-blend": 0.6, "fog-ground-blend": 0.4 });
      } catch {
        /* older renderer: no sky */
      }
      m.addSource("columns", { type: "geojson", data: EMPTY });
      m.addLayer({
        id: "columns-3d",
        type: "fill-extrusion",
        source: "columns",
        layout: { visibility: "none" },
        paint: {
          "fill-extrusion-color": ["get", "color"],
          // Taller when zoomed out, so columns stay visible over a whole walk; true-ish size up close.
          // (zoom must be the outermost input, so the multiplier sits inside each stop)
          "fill-extrusion-height": ["interpolate", ["linear"], ["zoom"], 13, ["*", ["get", "height"], 4], 15, ["*", ["get", "height"], 1.8], 17, ["get", "height"]],
          "fill-extrusion-base": 0,
          "fill-extrusion-opacity": 0.92,
        },
      });
      m.on("click", "columns-3d", (e) => {
        const id = e.features?.[0]?.properties?.id;
        if (typeof id === "string") onSelectRef.current(id);
      });
      setReady(true);
    });
    return () => m.remove();
  }, []);

  useEffect(() => {
    const m = map.current;
    if (!m || !ready) return;
    (m.getSource("route") as GeoJSONSource).setData(lineFeature(route));
    (m.getSource("points") as GeoJSONSource).setData(pointFeatures(route, recommendations, focusedId));
    (m.getSource("columns") as GeoJSONSource | undefined)?.setData(columnFeatures(route, recommendations, focusedId));
  }, [route, recommendations, focusedId, ready]);

  // Switch between flat and tilted views, with a short camera move so the change is easy to follow.
  useEffect(() => {
    const m = map.current;
    if (!m || !ready) return;
    const vis = view3d ? "visible" : "none";
    for (const id of ["columns-3d", "wp-buildings-3d"]) if (m.getLayer(id)) m.setLayoutProperty(id, "visibility", vis);
    const bearing = view3d ? -28 : 0;
    const pitch = view3d ? PITCH_3D : 0;
    if (route && route.polyline.length >= 2) {
      // Frame the whole walk from the new angle, so nothing ends up off screen.
      const b = new maplibregl.LngLatBounds();
      route.polyline.forEach((p) => b.extend(lngLat(p)));
      // Tilted, the far end of the walk shrinks toward the horizon, so it can sit tighter in the frame.
      const pad = view3d ? { top: 130, bottom: 40, left: 30, right: 30 } : { top: 170, bottom: 90, left: 40, right: 40 };
      const cam = m.cameraForBounds(b, { padding: pad, bearing });
      if (cam) {
        m.easeTo({ ...cam, bearing, pitch, zoom: (cam.zoom ?? m.getZoom()) + (view3d ? 0.5 : 0), duration: 900 });
        return;
      }
    }
    m.easeTo({ pitch, bearing, duration: 900 });
  }, [view3d, ready]); // eslint-disable-line react-hooks/exhaustive-deps

  // Walk-along camera: behind the walker, looking toward the next verified step.
  useEffect(() => {
    const m = map.current;
    if (!m || !ready || !view3d || !follow || !position) return;
    const bearing = stepTarget ? bearingDeg(position, stepTarget) : m.getBearing();
    m.easeTo({ center: [position.lng, position.lat], bearing, pitch: 70, zoom: 17.2, duration: 950 });
  }, [position, follow, view3d, ready, stepTarget?.lat, stepTarget?.lng]); // eslint-disable-line react-hooks/exhaustive-deps

  // Fit the whole route when it changes (new destination or a stop added).
  useEffect(() => {
    const m = map.current;
    if (!m || !ready || !route || route.polyline.length < 2) return;
    const b = new maplibregl.LngLatBounds();
    route.polyline.forEach((p) => b.extend(lngLat(p)));
    m.fitBounds(b, { padding: { top: 170, bottom: 90, left: 40, right: 40 }, duration: 600, pitch: m.getPitch(), bearing: m.getBearing() });
  }, [route?.route_id, route?.stops.length, ready]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const m = map.current;
    if (!m || !ready) return;
    if (!position) {
      me.current?.remove();
      me.current = null;
      return;
    }
    if (!me.current) {
      const el = document.createElement("div");
      el.className = "me-dot";
      el.setAttribute("aria-label", "Your position");
      me.current = new maplibregl.Marker({ element: el }).setLngLat(lngLat(position)).addTo(m);
    } else {
      me.current.setLngLat(lngLat(position));
    }
  }, [position, ready]);

  if (failed) {
    return (
      <div className="map map-fallback" role="region" aria-label="Route as text">
        <p className="muted">The map couldn't load on this device. Here is your route as text.</p>
        {route ? (
          <ol>
            {route.steps.map((s, i) => (
              <li key={i}>
                {s.instruction} <span className="muted">· {formatDistance(s.distance_m)}</span>
              </li>
            ))}
          </ol>
        ) : null}
        {route ? <p className="muted">{formatDuration(route.duration_s)} total</p> : null}
      </div>
    );
  }

  return <div ref={box} className="map" role="region" aria-label="Map" />;
}
