"""Cited, text-only packet templates. Render in E2B for live use."""
from datetime import date, datetime
from io import BytesIO
from urllib.parse import urlsplit
import base64


OATH_FAQ = "https://www.nyc.gov/site/oath/hearings/missed-hearings-default-frequently-asked-questions.page"
OATH_CASES = "https://data.cityofnewyork.us/d/jz4z-kudi"


def _source(value, kind):
    if not isinstance(value, str):
        raise ValueError("fact source required")
    if kind == "heat_log" and value == "user:consented-reading":
        return value
    parts = urlsplit(value)
    if parts.scheme != "https" or parts.hostname not in {"nyc.gov", "www.nyc.gov", "data.cityofnewyork.us"}:
        raise ValueError("only cited official sources are supported")
    if parts.username or parts.password or parts.query or parts.fragment:
        raise ValueError("source URL may not contain personal data")
    return value


def _timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("fact timestamp must include timezone")
    return parsed.isoformat()


def packet_lines(kind, facts, *, lang="en"):
    """Validate a tiny allowlist of facts and return bounded printable lines."""
    if kind not in {"hearing_checklist", "heat_log"} or lang != "en":
        raise ValueError("unsupported packet kind or language")
    if not isinstance(facts, list) or not facts or len(facts) > 50:
        raise ValueError("1..50 cited facts required")
    lines = []
    hearing_count = 0
    for fact in facts:
        if not isinstance(fact, dict):
            raise ValueError("fact must be an object")
        source = _source(fact.get("source_url"), kind)
        as_of = _timestamp(fact.get("as_of"))
        if kind == "hearing_checklist":
            if fact.get("kind") != "hearing_date" or source != OATH_CASES:
                raise ValueError("hearing packet accepts only an OATH hearing date")
            value = date.fromisoformat(fact["value"]).isoformat()
            lines.append("Hearing date: " + value)
            hearing_count += 1
        else:
            if fact.get("kind") != "temperature_f" or source != "user:consented-reading":
                raise ValueError("heat log accepts only consented temperature readings")
            value = fact.get("value")
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not -20 <= value <= 140:
                raise ValueError("invalid temperature")
            lines.append("Indoor temperature: %s F" % value)
        lines.append("Recorded at: " + as_of)
        lines.append("Source: " + source)
        lines.append("")
    if kind == "hearing_checklist" and hearing_count != 1:
        raise ValueError("exactly one hearing date required")
    if kind == "hearing_checklist":
        guide_base, guide_page = OATH_FAQ.rsplit("/", 1)
        lines.extend(["Checklist", "- Check the official OATH case status before the hearing.",
                      "- Review hearing options and prepare your records.",
                      "- You submit any request or filing yourself.",
                      "Official guidance: NYC OATH missed-hearing FAQ",
                      "  " + guide_base + "/", "  " + guide_page])
    else:
        lines.extend(["Readings supplied by the person; this is not an agency finding.",
                      "Keep the original dated records for your own review."])
    return lines


def _pdf(lines, title):
    # Import inside the renderer so the no-dependency CI can load the module.
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen.canvas import Canvas

    output = BytesIO()
    canvas = Canvas(output, pagesize=letter)
    width, height = letter
    y = height - 54
    canvas.setTitle(title)
    canvas.setFont("Helvetica-Bold", 16)
    canvas.drawString(54, y, title)
    y -= 32
    canvas.setFont("Helvetica", 10)
    canvas.drawString(54, y, "UNVERIFIED PREVIEW - NOT FOR FILING")
    y -= 28
    for line in lines:
        # Paragraph wrapping keeps long source URLs inside the page.
        chunks = [line[i:i + 90] for i in range(0, len(line), 90)] or [""]
        for chunk in chunks:
            if y < 54:
                canvas.showPage()
                canvas.setFont("Helvetica", 10)
                y = height - 54
            canvas.drawString(54, y, chunk)
            y -= 14
    canvas.save()
    return output.getvalue()


def render_packet_preview(kind, facts, *, user_id, lang="en", goal_id=None):
    """Offline visual test only; facts are caller supplied and unverified."""
    if not user_id:
        raise ValueError("authenticated user required")
    lines = packet_lines(kind, facts, lang=lang)
    title = "Hearing checklist" if kind == "hearing_checklist" else "Heat reading log"
    data = _pdf(lines, title)
    return {"kind": kind, "user_id": user_id, "goal_id": goal_id,
            "status": "unverified_preview", "mime_type": "application/pdf",
            "pdf_base64": base64.b64encode(data).decode()}
