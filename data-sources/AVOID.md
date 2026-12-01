# Sources to avoid or handle with care

Terms change. Read the current terms before you rely on any source.

## Do not use

| Source | Why |
|---|---|
| Any page behind a CAPTCHA, login, session token or bot protection, including undocumented interfaces behind city web portals | The project never gets around access blocks. |
| Unsecured or private camera listings | Private footage and people's privacy. |
| Google Maps data in the shared core | Its terms do not fit: they limit caching, use with other maps and some data uses. |
| Citizen, scanner audio services and Waze data | Their terms restrict this kind of reuse. |
| Personal or identifying report data | Against the project rules. |

## Handle with care

| Source | Care needed |
|---|---|
| NYC DOT traffic cameras | Restrictive terms. Read them first; many uses are not allowed. Never track people, faces or plates. |
| Windy webcams | Needs a key. Its terms forbid continuous scanning, heavy automated use, publishing graphics of the images and passing content on. Suited to showing a person a view on demand. |
| Parking violation datasets | They contain plate fields. Drop them when you download. |
| OpenStreetMap's public Nominatim and Overpass servers | Volunteer-run with usage limits. No bulk geocoding. |
| Any dataset overwritten in place | Save dated copies, or you cannot show what it said before. |
| Lists of "NYC APIs" found online | Many entries are dead or wrong. Check each with a real request. |
