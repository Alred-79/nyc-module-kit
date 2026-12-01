"""Check a module's optional manifest.json. Returns (errors, warnings).

Only the name and a short description are required. Add any other fields you find useful.
"""
import re

SPONSORS = ("deepagents", "e2b", "aws")
KEBAB = r"[a-z0-9]+(-[a-z0-9]+)*"


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def validate(manifest, folder=None):
    errors, warnings = [], []
    if not isinstance(manifest, dict):
        return ["manifest must be a JSON object"], warnings

    for key in ("module", "does"):
        if not _text(manifest.get(key)):
            errors.append(f"'{key}' is required")
    name = str(manifest.get("module", ""))
    if name and not re.fullmatch(KEBAB, name):
        errors.append("'module' must be kebab-case")
    if folder and name != folder:
        errors.append(f"'module' ({name}) must match the folder name ({folder})")

    sponsors = manifest.get("sponsors")
    used = [t for t in SPONSORS if isinstance(sponsors, dict) and _text(sponsors.get(t))]
    if len(used) < 2:
        warnings.append("sponsors: say how you use at least two of " + ", ".join(SPONSORS))
    return errors, warnings
