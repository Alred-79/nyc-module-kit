#!/usr/bin/env python3
"""Request every no-key example in apis.json and record whether it answered.

    python3 data-sources/check.py

Updates apis.json and rebuilds SOURCES.md (short table) and MASTER_LIST.md (full details). "ok" means the address
answered with data today, not that the data is fresh or that its terms allow your use.
"""
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE / "catalog"))

from build_catalog import PORTALS  # noqa: E402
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


def descriptions():
    """Catalog rows by (portal domain, dataset ID). IDs are only unique within a portal."""
    found = {}
    for domain, filename in PORTALS:
        path = HERE / "catalog" / filename
        if not path.exists():
            continue
        with path.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                found[domain, row["id"]] = row
    return found


def dataset_row(datasets, url):
    """The catalog row for an example request, only if both portal and ID match."""
    parts = urlsplit(url)
    match = re.fullmatch(r"/resource/([a-z0-9]{4}-[a-z0-9]{4})\.json", parts.path)
    return datasets.get((parts.netloc, match.group(1))) if match else None


def link(url):
    return url.replace("(", "%28").replace(")", "%29").replace(" ", "%20")


def plain(text):
    """Keep portal text from turning into Markdown or HTML."""
    return re.sub(r"([\\`*_\[\]<>|#])", r"\\\1", str(text))


def master(sources, tools):
    datasets = descriptions()
    categories = sorted({s["category"] for s in sources})
    keyless = sum(s["auth"] == "none" for s in sources)
    answered = sum(s["status"] == "ok" for s in sources)
    lines = [
        "# Master list of data sources and tools", "",
        f"{len(sources)} sources ({keyless} need no key; {answered} answered a live check) and {len(tools)} tools.",
        "Built by `check.py`. **ok** means the example answered on the date shown, not that the data is current",
        "or that its terms allow your use. See [AVOID.md](AVOID.md) first.", "",
        "## Topics", "",
    ]
    for category in categories:
        count = sum(s["category"] == category for s in sources)
        anchor = re.sub(r"[^a-z0-9 -]", "", category.lower()).replace(" ", "-")
        lines.append(f"- [{category}](#{anchor}) ({count})")
    lines.append("- [Tools and community projects](#tools-and-community-projects)")
    for category in categories:
        lines += ["", f"## {category}"]
        for s in sorted((x for x in sources if x["category"] == category), key=lambda x: x["name"].lower()):
            lines += ["", f"### {plain(s['name'])}", ""]
            row = dataset_row(datasets, s["example"])
            lines.append(f"- **Gives:** {plain(s['gives'])}")
            if row and row.get("description"):
                lines.append(f"- **About:** {plain(row['description'])}")
            if row:
                lines.append(f"- **Dataset ID:** {row['id']}; last data update in the catalog: {row['data_updated'] or 'unknown'}")
            lines.append(f"- **Key:** {s['auth']}")
            lines.append(f"- **Documentation:** <{link(s['docs'])}>")
            if s["example"] and s["example"] != s["docs"]:
                lines.append(f"- **Example request:** <{link(s['example'])}>")
            status = f"{s['status']} ({s['checked_on']})" if s["checked_on"] else s["status"]
            lines.append(f"- **Checked:** {status}")
            if s["notes"]:
                lines.append(f"- **Notes:** {plain(s['notes'])}")
    lines += ["", "## Tools and community projects", ""]
    lines += [f"- [{t['name']}]({link(t['link'])}): {t['gives']}" for t in tools]
    return "\n".join(lines) + "\n"


def main():
    path = HERE / "apis.json"
    sources = json.loads(path.read_text(encoding="utf-8"))
    for source in sources:
        if source["auth"] != "none" or not source["example"]:
            reason = "restricted, not checked" if source["auth"] == "restricted" else "needs key, not checked"
            source["status"], source["checked_on"] = reason, ""
            continue
        source["status"] = check(source["example"])
        source["checked_on"] = date.today().isoformat()
        print(f"{source['status']:<24} {source['name']}")
        time.sleep(0.6)
    path.write_text(json.dumps(sources, indent=1) + "\n", encoding="utf-8")
    (HERE / "SOURCES.md").write_text(table(sources), encoding="utf-8")
    tools = json.loads((HERE / "tools.json").read_text(encoding="utf-8"))
    (HERE / "MASTER_LIST.md").write_text(master(sources, tools), encoding="utf-8")
    print(Counter(s["status"].split(":")[0] for s in sources))


if __name__ == "__main__":
    main()
