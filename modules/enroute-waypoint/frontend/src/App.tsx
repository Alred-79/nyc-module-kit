import { useEffect, useMemo, useRef, useState } from "react";
import type { Preferences, Recommendation, Route } from "./api/types";
import { API_MODE, api, capabilities } from "./api/client";
import { MapView } from "./components/MapView";
import { TripBar } from "./components/TripBar";
import { AskPanel, type ChatTurn } from "./components/AskPanel";
import { SeePanel } from "./components/SeePanel";
import { DiscoverPanel } from "./components/DiscoverPanel";
import { ConfirmStop } from "./components/ConfirmStop";
import { SettingsSheet } from "./components/SettingsSheet";
import { SubwayPanel } from "./subway/SubwayPanel";
import { useLocation } from "./hooks/useLocation";
import { useOnline } from "./hooks/useOnline";
import { nextStepIndex } from "./lib/geo";
import { decideDiscover, initialGate, recordCheck, recordSuggestion, type GateState } from "./lib/discoverGate";
import { parseDetourLimit } from "./lib/format";
import { loadPrefs, savePrefs } from "./lib/prefs";
import { DEMO_SCRIPT, type DemoStep } from "./lib/demo";
import { validateUi } from "./genui/schema";
import { layoutFor } from "./genui/planner";

type Tab = "ask" | "see" | "discover" | "subway";
type Toast = { text: string; rec?: Recommendation; undoStopId?: string };

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const nowSeconds = () => Math.floor(Date.now() / 1000);

