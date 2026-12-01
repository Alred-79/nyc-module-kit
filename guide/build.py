#!/usr/bin/env python3
"""Build docs/index.html from guide.template.html and projects.json."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLACEHOLDER = "__PROJECTS_JSON__"


def main():
    template = (HERE / "guide.template.html").read_text(encoding="utf-8")
    if template.count(PLACEHOLDER) != 1:
        sys.exit(f"template must contain {PLACEHOLDER} exactly once")
    projects = json.loads((HERE / "projects.json").read_text(encoding="utf-8"))
    # Escaping "<" keeps project text from closing the script tag.
    payload = json.dumps(projects).replace("<", "\\u003c")
    head, body = template.replace(PLACEHOLDER, payload).split("<nav", 1)
    page = (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        "<style>body{margin:0}</style>\n" + head + "</head>\n<body>\n<nav" + body + "</body>\n</html>\n"
    )
    out = HERE.parent / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"wrote {out.name} with {len(projects)} projects")


if __name__ == "__main__":
    main()
