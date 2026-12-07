"""Checks the agent's chat reply against what its tools returned, and makes it plain text.

The model writes the sentences; this code has the last word on inspection grades, detour minutes, whether
a stop is on the route, and elevators. It fixes what the data settles and says so when it can't.
"""
import re

GRADES = ("A", "B", "C")
PENDING_GRADES = {"N": "not yet graded", "Z": "grade pending", "P": "grade pending"}
_BEFORE = r"(?:health|inspection|sanitation|sanitary|food[- ]safety|city|letter|nyc)"
# "A+ grade", "an A inspection grade", "grade A+", "graded B", "grade of A", "rated A-"
_GRADE = re.compile(
    rf"(?P<pre>\b(?i:grade|graded|rated|grades|rating|score)(?i: is| of| was|:)?\s+(?i:an?\s+)?[\"'“]?)"
    rf"(?P<after>[A-Z])(?P<sign1>[+-](?!\w)|\s(?i:plus|minus)\b)?(?![A-Za-z0-9'’&.]\w|\w)"
    rf"|(?<![\w'’&])(?P<before>[A-Z])(?P<sign2>[+-]|\s(?i:plus|minus)\b)?(?P<post>[\"'”]?[ -](?i:{_BEFORE}[ -])*(?i:grade|rating|rated)\b)")
_SIGNED = re.compile(r"(?<![\w&])([ABC])[+](?!\w)")
_DETOUR = re.compile(r"(?P<n>\d+)(?P<unit>[ -](?:minutes?|mins?)\b)(?=(?:\W+\w+){0,3}?\W+(?:detour|out of (?:your|the) way|extra))"
                     r"|(?<=detour of )(?P<n2>\d+)(?P<unit2>[ -](?:minutes?|mins?)\b)", re.IGNORECASE)
_ADDED = re.compile(
    r"\b(?:i(?:'ve|’ve| have)?|we(?:'ve|’ve| have)?|is|are|was|were|been|it'?s)\s+"
    r"(?:(?:now|just|already|successfully|also|been|gone ahead and)\s+)*added\b|^\s*(?:done\W+)?(?:successfully )?added\b"
    r"|\b(?:is|are)\s+(?:now|already)\s+(?:a (?:confirmed )?stop\s+)?(?:on|in|part of) your (?:route|walk|trip)\b"
    r"|\byour (?:route|walk|trip) (?:now (?:includes|has|goes|stops)|(?:has been|is|was) updated)\b"
    r"|\bi(?:'ve|’ve| have)? updated your (?:route|walk|trip)\b", re.IGNORECASE)
_NOT_YET = re.compile(r"\b(?:not|n't|n’t|once|after|if|when|until|before|will be|can be|could be|would|want|to be)\b|n['’]t\b|\?\s*$",
                      re.IGNORECASE)
_ELEVATOR_OK = re.compile(
    r"\b(?:elevators?|it|they)\b[^.!?]*?\b(?:is|are)\s+(?:\w+\s+){0,2}?(?:working|operational|operating|in service|running|"
    r"functioning|functional|available|fine|ok(?:ay)?)\b", re.IGNORECASE)
_UNSURE = re.compile(r"\b(?:not|no|whether|if|can(?:no|')t|cannot|prove|confirm)\b|n['’]t\b", re.IGNORECASE)
_CLOCK = re.compile(r"(?<![\d:])\d{1,2}(?::[0-5]\d(?::[0-5]\d)?(?:\s*[ap]\.?m\b\.?)?|\s*[ap]\.?m\b\.?)", re.IGNORECASE)
_TRAVEL = re.compile(r"\b(?:leave|leaves|leaving|depart\w*|arriv\w*|latest|train|trip)\b", re.IGNORECASE)
_VERDICT = re.compile(r"\b(?:un)?(?:verified|verifiable|confirmed|contradicted)\b|\b(?:report|it|I|I['’]ve|have|been|is|now)\s+"
                      r"(?:reported|filed|submitted|logged|recorded|checked)\b", re.IGNORECASE)
