"""Run the real coordinator on a fixed synthetic route disruption."""
import argparse
from datetime import datetime, timezone
from html import escape
from pathlib import Path

from service import Service
from onboarding import CONSENT_VERSION


def replay_report_lookup(report_id, verification_id):
    """Synthetic stand-in for the owner's report_query: a replayed, verified elevator report."""
    return {
        "report": {"report_id": "fixture-report", "kind": "elevator_out", "state": "verified",
                   "replayed": True, "origin": "replayed"},
        "verification": {"verification_id": "fixture-verification", "report_id": "fixture-report",
                         "result": "verified", "official_status": "disagrees",
                         "sources": [{"name": "MTA elevator feed", "dataset_id": "synthetic",
                                      "as_of": "2026-12-12T13:08:00-05:00"}]},
    }


def build_fixture(window, route_departure_limit):
    circle = "synthetic-builders"
    names = {"demo-1": "Avery", "demo-2": "Chris", "demo-3": "Dana", "demo-4": "Sam"}
    venues = [
        {"venue_id": venue_id, "name": name, "kind": "plaza", "lat": lat, "lon": -74.446,
         "free": True, "verified": True, "opening_hours_verified": True,
         "step_free": True, "open": {"afternoon": True}, "good_for": ["board games"]}
        for venue_id, name, lat in (
            ("fixture-plaza", "Demo plaza", 40.495),
            ("fixture-courtyard", "Demo courtyard", 40.498),
        )
    ]
    event = {"cause": "report", "severity": "high", "change_id": "fixture-change",
             "report_id": "fixture-report", "verification_id": "fixture-verification"}
    service = Service(venues=venues, demo_circle_id=circle,
                      clock=lambda: datetime(2026, 12, 6, 12, tzinfo=timezone.utc),
                      event_validator=lambda payload: payload == event,
                      route_departure_limit=route_departure_limit,
                      report_lookup=replay_report_lookup)
    for member in names:
        service.register_profile({
            "id": member, "age": 27, "home": {"lat": 40.495, "lon": -74.446},
            "interests": ["board games"], "availability": ["sat-afternoon"],
            "budget_max": 0, "max_travel_km": 1.0, "opted_in": True,
        })
        service.post_intent({
            "intent_id": member, "user_id": member, "activity": "board games",
            "area": "new-brunswick-demo", "window": window, "circle_id": circle,
            "constraints": {"step_free": member == "demo-3"},
        })

    plan, = service.form_groups()
    event["plan_id"] = plan["plan_id"]
    return service, plan, event, names


def replay():
    window = ["2026-12-12T14:00:00-05:00", "2026-12-12T16:00:00-05:00"]
    service, plan, event, names = build_fixture(
        window, lambda *_: datetime.fromisoformat("2026-12-12T15:31:00-05:00")
    )
    pid = plan["plan_id"]
    stages = []

    def capture(title):
        visible, = service.list_matches("demo-1")
        stages.append({
            "title": title, "version": visible["version"], "state": visible["status"],
            "venue": visible["venue"]["name"], "start": visible["start"], "end": visible["end"],
            "source": visible.get("update_source"),
            "members": [(name, visible["member_status"][service._plan_pseudonym(plan["plan_id"], member)])
                        for member, name in names.items()],
        })

    def accept(members):
        for member in members:
            service.respond(pid, member, "accept", plan["version"])

    draft = service.draft_member_counter(pid, "demo-1", 1, "busy until 2:30 pm")
    service.respond(pid, "demo-1", "counter", draft["version"], draft["counter"])
    accept(names)
    service.solve_group(pid)
    capture("Original meetup confirmed")
    service.route_affected(dict(event))
    capture("Replayed route report changes the venue")
    accept(("demo-1", "demo-2", "demo-3"))
    service.solve_group(pid)
    capture("Three members approve the new plan")
    accept(("demo-4",))
    service.solve_group(pid)
    capture("Everyone approves the new plan")
    return stages


