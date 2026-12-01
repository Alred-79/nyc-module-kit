"""Check a module's optional manifest.json. Returns (errors, warnings).

Only the name and a short description are required. Add any other fields you find useful.
"""
import re

SPONSORS = ("deepagents", "gemini", "e2b", "aws")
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
    for tool in SPONSORS:
        if not isinstance(sponsors, dict) or not _text(sponsors.get(tool)):
            warnings.append(f"sponsors.{tool}: say what it does here")
    return errors, warnings
