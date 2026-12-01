"""Check a module's manifest.json. Returns (errors, warnings)."""
import re

PLACE_KEYS = {"bin", "bbl", "street_segment_id", "station_complex_id", "nta"}
FACT_FIELDS = {
    "kind", "place", "value", "source", "valid_from", "valid_to",
    "known_at", "fetched_at", "raw_hash",
}
PERSONAL_DATA = ("none", "with-consent")
SPONSORS = ("deepagents", "gemini", "e2b", "aws")
KEBAB = r"[a-z0-9]+(-[a-z0-9]+)*"


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _objects(value):
    return value if isinstance(value, list) and all(isinstance(v, dict) for v in value) else None


def validate(manifest, folder=None):
    errors, warnings = [], []
    if not isinstance(manifest, dict):
        return ["manifest must be a JSON object"], warnings

    for key in ("module", "version", "does", "for"):
        if not _text(manifest.get(key)):
            errors.append(f"'{key}' is required")
    name = str(manifest.get("module", ""))
    if name and not re.fullmatch(KEBAB, name):
        errors.append("'module' must be kebab-case")
    if folder and name != folder:
        errors.append(f"'module' ({name}) must match the folder name ({folder})")
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(manifest.get("version", ""))):
        errors.append("'version' must look like 0.1.0")

    sponsors = manifest.get("sponsors")
    for tool in SPONSORS:
        if not isinstance(sponsors, dict) or not _text(sponsors.get(tool)):
            warnings.append(f"sponsors.{tool}: say what it does here")

    sources = _objects(manifest.get("sources", []))
    if sources is None:
        errors.append("'sources' must be a list of objects")
    for i, source in enumerate(sources or []):
        for key in ("id", "name", "url", "access"):
            if not _text(source.get(key)):
                errors.append(f"sources[{i}] needs '{key}'")
        checked = str(source.get("terms_checked_on", ""))
        if checked == "not checked":
            warnings.append(f"sources[{i}]: terms not checked yet")
        elif not re.fullmatch(r"\d{4}-\d{2}-\d{2}", checked):
            errors.append(f"sources[{i}] needs 'terms_checked_on' (a date, or 'not checked')")

    # Shared place IDs, dated facts and functions are optional. Listed ones are checked.
    keys = manifest.get("place_keys", [])
    if not isinstance(keys, list):
        errors.append("'place_keys' must be a list")
    else:
        for key in keys:
            if key not in PLACE_KEYS and not str(key).startswith("other:"):
                errors.append(f"unknown place key '{key}' (use 'other:<name>' for a new one)")

    fields = manifest.get("fact_fields")
    if fields:
        missing = FACT_FIELDS - set(fields if isinstance(fields, list) else [])
        if missing:
            warnings.append("'fact_fields' differs from the shared format, missing: " + ", ".join(sorted(missing)))

    exposes = _objects(manifest.get("exposes", []))
    if exposes is None:
        errors.append("'exposes' must be a list of objects")
    for i, item in enumerate(exposes or []):
        if not _text(item.get("function")) or not isinstance(item.get("input"), dict):
            errors.append(f"exposes[{i}] needs 'function' and an 'input' object")
        output = [str(o) for o in item.get("output", [])]
        if not any(o.startswith("answer") for o in output) or not {"reason", "as_of", "evidence"} <= set(output):
            warnings.append(f"exposes[{i}] output differs from the shared answer, reason, as_of, evidence")

    calls = _objects(manifest.get("calls", []))
    if calls is None:
        errors.append("'calls' must be a list of objects")
    for i, call in enumerate(calls or []):
        for key in ("module", "function", "if_missing"):
            if not _text(call.get(key)):
                errors.append(f"calls[{i}] needs '{key}'")

    safety = manifest.get("safety") if isinstance(manifest.get("safety"), dict) else {}
    if safety.get("personal_data") not in PERSONAL_DATA:
        errors.append("safety.personal_data must be 'none' or 'with-consent'")
    if safety.get("acts_without_approval") is not False:
        errors.append("safety.acts_without_approval must be false")
    return errors, warnings
