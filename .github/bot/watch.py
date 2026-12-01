#!/usr/bin/env python3
"""Repository watcher: gates pull requests, finds conflicts and overlaps, keeps the progress board.

Runs from the main branch only. Branch content is read as data and never executed.
"""
import base64
import hashlib
import itertools
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESERVED = {"_template", "agent-starter", "tree-card"}
SECTIONS = ["what we are building", "sponsor tools"]
# A tool counts when it has its own line saying what it does: "- E2B: ..."
NEEDED = 2
SPONSORS = {"LangChain Deep Agents": r"(?:LangChain )?Deep ?Agents", "E2B": r"E2B",
            "AWS": r"AWS"}
MODULE_NAME = re.compile(r"[a-z0-9][a-z0-9-]{1,40}")
DATASET = re.compile(r"\b[a-z0-9]{4}-[a-z0-9]{4}\b")
HOST = re.compile(r"https?://([A-Za-z0-9.-]+)")
# Words and hosts every spec is likely to share, so they say nothing about overlap.
COMMON = set("""the and for with from that this their they them its are has have can will who what when where
which your you our one two not but any all out into over each about person people someone new york nyc city
address building street place module data open source sources card page list help helps get gets use uses
bbl bin""".split())
COMMON_HOSTS = {"data.cityofnewyork.us", "data.ny.gov", "github.com"}
SIMILAR = 0.25
BOARD_TITLE = "Progress board"
BOT = "github-actions[bot]"
COMMENT_MARK = "<!-- watch:pr -->"
# Kept in the Actions cache of main, which workflows on other branches cannot write.
STATE = ROOT / ".watch-state" / "seen.txt"


# ---------- rules (no network) ----------

def parse_spec(text):
    """Return {"module": str, "sections": {heading: body}}. Comments are ignored."""
    text = re.sub(r"<!--.*?-->", "", text or "", flags=re.S)
    module = re.search(r"^Module:[ \t]*(.*)$", text, re.M)
    parts = re.split(r"^##[ \t]+(.+)$", text, flags=re.M)
    sections = {parts[i].strip().lower(): parts[i + 1].strip() for i in range(1, len(parts), 2)}
    return {"module": module.group(1).strip() if module else "", "sections": sections}


def name_errors(group, name, approved):
    """Reasons this group may not own modules/<name>/. approved: {group: parsed spec} on main."""
    if not MODULE_NAME.fullmatch(name):
        return ["The spec needs a `Module:` line in lowercase letters, numbers and dashes."]
    if name in RESERVED or name == "your-module-name":
        return ["Pick your own module name; that one is reserved."]
    if any(other["module"] == name for g, other in approved.items() if g != group):
        return ["Another group already has that module name."]
    return []


def spec_errors(group, spec, approved, existing=()):
    """existing: module folders already on main."""
    name = spec["module"]
    errors = name_errors(group, name, approved)
    if not errors and name in existing and approved.get(group, {}).get("module") != name:
        errors.append("A module folder with that name already exists.")
    for heading in SECTIONS:
        if not spec["sections"].get(heading):
            errors.append("The spec section '%s' is missing or empty." % heading)
    tools = spec["sections"].get("sponsor tools", "")
    used = [tool for tool, pattern in SPONSORS.items()
            if re.search(r"^[-* \t]*%s\b[^:\n]*:[* \t]*[^* \t\n]" % pattern, tools, re.M | re.I)]
    if len(used) < NEEDED:
        errors.append("Under 'Sponsor tools', say how you use at least two of: %s." % ", ".join(SPONSORS))
    return errors


def guard(group_names, members, maintainers, author, same_repo, branch, files, approved, proposed, existing=()):
    """Return reasons this pull request may not merge. Empty means it passes.

    files: [(status, path)] including both sides of a rename.
    approved: {group: parsed spec} on main. proposed: this group's spec in the pull request, or None.
    """
    if author in maintainers:
        return []
    if not same_repo or branch not in group_names:
        return ["Open the pull request from your team branch in this repository."]
    errors = []
    listed = [m.lower() for m in members.get(branch, [])]
    if listed and author.lower() not in listed:
        errors.append("The author is not listed as a member of %s." % branch)
    if not files:
        return errors + ["The pull request changes no files."]
    spec_path = "specs/%s.md" % branch
    paths = [path for _, path in files]
    if spec_path in paths:
        if len(set(paths)) > 1:
            errors.append("Send the spec by itself. Code goes in a later pull request.")
        if proposed is None:
            errors.append("A group may not delete or move its spec.")
        else:
            errors += spec_errors(branch, proposed, approved, existing)
        return errors
    if branch not in approved:
        return errors + ["No approved spec yet. Merge %s into main first." % spec_path]
    name = approved[branch]["module"]
    refused = name_errors(branch, name, approved)
    if refused:
        return errors + refused
    folder = "modules/%s/" % name
    outside = sorted({p for p in paths if not p.startswith(folder)})
    if outside:
        errors.append("Only %s may change. Outside it: %s" % (folder, ", ".join(safe(p) for p in outside[:8])))
    return errors


