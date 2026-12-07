"""Run offline Discover and See demos with ``python -m intelligence.demo_walk``."""

import json
import math
from base64 import b64decode

from .discovery import DiscoverySession, find_similar_places
from .triggers import EARTH_RADIUS_METERS, LAST_CHECK_POSITION, NAVIGATION_ACTIVE, haversine_meters, suggestion_gate_reason
from .vision import analyze_photo


# A single-pixel PNG. The fake model supplies observations independently of it.
SAMPLE_PNG = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAACklEQVR4nGNgAAAAAgABSK+kcQAAAABJRU5ErkJggg==")


def demo_walk():
    print("Discover: simulated walk")
    gps, now = None, 0
    calls = []
    candidates = [
        {"place_id": "cafe-1", "name": "Corner Cafe", "category": "independent cafe",
         "is_known_chain": False, "detour_seconds": 60},
        {"place_id": "cafe-2", "name": "Side Street Coffee", "category": "independent cafe",
         "is_known_chain": False, "detour_seconds": 100},
    ]

    def infer_categories(reference_name):
        calls.append("infer_categories")
        return ["independent cafe"]

    def find_candidates(categories):
        calls.append("find_candidates")
        return [place for place in candidates if place["category"] in categories]

    session = DiscoverySession(lambda: gps, lambda: now, lambda: True, lambda: True,
                               infer_categories, find_candidates)
    reference_name = "Example Coffee Roaster"
    previous_meters = 0
    for now, meters, user_requested in (
        (0, 0, False), (10, 50, False), (30, 230, False),
        (75, 460, False), (80, 460, True), (200, 690, False),
    ):
        gps = {"lat": 0, "lng": math.degrees(meters / EARTH_RADIUS_METERS)}
        state = {**session.state, NAVIGATION_ACTIVE: session.get_navigation_active()}
        previous_check = state.get(LAST_CHECK_POSITION)
        distance = (
            haversine_meters(previous_check["lat"], previous_check["lng"], gps["lat"], gps["lng"])
            if previous_check else 0
        )
        opted_in = session.get_opted_in()
        gate = suggestion_gate_reason(state, gps, now, opted_in, session.settings, user_requested=user_requested)
        calls.clear()
        if user_requested:
            kind = "explicit"
            suggestions = session.find_similar_places(reference_name)
        else:
            kind = "GPS"
            result = find_similar_places(
                reference_name, state=state, gps=gps, now=now, opted_in=opted_in,
                infer_categories=session.infer_categories, find_candidates=session.find_candidates,
                settings=session.settings,
            )
            session.state = result["state"]
            suggestions = result["suggestions"]
        suggestion = suggestions[0]["name"] if suggestions else "none"
        print(f"{now:>3}s {kind:<8} moved={meters - previous_meters} m, since check={distance:.0f} m, "
              f"gate={gate or 'passed'}, dependencies={', '.join(calls) or 'none'}, suggestion={suggestion}")
        previous_meters = meters


def demo_photos():
    print("\nSee: simulated photo replies")
    gps = {"lat": 40.74, "lng": -73.99}
    verified_instruction = {"street_name": "E 23rd Street", "direction_icon": "right"}
    for label, quality, sign in (
        ("Clear match", "clear", "E 23RD St."),
        ("Blurry", "blurry", "E 23RD St."),
        ("Wrong street", "clear", "W 23rd St"),
    ):
        reply = json.dumps({"street_signs": [sign], "landmarks": [], "businesses": [], "image_quality": quality})

        def fake_model(image_bytes, image_format, prompt):
            return reply

        result = analyze_photo(SAMPLE_PNG, gps, verified_instruction, call_model=fake_model)
        print(f"{label}: {json.dumps(result)}")


if __name__ == "__main__":
    demo_walk()
    demo_photos()