export default function App() {
  const [route, setRoute] = useState<Route | null>(null);
  const [routeLoading, setRouteLoading] = useState(false);
  const [routeError, setRouteError] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("ask");
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [asking, setAsking] = useState(false);
  const [focusedId, setFocusedId] = useState<string | null>(null);
  const [pending, setPending] = useState<Recommendation | null>(null);
  // Set when the backend agent proposed the stop; confirming then answers that proposal.
  const [proposalId, setProposalId] = useState<string | null>(null);
  const [view3d, setView3d] = useState(() => typeof location !== "undefined" && location.hash === "#3d");
  const [confirming, setConfirming] = useState(false);
  const [toast, setToast] = useState<Toast | null>(null);
  const [gate, setGate] = useState<GateState>(initialGate());
  const [gateStatus, setGateStatus] = useState("Discover is off");
  const [suggestions, setSuggestions] = useState<Recommendation[]>([]);
  const [prefs, setPrefsState] = useState<Preferences>(loadPrefs);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [demo, setDemo] = useState<DemoStep | null>(null);
  const [demoPhotoKey, setDemoPhotoKey] = useState(0);
  // Generative layout is a beta the team is trying out; open the app with #genui to start with it on.
  const [genUi, setGenUi] = useState(() => typeof location !== "undefined" && location.hash === "#genui");
  const [highlightIds, setHighlightIds] = useState<string[]>([]);
  const discovering = useRef(false);
  // Reports and saved subway trips are tied to the walk's trip_id; before a walk, to this visit only.
  const visitId = useRef(`visit-${Math.random().toString(36).slice(2, 10)}`);
  const demoCancelled = useRef(false);

  const online = useOnline();
  const loc = useLocation(route?.polyline ?? null);
  const stepIndex = useMemo(() => (route ? nextStepIndex(route.steps, loc.position) : 0), [route, loc.position]);

  const setPrefs = (p: Preferences) => {
    setPrefsState(p);
    savePrefs(p);
  };

  const allRecsUnfiltered = useMemo(() => {
    const last = [...turns].reverse().find((t) => t.role === "agent");
    const fromAsk = last && last.role === "agent" ? last.recommendations : [];
    return [...fromAsk, ...suggestions.filter((s) => !fromAsk.some((r) => r.place_id === s.place_id))].filter(
      (r) => !route?.stops.some((s) => s.place_id === r.place_id),
    );
  }, [turns, suggestions, route]);
  // In the generative layout the agent can ask the map to show only some places.
  const allRecs = genUi && highlightIds.length ? allRecsUnfiltered.filter((r) => highlightIds.includes(r.place_id)) : allRecsUnfiltered;

  async function planRoute(destination: string, start: string): Promise<Route | null> {
    setRouteLoading(true);
    setRouteError(null);
    try {
      const origin = loc.mode === "gps" && loc.gpsStatus === "on" && loc.position ? loc.position : start || "Union Square";
      const r = await api.route({ origin, destination, preferences: prefs, optedIn: gate.optedIn });
      setRoute(r);
      setTurns([]);
      setSuggestions([]);
      setFocusedId(null);
      setGate((g) => initialGate(g.optedIn, true));
      return r;
    } catch (e) {
      setRouteError(e instanceof Error ? e.message : "Couldn't plan that route.");
      return null;
    } finally {
      setRouteLoading(false);
    }
  }

  /** `shown` is what the chat displays when it differs from what is sent (e.g. without the place id). */
  async function ask(message: string, shown = message): Promise<Recommendation[]> {
    if (!route) return [];
    setTurns((t) => [...t, { role: "user", text: shown }]);
    setAsking(true);
    try {
      const limit = parseDetourLimit(message);
      const res = await api.ask({
        route_id: route.route_id,
        message,
        location: loc.position,
        max_detour_seconds: limit,
        preferences: prefs,
        optedIn: gate.optedIn,
      });
      const ids = res.recommendations.map((r) => r.place_id);
      // The agent's own layout when the backend sends one; otherwise the app picks one from the real results.
      const agentUi = validateUi(res.ui, ids);
      const proposed = res.pending ? [{ type: "text", text: res.reply }, { type: "place_cards", ids: [res.pending.place_id], layout: "list" }] : null;
      const ui = agentUi.length ? agentUi : validateUi(proposed ?? layoutFor(message, res.recommendations, limit ?? prefs.max_detour_seconds), ids);
      setHighlightIds([]);
      setTurns((t) => [
        ...t,
        { role: "agent", text: res.reply, recommendations: res.recommendations, chainsSkipped: res.chains_skipped, ui, uiSource: agentUi.length ? "agent" : "app" },
      ]);
      if (res.pending) {
        const rec = res.recommendations.find((r) => r.place_id === res.pending!.place_id);
        if (rec) {
          setProposalId(res.pending.proposal_id);
          setPending(rec);
        }
      }
      return res.recommendations;
    } catch (e) {
      setTurns((t) => [...t, { role: "error", text: e instanceof Error ? e.message : "Something went wrong." }]);
      return [];
    } finally {
      setAsking(false);
    }
  }

  /** "Add stop" on a card. With the real backend only the agent can propose a stop, so we ask it to. */
  async function requestStop(rec: Recommendation) {
    if (!capabilities.stopsViaAgent) {
      setPending(rec);
      return;
    }
    setTab("ask");
    await ask(`Add ${rec.name} (place_id ${rec.place_id}) to my route as a stop.`, `Add ${rec.name} as a stop`);
  }

  async function confirmStop(rec: Recommendation | null = pending) {
    if (!route || !rec) return;
    setConfirming(true);
    try {
      const res = await api.confirmStop({ route_id: route.route_id, place_id: rec.place_id, proposal_id: proposalId ?? undefined });
      setRoute(res.route);
      setToast({ text: `${rec.name} added. Route updated.`, undoStopId: capabilities.removeStop ? rec.place_id : undefined });
      setPending(null);
      setProposalId(null);
    } catch (e) {
      setToast({ text: e instanceof Error ? e.message : "Couldn't add that stop." });
    } finally {
      setConfirming(false);
    }
  }

  async function declinePending() {
    const id = proposalId;
    setPending(null);
    setProposalId(null);
    if (id && route) await api.declineStop({ route_id: route.route_id, proposal_id: id }).catch(() => undefined);
  }

  async function removeStop(id: string) {
    if (!route) return;
    const name = route.stops.find((s) => s.place_id === id)?.name ?? "Stop";
    try {
      const res = await api.removeStop({ route_id: route.route_id, place_id: id });
      setRoute(res.route);
      setToast({ text: `${name} removed. Same destination.` });
    } catch (e) {
      setToast({ text: e instanceof Error ? e.message : "Couldn't remove that stop." });
    }
  }

  // Discover. With the real backend, every location update goes to /discover, which applies
  // Person 3's rules itself and never calls a model (docs/api-contracts.md). In mock mode the
  // same rules run here, and the mock is asked only when they say "check".
  const lastSent = useRef(0);
  const showSuggestion = (s: Recommendation) => {
    setSuggestions((list) => (list.some((x) => x.place_id === s.place_id) ? list : [s, ...list]));
    setToast({ text: `Nearby: ${s.name}, ${s.category.toLowerCase()}`, rec: s });
  };
  useEffect(() => {
    if (!capabilities.discoverServerGated || !gate.optedIn || !route || !loc.position || discovering.current) return;
    // GPS can fire several times a second; one update every 3 s is plenty at walking speed.
    if (Date.now() - lastSent.current < 3000) return;
    lastSent.current = Date.now();
    discovering.current = true;
    api
      .discover({ route_id: route.route_id, location: loc.position, already_suggested: [], preferences: prefs, optedIn: true })
      .then((res) => {
        setGateStatus(res.reason);
        if (res.suggestion) showSuggestion(res.suggestion);
      })
      .catch((e) => setGateStatus(e instanceof Error ? e.message : "Couldn't check for suggestions."))
      .finally(() => {
        discovering.current = false;
      });
  }, [loc.position, gate.optedIn, route?.route_id]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (capabilities.discoverServerGated || !gate.optedIn || !route || !loc.position || discovering.current) return;
    const position = loc.position;
    const decision = decideDiscover(gate, position, nowSeconds());
    setGateStatus(decision.reason);
    if (decision.action === "skip") return;
    setGate((g) => recordCheck(g, position));
    if (decision.action === "baseline") return;
    discovering.current = true;
    api
      .discover({ route_id: route.route_id, location: position, already_suggested: suggestions.map((s) => s.place_id), preferences: prefs })
      .then((res) => {
        setGateStatus(res.reason);
        if (res.suggestion) {
          setGate((g) => recordSuggestion(g, nowSeconds()));
          showSuggestion(res.suggestion);
        }
      })
      .catch(() => setGateStatus("Couldn't check for suggestions; will try after you walk a bit more."))
      .finally(() => {
        discovering.current = false;
      });
  }, [loc.position, gate.optedIn, route?.route_id]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!toast) return;
    const id = window.setTimeout(() => setToast(null), toast.undoStopId ? 8000 : 6000);
    return () => window.clearTimeout(id);
  }, [toast]);

  // Demo walk for the presentation. Each step calls the same functions a person would.
  const actions = useRef({ planRoute, ask, confirmStop, setTab, setPending, setDemoPhotoKey, setGate, setGateStatus, startWalk: loc.startWalk, useSimulated: loc.useSimulated });
  actions.current = { planRoute, ask, confirmStop, setTab, setPending, setDemoPhotoKey, setGate, setGateStatus, startWalk: loc.startWalk, useSimulated: loc.useSimulated };

  async function playDemo() {
    setSettingsOpen(false);
    demoCancelled.current = false;
    const a = () => actions.current;
    const step = async (s: DemoStep, ms: number) => {
      if (demoCancelled.current) throw new Error("stopped");
      setDemo(s);
      await sleep(ms);
    };
    try {
      a().useSimulated();
      await step(DEMO_SCRIPT[0], 1200);
      const r = await a().planRoute("Tompkins Square Park", "Union Square");
      if (!r) throw new Error("no route");
      await sleep(1400);
      await step(DEMO_SCRIPT[1], 800);
      a().setTab("ask");
      const recs = await a().ask("Independent Thai, good inspection grade, under 5 minutes extra");
      await sleep(2200);
      await step(DEMO_SCRIPT[2], 600);
      if (recs[0]) a().setPending(recs[0]);
      await sleep(2000);
      await a().confirmStop(recs[0]);
      await sleep(2000);
      await step(DEMO_SCRIPT[3], 600);
      a().setTab("see");
      await sleep(900);
      a().setDemoPhotoKey((k) => k + 1);
      await sleep(3500);
      await step(DEMO_SCRIPT[4], 600);
      a().setTab("discover");
      a().setGate(initialGate(true, true));
      a().setGateStatus("Starting point saved. Suggestions begin after you walk a bit.");
      await sleep(800);
      a().startWalk();
      await sleep(9000);
      await step(DEMO_SCRIPT[5], 4000);
    } catch {
      /* stopped or failed; leave the app where it is */
    } finally {
      setDemo(null);
    }
  }

  const simulatedData = API_MODE === "mock" || route?.simulated;
  const gpsLabel =
    loc.mode === "gps" && loc.gpsStatus === "on"
      ? `📍 Your location${loc.accuracyM !== null ? ` (±${Math.round(loc.accuracyM)} m)` : ""}`
      : null;

  return (
    <div className={`app${tab === "subway" ? " subway-mode" : ""}`}>
      <div className="map-wrap">
        <MapView
          route={route}
          position={loc.position}
          recommendations={allRecs}
          focusedId={focusedId}
          onSelect={setFocusedId}
          view3d={view3d}
          follow={view3d && (loc.walking || loc.gpsStatus === "on")}
          stepTarget={route?.steps[Math.min(stepIndex + 1, route.steps.length - 1)]?.location ?? null}
        />
        <TripBar
          route={route}
          loading={routeLoading}
          gpsLabel={gpsLabel}
          onSubmit={(d, s) => void planRoute(d, s)}
          onRemoveStop={capabilities.removeStop ? removeStop : undefined}
          onOpenSettings={() => setSettingsOpen(true)}
        />
        <div className="map-badges">
          {simulatedData ? <span className="badge sim">{API_MODE === "live" ? "Live agent" : "Simulated data"}</span> : null}
          <button type="button" className={`badge${view3d ? " on" : ""}`} aria-pressed={view3d} onClick={() => setView3d((v) => !v)}>
            {view3d ? "▣ 2D" : "⛰ 3D"}
          </button>
          <button type="button" className="badge" onClick={() => setSettingsOpen(true)} title="Location source">
            {loc.mode === "gps" ? `📍 GPS ${loc.gpsStatus === "on" ? "on" : loc.gpsStatus}` : "🗽 NYC simulation"}
          </button>
        </div>
        {!online ? (
          <p className="map-error" role="status">
            You're offline. Your route stays on screen; Ask, See and Discover need a connection.
          </p>
        ) : routeError ? (
          <p className="map-error" role="alert">{routeError}</p>
        ) : loc.gpsStatus === "denied" ? (
          <p className="map-error" role="status">Location is off, so the simulated walk is on. Type a start point instead.</p>
        ) : loc.gpsStatus === "unavailable" ? (
          <p className="map-error" role="status">GPS needs an https page on phones. Using the simulated walk.</p>
        ) : null}
      </div>

      <section className="sheet">
        <nav className="tabs" role="tablist">
          {(["ask", "see", "discover", "subway"] as Tab[]).map((t) => (
            <button key={t} role="tab" aria-selected={tab === t} className={tab === t ? "active" : ""} onClick={() => setTab(t)}>
              {t === "ask" ? "💬 Ask" : t === "see" ? "📷 See" : t === "discover" ? "✨ Discover" : "🚇 Subway"}
              {t === "discover" && gate.optedIn ? <span className="dot" aria-label="on" /> : null}
            </button>
          ))}
        </nav>
        <div className="panel">
          {tab === "ask" ? (
            <AskPanel
              route={route}
              turns={turns}
              busy={asking}
              focusedId={focusedId}
              onAsk={(m) => void ask(m)}
              onFocus={setFocusedId}
              onAdd={(r) => void requestStop(r)}
              genUi={genUi}
              onToggleGenUi={() => setGenUi((g) => !g)}
              onHighlight={setHighlightIds}
              onOpenTab={setTab}
            />
          ) : tab === "subway" ? null : tab === "see" ? (
            <SeePanel route={route} stepIndex={stepIndex} position={loc.position} demoPhotoKey={demoPhotoKey} connected={capabilities.see} />
          ) : (
            <DiscoverPanel
              route={route}
              optedIn={gate.optedIn}
              status={gateStatus}
              suggestions={suggestions}
              walking={loc.walking}
              simulated={loc.mode === "simulated"}
              onToggle={(on) => {
                setGate(initialGate(on, !!route));
                setGateStatus(on ? "Starting point saved. Suggestions begin after you walk a bit." : "Discover is off");
              }}
              onAdd={(r) => void requestStop(r)}
              onWalk={loc.startWalk}
              connected={capabilities.discover}
            />
          )}
          {/* Stays mounted so a half-written report or a saved trip survives switching tabs. */}
          <div hidden={tab !== "subway"}>
            <SubwayPanel sessionId={route?.route_id ?? visitId.current} active={tab === "subway"} />
          </div>
        </div>
      </section>

      {demo ? (
        <div className="demo-bar" role="status">
          <span className="demo-n">{demo.n}/5</span>
          <span className="demo-text">
            <strong>{demo.title}</strong> {demo.say}
          </span>
          <button type="button" className="small ghost" onClick={() => (demoCancelled.current = true)}>
            Stop
          </button>
        </div>
      ) : null}

      {toast ? (
        <div className="toast" role="status">
          <span>{toast.text}</span>
          {toast.rec ? (
            <button type="button" className="small" onClick={() => { void requestStop(toast.rec!); setToast(null); }}>
              View
            </button>
          ) : null}
          {toast.undoStopId ? (
            <button type="button" className="small" onClick={() => { void removeStop(toast.undoStopId!); setToast(null); }}>
              Undo
            </button>
          ) : null}
          <button type="button" className="small ghost" aria-label="Dismiss" onClick={() => setToast(null)}>
            ✕
          </button>
        </div>
      ) : null}

      {pending ? (
        <ConfirmStop rec={pending} busy={confirming} fromAgent={!!proposalId} onConfirm={() => void confirmStop()} onCancel={() => void declinePending()} />
      ) : null}

      {settingsOpen ? (
        <SettingsSheet
          prefs={prefs}
          onPrefs={setPrefs}
          locationMode={loc.mode}
          gpsStatus={loc.gpsStatus}
          accuracyM={loc.accuracyM}
          onUseGps={loc.useGps}
          onUseSimulated={loc.useSimulated}
          demoAvailable={API_MODE === "mock"}
          onPlayDemo={() => void playDemo()}
          onClose={() => setSettingsOpen(false)}
        />
      ) : null}
    </div>
  );
}