_UNIT = re.compile(r"\bEL ?\d{3}", re.IGNORECASE)
_SAVED = re.compile(r"\b(?:saved|watching|monitoring)\b[^.!?]*\btrip\b|\btrip\b[^.!?]*\b(?:saved|watched|monitored|affected|on track)\b", re.IGNORECASE)
_TRANSIT = re.compile(r"\belevators?\b|\bEL\d{3}|\bsubway\b|\breport(?:s|ed)?\b|\bstations?\b|\bstep-free\b", re.IGNORECASE)
NOT_LOOKED_UP = "I haven't checked that against the MTA data, so please ask me again."
ELEVATOR_NOTE = "I can't confirm that an elevator is working; the MTA feed only lists outages."


def plain_text(text):
    """Markdown to plain text. The app shows replies as they are."""
    text = re.sub(r"```[^\n]*\n?", "", text)
    text = re.sub(r"!?\[([^\]\n]+)\]\((?:[^()\s]|\([^()]*\))+\)", r"\1", text)
    text = re.sub(r"^[ \t]{0,3}#{1,6}[ \t]+(.*?)[ \t#]*$", r"\1", text, flags=re.MULTILINE)
    text = re.sub(r"^[ \t]{0,3}>[ \t]?", "", text, flags=re.MULTILINE)
    text = re.sub(r"^([ \t]*)[*+•][ \t]+", r"\1- ", text, flags=re.MULTILINE)
    text = re.sub(r"(\*\*\*|\*\*|__)(?=\S)(.+?)(?<=\S)\1", r"\2", text, flags=re.DOTALL)
    text = re.sub(r"(?<![\w*])\*(?=[^\s*])([^*\n]+?)(?<=\S)\*(?![\w*])", r"\1", text)
    text = re.sub(r"(?<!\w)_(?=\S)([^_\n]+?)(?<=\S)_(?!\w)", r"\1", text)
    text = re.sub(r"`([^`\n]+)`", r"\1", text).replace("**", "")
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _name_spots(text, places):
    """[(position, place)] wherever a known place is named."""
    spots = []
    for place in places:
        name = re.escape(place["name"]).replace("'", "['’]")
        spots += [(m.start(), place) for m in re.finditer(rf"(?<!\w){name}(?!\w)", text, re.IGNORECASE)]
    return sorted(spots, key=lambda s: s[0])


def _subject(text, position, spots):
    """The place a phrase is about: the last one named before it, else the only one in its sentence."""
    before = [p for at, p in spots if at <= position]
    if before:
        return before[-1]
    end = re.search(r"[.!?](?:\s|$)|\n", text[position:])
    after = {p["name"]: p for at, p in spots if at < position + (end.start() if end else len(text))}
    return next(iter(after.values())) if len(after) == 1 else None


def _fix_grades(text, places, notes):
    spots = _name_spots(text, places)

    def fix(match):
        letter = match["after"] or match["before"]
        if letter not in GRADES and letter not in PENDING_GRADES and not (match["sign1"] or match["sign2"]) \
                and letter not in "DEF":
            return match[0]
        place = _subject(text, match.start(), spots)
        real = place.get("inspection_grade") if place else letter
        if place and real not in GRADES:
            known = PENDING_GRADES.get(real)
            notes.append(f"City records show {place['name']} as {known}." if known else
                         f"City records I checked show no current grade for {place['name']}.")
            real = "unconfirmed"
        return f"{match['pre']}{real}" if match["after"] else f"{real}{match['post']}"
    fixed = _SIGNED.sub(r"\1", _GRADE.sub(fix, text))
    return re.sub(r"\b([Aa])n (?=[BC][\"'”]?[ -])", r"\1 ", re.sub(r"\b([Aa]) (?=(?:A[\"'”]?[ -]" + _BEFORE + r"|A[ -]grade|unconfirmed))",
                                                              r"\1n ", fixed))


