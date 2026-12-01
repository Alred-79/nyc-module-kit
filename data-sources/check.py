#!/usr/bin/env python3
"""Request every no-key example in apis.json and record whether it answered.

    python3 data-sources/check.py

Updates apis.json and rebuilds the source table in SOURCES.md. "ok" means the address
answered with data today, not that the data is fresh or that its terms allow your use.
"""
import json
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from foundation import snapshots  # noqa: E402


def check(url):
    request = urllib.request.Request(url, headers={"User-Agent": snapshots.USER_AGENT})
    try:
        snapshots._require_https(url)
        with snapshots.OPENER.open(request, timeout=45) as response:
            return "ok" if response.read(200) else "failed: empty reply"
    except urllib.error.HTTPError as problem:
        return f"failed: HTTP {problem.code}"
    except Exception as problem:  # report any failure and carry on
        reason = getattr(problem, "reason", problem)
        return f"failed: {type(reason).__name__}"


def table(sources):
    lines = [
        "# Free data sources", "",
        "Built by `check.py` from `apis.json`. **ok** means the example answered on the date shown.",
        "It does not mean the data is current or that the terms allow your use.", "",
    ]
    for category in sorted({s["category"] for s in sources}):
        lines += [f"## {category}", "", "| Source | What it gives | Key | Status | Notes |", "|---|---|---|---|---|"]
        for s in (x for x in sources if x["category"] == category):
            name = f"[{s['name']}]({s['docs']})"
            if s["example"] and s["example"] != s["docs"]:
                name += f" ([example]({s['example'].replace('(', '%28').replace(')', '%29')}))"
            status = f"{s['status']} ({s['checked_on']})" if s["checked_on"] else s["status"]
            cells = [name, s["gives"], s["auth"], status, s["notes"]]
            lines.append("| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |")
        lines.append("")
    return "\n".join(lines)


def main():
    path = HERE / "apis.json"
    sources = json.loads(path.read_text(encoding="utf-8"))
    for source in sources:
        if source["auth"] != "none" or not source["example"]:
            source["status"], source["checked_on"] = "needs key, not checked", ""
            continue
        source["status"] = check(source["example"])
        source["checked_on"] = date.today().isoformat()
        print(f"{source['status']:<24} {source['name']}")
        time.sleep(0.6)
    path.write_text(json.dumps(sources, indent=1) + "\n", encoding="utf-8")
    (HERE / "SOURCES.md").write_text(table(sources), encoding="utf-8")
    print(Counter(s["status"].split(":")[0] for s in sources))


if __name__ == "__main__":
    main()
