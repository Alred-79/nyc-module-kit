"""Run Person 1's real FastAPI app (backend/main.py) with a stand-in for the AI model.

Lets anyone try the frontend's live mode without AWS Bedrock keys. Only the model is replaced:
trips, preferences, find_places, propose_stop and the confirm step are the team's own code,
so this also checks that the frontend and backend agree on field names.

    pip install fastapi uvicorn
    python3 modules/enroute-waypoint/frontend/dev/stand_in_backend.py      # serves on :8000
    cd modules/enroute-waypoint/frontend && VITE_API_MODE=live npm run dev

The stand-in is not an agent: it reads the cuisine and a "place_id ..." mention from the message
with simple rules, then calls the same tools the real agent would.
"""
import ast
import re
import sys
from pathlib import Path

MODULE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MODULE))

from backend import agent as waypoint_agent  # noqa: E402
from backend import main, mock_tools  # noqa: E402

CUISINES = ("thai", "pizza", "coffee")


class _Message:
    def __init__(self, text):
        self.text = text


def _preferences(context):
    match = re.search(r"\[trip preferences: (\{.*?\})\]", context)
    try:
        return ast.literal_eval(match.group(1)) if match else {}
    except (ValueError, SyntaxError):
        return {}


class StandInAgent:
    def __init__(self, tools):
        self.tools = {tool.__name__: tool for tool in tools}

    def invoke(self, state, config=None):
        context = state["messages"][-1]["content"]
        request = context.splitlines()[-1]
        prefs = _preferences(context)

        wanted = re.search(r"place_id ([\w-]+)", request)
        if wanted:
            every_place = mock_tools.find_places("", max_detour_seconds=1800, exclude_chains=False)
            place = next((p for p in every_place if p["place_id"] == wanted.group(1)), None)
            if place is None:
                return {"messages": [_Message("I can't find that place any more.")]}
            self.tools["propose_stop"](place["place_id"], place["name"], place["lat"], place["lng"], place["detour_seconds"])
            return {"messages": [_Message(f"I've asked you to confirm {place['name']} as a stop.")]}

        cuisine = next((c for c in CUISINES if c in request.lower()), None)
        found = self.tools["find_places"](
            request,
            cuisine=cuisine,
            max_detour_seconds=prefs.get("max_detour_seconds", 300),
            exclude_chains=prefs.get("exclude_chains", True),
        )
        if not found:
            return {"messages": [_Message("Nothing on your route fits that within your detour limit.")]}
        names = ", ".join(p["name"] for p in found)
        return {"messages": [_Message(f"Found {len(found)} on your way: {names}. Grades are from the last inspection, not a guarantee.")]}


def build_agent(extra_tools=(), model=None, on_places=None):
    tools = list(mock_tools.ALL_TOOLS)
    if on_places is not None:
        tools = [waypoint_agent.recording_tool(t, on_places) if t is mock_tools.find_places else t for t in tools]
    return StandInAgent([*tools, *extra_tools])


waypoint_agent.missing_env = lambda: []
waypoint_agent.build_agent = build_agent
app = main.create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