def _fix_detours(text, places):
    spots = _name_spots(text, places)

    def fix(match):
        said, unit = match["n"] or match["n2"], match["unit"] or match["unit2"]
        place = _subject(text, match.start(), spots)
        seconds = place.get("detour_seconds") if place else None
        a_limit = re.search(r"\b(?:within|under|below|up to|at most|less than|maximum|max|limit)\b[^.\n]{0,25}$",
                            text[:match.start()], re.IGNORECASE) or \
            re.match(r"\W+(?:\w+\W+){0,3}?(?:limit|maximum|max)\b", text[match.end():], re.IGNORECASE)
        if a_limit or seconds is None or abs(int(said) * 60 - seconds) < 60:
            return match[0]
        minutes = max(1, round(seconds / 60))
        return f"{minutes}{unit}"
    return _DETOUR.sub(fix, text)


def sentences(text):
    """Pieces that join back to the same text."""
    return re.findall(r".+?(?:[.!?]+[\"'”)]*(?=\s|$)|\n|$)\s*", text, flags=re.DOTALL)


def _fix_sentences(text, places, on_route, pending):
    out, said, topic_is_elevator = [], set(), False
    confirmed = {name.lower() for name in on_route}
    for sentence in sentences(text):
        replacement = None
        topic_is_elevator = topic_is_elevator or "elevator" in sentence.lower()
        if topic_is_elevator and _ELEVATOR_OK.search(sentence) and not _UNSURE.search(sentence):
            replacement = ELEVATOR_NOTE
        elif _ADDED.search(sentence) and not _NOT_YET.search(sentence):
            named = {p["name"] for _, p in _name_spots(sentence, places)}
            waiting = {n for n in named or ({pending} if pending else set()) if n.lower() not in confirmed}
            if waiting or (not named and not confirmed):
                name = sorted(waiting)[0] if len(waiting) == 1 else "That stop"
                replacement = f"{name} is not on your route yet." + (
                    " Confirm it in the app to add it." if pending else "")
        if replacement is None:
            out.append(sentence)
        elif replacement not in said:
            said.add(replacement)
            out.append(replacement + (re.search(r"\s*$", sentence)[0] or " "))
    return "".join(out).strip()


def is_transit_claim(sentence):
    """Does it state a train time, a report's result or a saved trip? Only code may say those."""
    return bool((_CLOCK.search(sentence) and _TRAVEL.search(sentence))
                or (_VERDICT.search(sentence) and _TRANSIT.search(sentence)) or _SAVED.search(sentence) or _UNIT.search(sentence)) and not sentence.rstrip().endswith("?")


def with_facts(text, lines):
    """Replace the model's transit claims with sentences written from this turn's results."""
    kept, dropped = [], False
    for sentence in sentences(text):
        if is_transit_claim(sentence):
            dropped = True
        elif not (lines and (_TRANSIT.search(sentence) or re.search(r"\b(?:trip|stairs|minutes)\b", sentence, re.IGNORECASE))):
            kept.append(sentence)
    rest = "".join(kept).strip()
    if lines:
        return "\n".join(filter(None, (*lines, rest)))
    return f"{rest} {NOT_LOOKED_UP}".strip() if dropped else text


def check_reply(reply, places, on_route=(), pending=None):
    """The reply as plain text with wrong claims fixed.

    places: dicts with name, inspection_grade and detour_seconds, from this trip's tool results.
    on_route: names of confirmed stops. pending: name of the stop waiting for the person's answer."""
    places = [p for p in places if p.get("name")]
    notes = []
    text = _fix_detours(_fix_grades(plain_text(reply), places, notes), places)
    text = _fix_sentences(text, places, on_route, pending)
    for note in dict.fromkeys(notes):
        text += " " + note
    return text