def words(spec):
    text = spec["sections"].get("what we are building", "")
    return {w.rstrip("s") for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in COMMON}


def sources(spec):
    """Dataset IDs and hosts named anywhere in a spec, apart from the sponsor tool lines."""
    listed = spec["sections"].get("data sources", "").lower()
    other = " ".join(body for heading, body in spec["sections"].items()
                     if heading not in ("data sources", "sponsor tools")).lower()
    # Outside the data section, require a digit so words like "real-time" are not read as IDs.
    ids = set(DATASET.findall(listed)) | {i for i in DATASET.findall(other) if re.search(r"[0-9]", i)}
    return ids, set(HOST.findall(listed + " " + other)) - COMMON_HOSTS


def overlaps(specs):
    """specs: {label: parsed spec}. Returns plain sentences about likely overlap."""
    found = []
    for (a, one), (b, two) in itertools.combinations(sorted(specs.items()), 2):
        if a.split()[0] == b.split()[0]:
            continue  # same group
        if one["module"] and one["module"] == two["module"]:
            found.append("%s and %s use the same module name." % (a, b))
        first, second = words(one), words(two)
        if first and second:
            score = len(first & second) / len(first | second)
            if score >= SIMILAR:
                shared = ", ".join(sorted(first & second)[:6])
                found.append("%s and %s may overlap in concept (%d%% shared words: %s)."
                             % (a, b, round(score * 100), shared))
        (ids_one, hosts_one), (ids_two, hosts_two) = sources(one), sources(two)
        data, hosts = ids_one & ids_two, hosts_one & hosts_two
        if data or hosts:
            found.append("%s and %s share data sources: %s." % (a, b, ", ".join(sorted(data | hosts)[:6])))
    return found


def safe(text):
    """Branch-controlled text shown in comments: no mentions, markup or line breaks."""
    return re.sub(r"[^A-Za-z0-9_./ -]", "?", str(text))[:120]


def digest(alert):
    return hashlib.sha256(alert.encode()).hexdigest()[:12]


# ---------- GitHub and git ----------

class GitHub:
    def __init__(self, repo, token):
        self.base = "https://api.github.com/repos/" + repo
        self.token = token

    def call(self, path, method="GET", body=None, missing_ok=False):
        request = urllib.request.Request(
            self.base + path, method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Authorization": "Bearer " + self.token, "Accept": "application/vnd.github+json",
                     "User-Agent": "repo-watch"})
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                return json.loads(response.read() or b"null")
        except urllib.error.HTTPError as problem:
            if missing_ok and problem.code == 404:
                return None
            raise

    def pages(self, path):
        joiner = "&" if "?" in path else "?"
        for page in itertools.count(1):
            items = self.call("%s%sper_page=100&page=%d" % (path, joiner, page))
            yield from items
            if len(items) < 100:
                return

    def text(self, path, ref):
        item = self.call("/contents/%s?ref=%s" % (path, ref), missing_ok=True)
        if not item or item.get("type") != "file":
            return None
        return base64.b64decode(item["content"]).decode("utf-8", "replace")


def conflicting_files(one, two):
    """Files that would conflict if the two refs were merged. Nothing is checked out."""
    run = subprocess.run(["git", "merge-tree", "--write-tree", "--name-only", "--no-messages", one, two],
                         cwd=ROOT, capture_output=True, text=True)
    if run.returncode == 0:
        return []
    if run.returncode == 1:
        return run.stdout.split("\n")[1:-1] or ["unknown file"]
    raise RuntimeError("git merge-tree failed: " + run.stderr.strip())


# ---------- the run ----------

