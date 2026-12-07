import { useEffect, useRef, useState } from "react";
import type { Recommendation, Route } from "../api/types";
import { RecommendationCard } from "./RecommendationCard";
import { useSpeech } from "../hooks/useSpeech";
import { GenUiRenderer } from "../genui/Renderer";
import type { UiBlock } from "../genui/schema";

export type ChatTurn =
  | { role: "user"; text: string }
  | {
      role: "agent";
      text: string;
      recommendations: Recommendation[];
      chainsSkipped: number;
      ui: UiBlock[];
      /** Who chose the layout: the agent (backend sent `ui`) or the app (picked from the results). */
      uiSource: "agent" | "app";
    }
  | { role: "error"; text: string };

type Props = {
  route: Route | null;
  turns: ChatTurn[];
  busy: boolean;
  focusedId: string | null;
  onAsk: (message: string) => void;
  onFocus: (placeId: string) => void;
  onAdd: (rec: Recommendation) => void;
  genUi: boolean;
  onToggleGenUi: () => void;
  onHighlight: (ids: string[]) => void;
  onOpenTab: (tab: "see" | "discover") => void;
};

const EXAMPLES = [
  "Independent Thai, good inspection grade, under 5 minutes extra",
  "A local coffee shop, not a chain",
  "Pizza within 3 minutes",
];

// These show off the generative layouts: a clarifying question, a comparison, a time budget.
const GENUI_EXAMPLES = ["I'm hungry", "Which Thai place has the cleanest inspection?", "Coffee, I'm in a hurry"];

export function AskPanel({ route, turns, busy, focusedId, onAsk, onFocus, onAdd, genUi, onToggleGenUi, onHighlight, onOpenTab }: Props) {
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);
  // Spoken words land in the box so the walker can check them before sending.
  const speech = useSpeech((heard) => setText(heard));

  const lastAnswer = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // A new answer scrolls to its top so it is read from the start; anything else scrolls to the end.
    // Braces matter: newer browsers return a Promise from scrollIntoView, which React must not get.
    const newest = turns[turns.length - 1];
    if (!busy && newest?.role === "agent") lastAnswer.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    else end.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns.length, busy]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!route) return <p className="empty">Set a destination first, then ask for something along the way.</p>;

  const lastAgent = turns.map((t) => t.role).lastIndexOf("agent");

  const send = (msg: string) => {
    if (!msg.trim() || busy) return;
    onAsk(msg.trim());
    setText("");
  };

  return (
    <div className="ask">
      <div className="layout-switch">
        <button type="button" className={`chip${genUi ? " on" : ""}`} aria-pressed={genUi} onClick={onToggleGenUi}>
          {genUi ? "✨ Generative layout" : "▤ Classic layout"}
        </button>
        <span className="muted">{genUi ? "The agent picks how to show each answer" : "Same cards for every answer"}</span>
      </div>
      <div className="chat" aria-live="polite">
        {turns.length === 0 ? (
          <div className="examples">
            <p className="muted">Try asking:</p>
            {(genUi ? GENUI_EXAMPLES : EXAMPLES).map((e) => (
              <button key={e} type="button" className="chip" onClick={() => send(e)}>
                {e}
              </button>
            ))}
          </div>
        ) : null}
        {turns.map((t, i) =>
          t.role === "user" ? (
            <p key={i} className="bubble user">
              {t.text}
            </p>
          ) : t.role === "error" ? (
            <p key={i} className="bubble error" role="alert">
              {t.text}
            </p>
          ) : (
            <div key={i} className="agent-turn" ref={i === lastAgent ? lastAnswer : undefined}>
              {genUi && t.ui.length ? (
                <GenUiRenderer
                  blocks={t.ui}
                  source={t.uiSource}
                  recs={t.recommendations}
                  route={route}
                  focusedId={focusedId}
                  latest={i === lastAgent}
                  onFocus={onFocus}
                  onHighlight={onHighlight}
                  onAdd={onAdd}
                  onAsk={send}
                  onOpenTab={onOpenTab}
                />
              ) : (
                <>
              <p className="bubble agent">{t.text}</p>
              {t.recommendations.map((r) => (
                <RecommendationCard
                  key={r.place_id}
                  rec={r}
                  focused={r.place_id === focusedId}
                  added={route.stops.some((s) => s.place_id === r.place_id)}
                  onFocus={() => onFocus(r.place_id)}
                  onAdd={() => onAdd(r)}
                />
              ))}
                </>
              )}
            </div>
          ),
        )}
        {busy ? <p className="bubble agent typing">Looking along your route…</p> : null}
        <div ref={end} />
      </div>
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault();
          send(text);
        }}
      >
        <label htmlFor="ask-input" className="sr-only">
          Ask for something along your route
        </label>
        <input
          id="ask-input"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={speech.listening ? "Listening…" : "Ask for a place on the way…"}
          enterKeyHint="send"
          autoComplete="off"
        />
        {speech.supported ? (
          <button
            type="button"
            className={`icon mic${speech.listening ? " live" : ""}`}
            aria-label={speech.listening ? "Stop listening" : "Speak your request"}
            onClick={speech.listening ? speech.stop : speech.start}
          >
            🎤
          </button>
        ) : null}
        <button type="submit" className="primary" disabled={busy || !text.trim()}>
          Ask
        </button>
      </form>
      {speech.error ? <p className="fine" role="status">{speech.error}</p> : null}
    </div>
  );
}
