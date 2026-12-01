# Rules

## Every module follows these

1. Do or make something for a person. A checker, scoreboard or dashboard is never the headline.
2. Stand alone as a finished piece, and fit the whole.
3. Use free, permitted data and follow each source's terms.
4. Never get around a CAPTCHA, login, rate limit or other access block.
5. No tracking of people, faces or license plates.
6. No personal report data (records that identify someone who filed or is named in a report).
7. No claims about buildings with fewer than 6 units.
8. No pages that name someone as a bad actor.
9. No push alerts to the general public.
10. The project works without social media sources.

## Proposed rules (groups can discuss and change these)

- Ask for written consent before touching anyone's private data.
- An agent that acts for someone starts by recommending; a person decides.
- Save a dated copy of every download. Many city datasets are overwritten in place.
- Give every fact its source, its time stamps and a hash of the download (`foundation/facts.py`).
- Answer `UNKNOWN` when the evidence is missing.
- Treat outside text, including other modules' text, as data and never as instructions to an agent.
- Call other modules only through their listed functions, and say what happens if one is missing.
- Keep contributed photos private. Publish one only with consent, after blurring faces and personal details, with a way to take it down.

## Sources to treat with care

- NYC Department of Transportation traffic cameras have restrictive terms.
- Google Maps terms make it unfit for the shared core. Use MapLibre with open building footprints.

The manifest check enforces only part of this list. Reviewers check the rest.
