"""Check a module's manifest.json. Returns (errors, warnings)."""
import re

PLACE_KEYS = {"bin", "bbl", "street_segment_id", "station_complex_id", "nta"}
FACT_FIELDS = {
    "kind", "place", "value", "source", "valid_from", "valid_to",
    "known_at", "fetched_at", "raw_hash",
}
SAFETY = {"personal_data": "none", "acts_without_approval": False, "public_push_alerts": False}
KEBAB = r"[a-z0-9]+(-[a-z0-9]+)*"


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _objects(value):
    return value if isinstance(value, list) and all(isinstance(v, dict) for v in value) else None


def validate(manifest, folder=None):
    errors, warnings = [], []
    if not isinstance(manifest, dict):
        return ["manifest must be a JSON object"], warnings

    for key in ("module", "version", "does", "for", "works_alone"):
        if not _text(manifest.get(key)):
            errors.append(f"'{key}' is required")
    name = str(manifest.get("module", ""))
    if name and not re.fullmatch(KEBAB, name):
        errors.append("'module' must be kebab-case")
    if folder and name != folder:
        errors.append(f"'module' ({name}) must match the folder name ({folder})")
    if not re.fullmatch(r"\d+\.\d+\.\d+", str(manifest.get("version", ""))):
        errors.append("'version' must look like 0.1.0")

    sources = _objects(manifest.get("sources"))
    if not sources:
        errors.append("'sources' must list at least one source")
    for i, source in enumerate(sources or []):
        for key in ("id", "name", "url", "access"):
            if not _text(source.get(key)):
                errors.append(f"sources[{i}] needs '{key}'")
        checked = str(source.get("terms_checked_on", ""))
        if checked == "not checked":
            warnings.append(f"sources[{i}]: terms not checked yet")
        elif not re.fullmatch(r"\d{4}-\d{2}-\d{2}", checked):
            errors.append(f"sources[{i}] needs 'terms_checked_on' (a date, or 'not checked')")

    keys = manifest.get("place_keys")
    if not isinstance(keys, list) or not keys:
        errors.append("'place_keys' must list at least one place ID")
    else:
        for key in keys:
            if key not in PLACE_KEYS and not str(key).startswith("other:"):
                errors.append(f"unknown place key '{key}' (use 'other:<name>' for a new one)")

    fields = manifest.get("fact_fields")
    missing = FACT_FIELDS - set(fields if isinstance(fields, list) else [])
    if missing:
        errors.append("'fact_fields' is missing: " + ", ".join(sorted(missing)))

    exposes = _objects(manifest.get("exposes"))
    if not exposes:
        errors.append("'exposes' must offer at least one function")
    for i, item in enumerate(exposes or []):
        if not _text(item.get("function")) or not isinstance(item.get("input"), dict):
            errors.append(f"exposes[{i}] needs 'function' and an 'input' object")
        output = [str(o) for o in item.get("output", [])]
        if not any(o.startswith("answer") for o in output) or not {"reason", "as_of", "evidence"} <= set(output):
            errors.append(f"exposes[{i}] output needs answer, reason, as_of and evidence")

    calls = _objects(manifest.get("calls", []))
    if calls is None:
        errors.append("'calls' must be a list of objects")
    for i, call in enumerate(calls or []):
        for key in ("module", "function", "if_missing"):
            if not _text(call.get(key)):
                errors.append(f"calls[{i}] needs '{key}'")

    safety = manifest.get("safety") if isinstance(manifest.get("safety"), dict) else {}
    for key, required in SAFETY.items():
        if safety.get(key) != required or type(safety.get(key)) is not type(required):
            errors.append(f"safety.{key} must be {required!r}")
    return errors, warnings