def cross_group_fixture():
    """Use synthetic onboarding, existing groups and the actual discovery job."""
    now = datetime.fromisoformat("2026-12-06T12:00:00-05:00")
    service = Service(
        clock=lambda: now,
        pseudonym_key=b"borough-buddy-synthetic-replay-key",
        venues=[{
            "venue_id": "demo-library", "name": "Demo library", "kind": "library",
            "lat": 40.495, "lon": -74.446, "indoor": True, "free": True,
            "verified": True, "opening_hours_verified": True, "step_free": True,
            "open": {"afternoon": True}, "good_for": ["board games"],
        }],
    )
    building = {"building_id": "synthetic-building", "lat": 40.495, "lon": -74.446}
    for index in range(16):
        member = f"demo-{index:02d}"
        service.register_onboarding(member, {
            "isAdult": True, "optedInToPlanning": True, "consentVersion": CONSENT_VERSION,
            "interests": ["board-games", "books"], "socialStyle": "easygoing",
            "availability": [{"weekday": 6, "startMinute": 840, "endMinute": 960}],
            "maxGroupSize": 4,
        }, building)
        service.post_intent({
            "intent_id": "intro-" + member, "user_id": member, "activity": "board games",
            "area": "new-brunswick-demo", "window": [
                "2026-12-12T14:00:00-05:00", "2026-12-12T16:00:00-05:00",
            ],
        })
    older_groups = service.form_groups()
    for plan in older_groups:
        for member in plan["participants"]:
            service.respond(plan["plan_id"], member, "accept", 1)
        service.solve_group(plan["plan_id"])
    now = datetime.fromisoformat("2026-12-13T12:00:00-05:00")
    return service, older_groups


def replay_cross_group():
    service, older_groups = cross_group_fixture()
    counts = service.plan_neighbor_meetups()
    fresh_plans = [plan for plan in service.plans.values() if plan.get("_fresh_group")]
    plan = fresh_plans[0]
    members = plan["participants"]
    old_group_count = sum(bool(set(group["participants"]) & set(members)) for group in older_groups)
    print(f"Cross-group replay with synthetic residents. Prior groups: {len(older_groups)}.")
    print(f"New proposals: {counts['proposals_created']}. This group includes residents from {old_group_count} prior groups.")
    for member in members[:-1]:
        service.respond(plan["plan_id"], member, "accept", 1)
    print(f"After three approvals: {len(service.list_meetup_events(members[0]))} confirmed events.")
    service.respond(plan["plan_id"], members[-1], "accept", 1)
    event, = service.list_meetup_events(members[0])
    print(f"After four approvals: {event['activity']} at {event['venue']['name']} on {event['start']}.")
    return service, older_groups, plan


def render_html(stages):
    cards = []
    for step in stages:
        members = "".join(
            f"<li>{escape(name)} <strong>{escape(status.title())}</strong></li>"
            for name, status in step["members"]
        )
        start = datetime.fromisoformat(step["start"]).strftime("%a, %b %d · %I:%M %p")
        end = datetime.fromisoformat(step["end"]).strftime("%I:%M %p")
        cards.append(
            f"<section><h2>{escape(step['title'])}</h2>"
            f"<p>Plan version {step['version']} · {escape(step['state'].title())}</p>"
            f"<p>{escape(step['venue'])} · {start}–{end} ET</p>"
            + (f"<p><em>{escape(step['source'])}</em></p>" if step.get("source") else "")
            + f"<ul>{members}</ul></section>"
        )
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Borough Buddy route replay</title>'
        '<style>body{font:1rem/1.5 system-ui,sans-serif;color:#172a23;background:#f3f6f3;'
        'margin:2rem auto;max-width:44rem;padding:0 1rem}section{background:white;'
        'border:1px solid #c1d1c8;border-radius:12px;padding:0 1.25rem 1rem;margin:1rem 0}'
        'h2{font-size:1.2rem}ul{padding-left:1.25rem}li strong{margin-left:.5rem}</style>'
        '<main><h1>Borough Buddy route replay</h1>'
        '<p>Synthetic residents, venues and route report. The coordinator calculates each '
        'version and records each explicit approval.</p>'
        + "".join(cards) + '</main></html>'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, help="Write the group card replay to an HTML file.")
    parser.add_argument("--cross-group", action="store_true", help="Replay discovery across past groups.")
    args = parser.parse_args()
    if args.cross_group:
        replay_cross_group()
        return
    stages = replay()
    if args.html:
        args.html.write_text(render_html(stages), encoding="utf-8")
    for step in stages:
        members = ", ".join(f"{name}: {status}" for name, status in step["members"])
        print(f"v{step['version']} · {step['state']} · {step['venue']} · {members}")
        if step.get("source"):
            print(f"    {step['source']}")


if __name__ == "__main__":
    main()
