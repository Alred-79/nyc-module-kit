"""See the navigation pipeline in the terminal. Run from modules/enroute-waypoint:

    python3 -m navigation.demo                         # offline, no keys: Thai near Flatiron
    python3 -m navigation.demo --cuisine pizza --grade A --detour 240
    python3 -m navigation.demo --discover "local bookstore"
    GOOGLE_MAPS_API_KEY=... python3 -m navigation.demo # live NYC mode
    GOOGLE_MAPS_API_KEY=... python3 -m navigation.demo --from 42.3601,-71.0589 --to 42.3554,-71.0605 --query cafe
"""
import argparse
import logging

from .tools import NavigationTools

FLATIRON, UNION_SQ = (40.7411, -73.9897), (40.7359, -73.9911)


def _point(text):
    lat, lng = (float(x) for x in text.split(","))
    return lat, lng


def _show(c):
    grade = (f"grade {c['inspection_grade']} on {c['inspection_date']}" if c["inspection_grade"]
             else f"inspection: {c['inspection_status']}")
    rating = f"{c['rating']}★" if c.get("rating") is not None else "no rating"
    chain = "  [known chain]" if c["is_known_chain"] else ""
    print(f"  • {c['name']}{chain}\n"
          f"      +{c['detour_seconds'] // 60} min {c['detour_seconds'] % 60:02d} s detour · {rating} · "
          f"{c.get('cuisine') or c.get('category')} · {grade}\n"
          f"      source: {c['source']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="origin", type=_point, default=FLATIRON)
    ap.add_argument("--to", dest="destination", type=_point, default=UNION_SQ)
    ap.add_argument("--query", default="restaurant")
    ap.add_argument("--cuisine", default="thai")
    ap.add_argument("--grade", default=None, help="minimum DOHMH grade: A, B or C")
    ap.add_argument("--detour", type=int, default=300, help="max detour in seconds")
    ap.add_argument("--chains", action="store_true", help="include known chains")
    ap.add_argument("--discover", nargs="*", help="Discover categories instead of an Ask search")
    args = ap.parse_args()
    logging.basicConfig(level=logging.ERROR)  # errors are printed once below

    nav = NavigationTools(lambda: (args.origin, args.destination), get_position=lambda: args.origin)
    route = nav.get_route(*args.origin, *args.destination)
    if "error" in route:
        print("Route failed:", nav.last_error)
        return
    print(f"Mode: {route['mode']}   Route: {route['duration_seconds'] // 60} min, "
          f"{route['distance_meters']} m   ({route['source']})")
    for step in route["steps"][:6]:
        print("  →", step)

    if args.discover:
        print(f"\nDiscover: {', '.join(args.discover)}")
        found = nav.discovery_candidates(args.discover, args.detour)
    else:
        print(f"\nAsk: {args.cuisine or ''} {args.query}, detour ≤ {args.detour} s"
              f"{', grade ≥ ' + args.grade if args.grade else ''}"
              f"{'' if args.chains else ', no chains'}")
        found = nav.find_places(args.query, args.cuisine or None, args.detour, not args.chains, args.grade)
    for c in found:
        _show(c)
    if not found:
        print("  (nothing qualifies)")
    for note in nav.last_notes:
        print("  note:", note)
    if nav.last_error:
        print("  error:", nav.last_error)


if __name__ == "__main__":
    main()
