# Sources to avoid or handle with care

Terms change. Read the current terms before you rely on any source.

## Do not use

| Source | Why |
|---|---|
| Any page behind a CAPTCHA, login, session token or bot protection, including undocumented interfaces behind city web portals | The project never gets around access blocks. |
| Unsecured or private camera listings | Private footage and people's privacy. |
| Google Maps data in the shared core | Its terms do not fit: they limit caching, use with other maps and some data uses. |
| Citizen, scanner audio services and Waze data | Their terms restrict this kind of reuse. |
| Personal or identifying report data | The people named have not agreed to your use. |
| License plate lookup services (for example How's My Driving) | Plate tracking is against the project rules. |
| Data pulled from Google Street View imagery | Google's terms. |

## Handle with care

| Source | Care needed |
|---|---|
| NYC DOT traffic cameras | Restrictive terms. Read them first; many uses are not allowed. Never track people, faces or plates. |
| Windy webcams | Needs a key. Its terms forbid continuous scanning, heavy automated use, publishing graphics of the images and passing content on. Suited to showing a person a view on demand. |
| Parking violation datasets | They contain plate fields. Drop them when you download. |
| OpenStreetMap's public Nominatim and Overpass servers | Volunteer-run with usage limits. No bulk geocoding. |
| Any dataset overwritten in place | Save dated copies, or you cannot show what it said before. |
| Lists of "NYC APIs" found online | Many entries are dead or wrong. Check each with a real request. |

## Reported dead, wrong or hard to get

Seen on lists of "NYC APIs". Checked on 2026-11-29; verify again before ruling anything out.

| Claimed source | What was found |
|---|---|
| Data.gov `catalog.data.gov/api/3` | The search call returned "not found". |
| Hourly city air quality readings (PM2.5) | No such open dataset was found. |
| Combined sewer overflow live advisories | No city feed was found. |
| Ship positions (AIS) from AISHub or VesselAPI | One requires your own receiver; the other needs a key with a very small free tier. |
| Weather Underground station API | Keys go to station owners. |
| Cooper Hewitt REST path | Returned "not found". |
| 511NY camera snapshot links | Returned a web page, not an image. |
| Film permits as a live source | The portal showed recent updates while the newest permits were months old. |
| A dedicated sidewalk shed dataset | Not found; sheds appear inside building permit datasets. |
