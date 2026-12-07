"""Run the team's real backend (backend/main.py) with stand-ins for the two AI calls.

Lets anyone try the frontend's live mode with no AWS keys and no internet. Only the model calls
are replaced: trips, routes (NAV_MODE=offline replays saved data), places, inspections, Discover,
proposals, stop confirmation and removal, elevator intake, reports, the elevator check and saved
subway trips are all the team's own code. So this also checks that the frontend and backend agree.

    pip install fastapi uvicorn pillow
    python3 modules/enroute-waypoint/frontend/dev/stand_in_backend.py      # serves on :8000
    cd modules/enroute-waypoint/frontend && VITE_API_MODE=live npm run dev

The stand-ins are not AI:
- the chat "agent" reads a cuisine word or a "place_id ..." mention, then calls the same tools
  the real agent would (find_places, propose_stop);
- the photo "model" always reports a clear photo with a "Broadway" street sign, so See shows a
  match on Broadway steps and the fallback elsewhere.
"""
import json
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("NAV_MODE", "offline")
MODULE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(MODULE))

from backend import agent as waypoint_agent  # noqa: E402
from backend import main, trip_tools  # noqa: E402

CUISINES = ("thai", "pizza", "coffee", "cafe", "bakery", "books")


class _Message:
    def __init__(self, text):
        self.text = text


class StandInAgent:
    def __init__(self, tools):
        self.tools = {getattr(tool, "__name__", ""): tool for tool in tools}

    def invoke(self, state, config=None):
        request = state["messages"][-1]["content"].splitlines()[-1]
        wanted = re.search(r"place_id ([\w:.-]+)", request)
        if wanted:
            answer = self.tools["propose_stop"](wanted.group(1))
            return {"messages": [_Message(f"I've asked you to confirm the stop ({answer.split(' sent')[0]}).")]}
        cuisine = next((c for c in CUISINES if c in request.lower()), None)
        found = self.tools["find_places"](request, cuisine=cuisine)
        if not found:
            return {"messages": [_Message("Nothing on your route fits that within your detour limit.")]}
        names = ", ".join(p["name"] if isinstance(p, dict) else str(p) for p in found[:3])
        return {"messages": [_Message(f"Found these on your way: {names}. Grades are from the last inspection, not a guarantee.")]}


def stand_in_photo_model(image_bytes, image_format, prompt, *args, **kwargs):
    return json.dumps({"street_signs": ["Broadway"], "landmarks": [], "businesses": [],
                       "image_quality": "clear", "scene": "a street corner"})


def build_agent(extra_tools=(), model=None):
    return StandInAgent(list(extra_tools))


_init = trip_tools.TripTools.__init__


def _init_with_stand_in(self, *args, call_model=None, **kwargs):
    _init(self, *args, call_model=call_model or stand_in_photo_model, **kwargs)


trip_tools.TripTools.__init__ = _init_with_stand_in
waypoint_agent.missing_env = lambda: []
waypoint_agent.build_agent = build_agent
app = main.create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
