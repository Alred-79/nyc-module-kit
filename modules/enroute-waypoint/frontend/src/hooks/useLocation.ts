import { useCallback, useEffect, useRef, useState } from "react";
import type { LatLng } from "../api/types";
import { lineLengthM, pointAlong } from "../lib/geo";

export type LocationMode = "simulated" | "gps";
export type GpsStatus = "off" | "asking" | "on" | "denied" | "unavailable" | "error";

/** Simulated walk speed: faster than real walking so a demo covers the route in about a minute. */
const SIM_METRES_PER_TICK = 30;
const SIM_TICK_MS = 1000;

/**
 * Where the walker is. In simulated mode the dot moves along the route on request;
 * in GPS mode it follows the phone, but only after the person taps to allow it.
 * Positions are kept in memory only, never stored or sent as history.
 */
export function useLocation(route: LatLng[] | null) {
  const [mode, setMode] = useState<LocationMode>("simulated");
  const [position, setPosition] = useState<LatLng | null>(null);
  const [gpsStatus, setGpsStatus] = useState<GpsStatus>("off");
  const [accuracyM, setAccuracyM] = useState<number | null>(null);
  const [walking, setWalking] = useState(false);
  const travelled = useRef(0);
  const watchId = useRef<number | null>(null);
  const deniedOnce = useRef(false);

  // Reset the simulated walker to the start whenever a new route arrives.
  useEffect(() => {
    if (mode === "simulated" && route && route.length) {
      travelled.current = 0;
      setPosition(route[0]);
      setWalking(false);
    }
  }, [route, mode]);

  useEffect(() => {
    if (!walking || mode !== "simulated" || !route) return;
    const total = lineLengthM(route);
    const id = window.setInterval(() => {
      travelled.current = Math.min(total, travelled.current + SIM_METRES_PER_TICK);
      setPosition(pointAlong(route, travelled.current));
      if (travelled.current >= total) setWalking(false);
    }, SIM_TICK_MS);
    return () => window.clearInterval(id);
  }, [walking, mode, route]);

  const stopGps = useCallback(() => {
    if (watchId.current !== null) navigator.geolocation.clearWatch(watchId.current);
    watchId.current = null;
  }, []);

  useEffect(() => stopGps, [stopGps]);

  const useSimulated = useCallback(() => {
    stopGps();
    setMode("simulated");
    setGpsStatus("off");
    setAccuracyM(null);
    travelled.current = 0;
    setPosition(route?.[0] ?? null);
  }, [route, stopGps]);

  /** Must be called from a tap. Never asks again after the person said no. */
  const useGps = useCallback(() => {
    if (deniedOnce.current) {
      setGpsStatus("denied");
      return;
    }
    if (!("geolocation" in navigator)) {
      setGpsStatus("unavailable");
      return;
    }
    if (!window.isSecureContext) {
      // Phones only share location with https pages (localhost is allowed).
      setGpsStatus("unavailable");
      return;
    }
    setWalking(false);
    setMode("gps");
    setGpsStatus("asking");
    stopGps();
    watchId.current = navigator.geolocation.watchPosition(
      (p) => {
        setGpsStatus("on");
        setPosition({ lat: p.coords.latitude, lng: p.coords.longitude });
        setAccuracyM(p.coords.accuracy);
      },
      (err) => {
        if (err.code === err.PERMISSION_DENIED) {
          deniedOnce.current = true;
          setGpsStatus("denied");
          stopGps();
          setMode("simulated");
        } else {
          setGpsStatus("error");
        }
      },
      { enableHighAccuracy: true, maximumAge: 5000, timeout: 15000 },
    );
  }, [stopGps]);

  return {
    mode,
    position,
    gpsStatus,
    accuracyM,
    walking,
    startWalk: () => mode === "simulated" && setWalking(true),
    pauseWalk: () => setWalking(false),
    useSimulated,
    useGps,
  };
}
