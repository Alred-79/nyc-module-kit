# Generative UI (beta, for the team to decide on)

In the classic layout, every Ask answer looks the same: a text reply, then cards. With generative UI, the **agent also chooses how to show the answer**:

- a clarifying question with tappable choices
- swipeable cards
- a comparison table
- detour bars against the walker's time limit
- warnings, map highlights and next-step buttons

The app has both. The "Classic / Generative layout" switch at the top of Ask flips between them on the same answers. Open the app with `#genui` to start with generative on.

## The rule that keeps it safe: the agent picks the layout, never the facts

The agent returns **blocks** from a fixed catalog (`src/genui/schema.ts`). A block names places **by id only**. The app looks up every rating, grade, inspection date and detour in the tool results (`recommendations`), so the agent can't put an invented number on screen.

`validateUi()` checks everything before drawing:

- Unknown block types are dropped. There is no HTML, no links and no free-form components.
- Ids the tools didn't return are dropped, so a button can't add a stop that doesn't exist.
- Text is plain, one line and length-capped. Block, option and button counts are capped.
- "Add stop" from a block still opens the "Add to your route?" dialog.
- If nothing valid is left, the app shows the classic cards.

## The catalog

| Block | When the agent uses it |
|---|---|
| `text` | One or two sentences |
| `notice` (`info` / `warn`) | Missing inspection data, nothing found |
| `place_cards` (`list` / `carousel`) | The normal answer |
| `compare_table` (`ids`, `rows`, `highlight`) | "Which is best / cleanest / closest?" Rows: `detour`, `rating`, `grade`, `inspected`, `independent` |
| `detour_budget` (`ids`, `limit_seconds`) | "I'm in a hurry" |
| `choices` (`question`, `options[{label, ask}]`) | A vague request like "I'm hungry": ask back instead of guessing |
| `actions` (`buttons[{label, action}]`) | Next steps: `ask`, `add_stop`, `open_tab` |
| `map_focus` (`ids`) | Show only these places on the map |

## What the backend would do (Person 1 / Person 3)

Add one tool to the Deep Agent, for example `show_ui(blocks)`, whose JSON Schema is the catalog above. The agent calls it last, after the search tools, and the API returns its argument as `ui` next to `recommendations`:

```json
{
  "reply": "Here's how their latest city inspections stack up.",
  "recommendations": [ … from the tools … ],
  "ui": [
    {"type": "text", "text": "Here's how their latest city inspections stack up."},
    {"type": "compare_table", "ids": ["p1", "p2", "p3"], "rows": ["grade", "inspected", "detour"], "highlight": "p1"},
    {"type": "notice", "tone": "warn", "text": "1 place has no city inspection record yet."},
    {"type": "actions", "buttons": [{"label": "Add Sample Thai Kitchen", "action": {"type": "add_stop", "place_id": "p1"}}]}
  ]
}
```

`ui` is optional. A backend that never sends it still works, because the app shows the classic cards.

Until the backend exists, `src/genui/mockPlanner.ts` picks layouts with simple keyword rules so the idea can be shown.

## For the presentation

This connects to the fellowship concepts as **harness engineering**: the model's output is constrained to a typed schema and checked by plain code before anything reaches the user.