def upsert_comment(api, number, body):
    for comment in api.pages("/issues/%d/comments" % number):
        if comment["user"]["login"] == BOT and COMMENT_MARK in comment["body"]:
            if comment["body"] != body:
                api.call("/issues/comments/%d" % comment["id"], "PATCH", {"body": body})
            return
    api.call("/issues/%d/comments" % number, "POST", {"body": body})


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    api = GitHub(repo, os.environ["GITHUB_TOKEN"])
    members = json.loads((ROOT / ".github/groups.json").read_text())
    maintainers = (ROOT / ".github/maintainers.txt").read_text().split()
    groups = sorted(members)
    approved = {}
    for group in groups:
        path = ROOT / "specs" / (group + ".md")
        if path.is_file() and not path.is_symlink():
            approved[group] = parse_spec(path.read_text(encoding="utf-8", errors="replace"))

    existing = {p.name for p in (ROOT / "modules").iterdir() if p.is_dir()}

    alerts, open_prs, specs = [], {}, {g + " (approved)": s for g, s in approved.items()}
    pulls = list(api.pages("/pulls?state=open&base=main"))
    checked = []
    for pull in pulls:
        number, sha, branch = pull["number"], pull["head"]["sha"], pull["head"]["ref"]
        same_repo = bool(pull["head"]["repo"]) and pull["head"]["repo"]["full_name"] == repo
        files = []
        for item in api.pages("/pulls/%d/files" % number):
            files.append((item["status"], item["filename"]))
            if item.get("previous_filename"):
                files.append((item["status"], item["previous_filename"]))
        proposed = None
        if same_repo and branch in groups:
            open_prs.setdefault(branch, []).append(number)
            spec_path = "specs/%s.md" % branch
            if any(path == spec_path for _, path in files):
                text = api.text(spec_path, sha)
                if text is not None:
                    proposed = parse_spec(text)
                    specs["%s (in review, #%d)" % (branch, number)] = proposed
        errors = guard(groups, members, maintainers, pull["user"]["login"], same_repo, branch, files,
                       approved, proposed, existing)
        if len(files) >= 3000:
            errors.append("Too many files to check. Split the pull request.")
        if api.call("/pulls/%d" % number)["head"]["sha"] != sha:
            continue  # changed while reading; the next run checks it
        checked.append((number, sha, errors))

    found = overlaps(specs)
    for number, sha, errors in checked:
        api.call("/statuses/" + sha, "POST", {
            "state": "failure" if errors else "success", "context": "guard",
            "description": (errors[0] if errors else "Follows the repository rules")[:140]})
        lines = [COMMENT_MARK, "**Guard: %s**" % ("blocked" if errors else "passed")]
        lines += ["- " + e for e in errors]
        if same_repo and branch in groups and not members[branch]:
            lines += ["", "**Reviewer:** no members are listed for %s, so the author was not checked." % branch]
        mine = [f for f in found if "#%d)" % number in f]
        if mine:
            lines += ["", "**Possible overlap, for the reviewer:**"] + ["- " + f for f in mine]
        upsert_comment(api, number, "\n".join(lines))
        alerts += ["#%d is blocked: %s" % (number, e) for e in errors]
    alerts += found

    rows = []
    present = [g for g in groups
               if subprocess.run(["git", "rev-parse", "--verify", "-q", "origin/" + g], cwd=ROOT,
                                 capture_output=True).returncode == 0]
    for group in groups:
        if group not in present:
            alerts.append("The branch %s is missing." % group)
            continue
        for path in conflicting_files("origin/main", "origin/" + group):
            alerts.append("%s conflicts with main in %s." % (group, safe(path)))
        compare = api.call("/compare/main...%s" % group)
        listed = [m.lower() for m in members[group]]
        if listed:
            for commit in compare["commits"]:
                login = (commit.get("author") or {}).get("login", "")
                if len(commit["parents"]) == 1 and login.lower() not in listed + [m.lower() for m in maintainers]:
                    alerts.append("%s has commit %s from someone outside the group (%s)."
                                  % (group, commit["sha"][:7], safe(login or "unknown account")))
        tip = api.call("/commits/" + group)
        merged = [p for p in api.pages("/pulls?state=closed&base=main&head=%s:%s" % (repo.split("/")[0], group))
                  if p["merged_at"]]
        if group in approved:
            spec = "approved: `%s`" % safe(approved[group]["module"])
        elif any(label.startswith(group + " (in review") for label in specs):
            spec = "in review"
        else:
            spec = "not sent"
        rows.append("| %s | %s | %d | %s | %s | %d |" % (
            group, spec, compare["ahead_by"], tip["commit"]["committer"]["date"][:10],
            ", ".join("#%d" % n for n in open_prs.get(group, [])) or "none", len(merged)))
    for one, two in itertools.combinations(present, 2):
        for path in conflicting_files("origin/" + one, "origin/" + two):
            alerts.append("%s and %s change the same lines in %s." % (one, two, safe(path)))

    alerts = sorted(set(alerts))
    body = ["Updated automatically. Do not edit.", "",
            "| Group | Spec | Commits not in main | Last commit | Open PRs | Merged PRs |",
            "|---|---|---|---|---|---|"] + rows + ["", "## Needs attention", ""]
    body += ["- " + a for a in alerts] or ["Nothing right now."]
    body = "\n".join(body)

    board = next((i for i in api.pages("/issues?state=all&creator=github-actions%5Bbot%5D")
                  if i["title"] == BOARD_TITLE and "pull_request" not in i), None)
    if board is None:
        board = api.call("/issues", "POST", {"title": BOARD_TITLE, "body": "Starting."})
    seen = set(STATE.read_text().split()) if STATE.is_file() else set()
    fresh = [a for a in alerts if digest(a) not in seen]
    if fresh:
        mention = " ".join("@" + m for m in maintainers)
        api.call("/issues/%d/comments" % board["number"], "POST",
                 {"body": "%s new items need attention:\n\n%s" % (mention, "\n".join("- " + a for a in fresh))})
    # Saved only after the mention went out. A lost file means repeating alerts, never hiding them.
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text("\n".join(digest(a) for a in alerts))
    if body != board["body"]:
        api.call("/issues/%d" % board["number"], "PATCH", {"body": body})
    print("%d open pull request(s), %d alert(s)" % (len(pulls), len(alerts)))


if __name__ == "__main__":
    sys.exit(main())
