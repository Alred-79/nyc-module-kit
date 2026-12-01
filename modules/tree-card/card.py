"""Type an address, get a one-page card about the street trees recorded at that lot.

Run from the repository root:
    python3 modules/tree-card/card.py "108-05 70 Avenue, Queens"
"""
import html
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from foundation import facts, places, snapshots  # noqa: E402

DATASET = "https://data.cityofnewyork.us/resource/uvpi-gqnh.json"
LIMIT = 500


def trees_near(bbl, fetcher=snapshots.fetch, root="data/snapshots"):
    """Trees the 2015 census recorded at one tax lot, as a stamped reply."""
    if not re.fullmatch(r"\d{10}", bbl):
        return facts.reply(None, "A BBL is 10 digits", [])
    url = DATASET + "?" + urlencode({"bbl": bbl, "$order": "tree_id", "$limit": LIMIT})
    snapshot, body = snapshots.save("tree-census-2015", url, root=root, fetcher=fetcher)
    rows = json.loads(body)
    if not rows:
        return facts.reply(None, "No tree is recorded for this lot", [], snapshot["fetched_at"])

    evidence = [
        facts.fact(
            "street_tree",
            {"bbl": bbl, "bin": row.get("bin")},
            {"tree_id": row.get("tree_id"), "species": row.get("spc_common") or "not recorded",
             "status": row.get("status")},
            snapshot,
            valid_from=row.get("created_at"),
        )
        for row in rows
    ]
    counts = dict(Counter(item["value"]["species"] for item in evidence))
    reason = "From the 2015 survey; trees may have changed since"
    if len(rows) == LIMIT:
        reason += f"; only the first {LIMIT} trees were read"
    return facts.reply(counts, reason, evidence, snapshot["fetched_at"])


def card_html(label, result):
    esc = html.escape
    if result["answer"] == facts.UNKNOWN:
        listing = "<p>Unknown.</p>"
    else:
        items = sorted(result["answer"].items(), key=lambda pair: (-pair[1], pair[0]))
        listing = "<ul>" + "".join(f"<li>{count} &times; {esc(name)}</li>" for name, count in items) + "</ul>"
    return (
        '<!doctype html><meta charset="utf-8"><title>Tree card</title>'
        '<body style="font-family:sans-serif;max-width:32rem;margin:2rem auto;padding:0 1rem">'
        f"<h1>Street trees</h1><h2>{esc(label)}</h2>{listing}"
        f"<p>{esc(result['reason'])}.</p>"
        f"<p><small>Source: 2015 Street Tree Census, NYC Open Data. Fetched {esc(result['as_of'])}.</small></p>"
    )


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    place = places.resolve_address(argv[1])
    if not place["matched"]:
        sys.exit("UNKNOWN: " + place["reason"])
    result = trees_near(place["bbl"])
    out = Path("out")
    out.mkdir(exist_ok=True)
    (out / "tree-card.html").write_text(card_html(place["label"], result), encoding="utf-8")
    print(f"{place['label']} (BBL {place['bbl']}): {result['answer']}")
    print("Card written to out/tree-card.html")


if __name__ == "__main__":
    main(sys.argv)
