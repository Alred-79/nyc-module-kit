# New Brunswick venue review — 2026-12-07

This sheet records the curator review of the 16 candidate venues in `venues.json`, plus one park added during the review (Liberty Square Park). Research and sources are listed for each venue. A venue is marked `verified` only after a human reviewer confirms the row. The reviewer's name and the date are recorded in the venue record.

**Reviewer:** Arnav2006-git (approved the 8 venues below on 2026-12-07) · **Research date:** 2026-12-07

## How the catalog models hours

`venues.json` records hours as `morning`, `afternoon` and `evening` flags, a `closed_days` list of whole weekdays (Zimmerli `mon`, `tue`; library `sun`) and a `closed_slots` list for early closings (library `fri-evening`, `sat-evening`). The matcher never picks a venue at those times. Exact opening times are kept in each venue's `hours_note`.

## Approved for recommendations

| Venue | Free | Hours (source) | Flags m/a/e | Notes |
|---|---|---|---|---|
| New Brunswick Free Public Library, 60 Livingston Ave | Yes (public library) | Mon–Thu 10 a.m.–9 p.m.; Fri–Sat 10 a.m.–5 p.m.; Sunday not listed ([nbfpl.org](https://nbfpl.org/)) | ✓ ✓ ✓ | Evening is Mon–Thu only. Indoors. Step-free (see Accessibility below). |
| Zimmerli Art Museum, 71 Hamilton St | Yes, "FREE admission to all" | Wed and Fri 11 a.m.–6 p.m.; Thu 11 a.m.–8 p.m.; Sat–Sun noon–5 p.m.; closed Mon–Tue and Dec 25–Jan 1 ([zimmerli.rutgers.edu/visit](https://zimmerli.rutgers.edu/visit)) | ✗ ✓ ✗ | No food, drinks or large bags in the galleries. The access coordinator asks for 2 weeks' notice for access requests. |
| Buccleuch Park | Yes (city park) | Sunrise to 1 hour after sunset, NB Municipal Code § 12.28.010; Buccleuch Park is named in § 12.28.350 ([summary](https://cityrulelookup.com/curfew/park-curfew/new-brunswick-nj), [code](https://library.municode.com/nj/new_brunswick)) | ✓ ✓ ✗ | 78 acres, fields, fitness trail, gazebo and pavilion ([newbrunswick.com](https://newbrunswick.com/pub/listing/profile/335/outdoor_parks_amp_nature/Buccleuch+Park)) |
| Elmer B. Boyd Park | Yes | 7 a.m. to sundown ([newbrunswick.com](https://newbrunswick.com/pub/listing/profile/255/outdoor_parks_amp_nature/Boyd+Park)); also named in § 12.28.350 | ✓ ✓ ✗ | Riverfront park with a lit 3/4-mile tow path. Middlesex County park system. |
| Feaster Park | Yes (city park) | § 12.28.010 hours; Feaster Park is named in § 12.28.350 | ✓ ✓ ✗ | Renovated with the Trust for Public Land ([Rutgers CUES](https://cues.rutgers.edu/feaster-park/)). Coordinates match OpenStreetMap. |
| Pittman Park | Yes (city park) | § 12.28.010 applies to all city parks; Pittman was folded into the park system ([Trust for Public Land](https://www.tpl.org/?p=73033)) | ✓ ✓ ✗ | **Coordinates corrected** from 40.4834, -74.4415 to the OpenStreetMap point 40.4845, -74.4443 (about 250 m). |
| Liberty Square Park (new), Neilson, Bayard and Liberty Sts | Yes (city park) | Dawn to 1 hour after sunset, 7 days ([news report of the Oct 2025 opening](https://magic983.com/2025/10/24/new-brunswick-opens-4m-liberty-square-park-on-former-garage-site/)) | ✓ ✓ ✗ | Added at this review. 1.19-acre downtown park on the former Wolfson garage site; dog run, slides, climbing wall. Coordinates from OpenStreetMap. Called "accessible" in the report, but step-free access is unconfirmed. |
| Kossuth Park, 77 Harvey St | Yes (city park) | § 12.28.010 | ✓ ✓ ✗ | City parcel Block 418 Lot 54 ([NJ parcels](https://njparcels.com/property/1213/418/54)); futsal field. Coordinates nudged to the OpenStreetMap point (about 75 m). |

## Held: not recommended until someone confirms

| Venue | Why it is held | What would clear it |
|---|---|---|
| Alexander Library (Rutgers) | Public visitors get only "limited hours", and late-night and weekend access can be Rutgers-only. The hours page did not load. | Rutgers Libraries' current public hours for Alexander |
| Rutgers Student Center lobby | Hours are 7 a.m.–midnight ([SCA](https://sca.rutgers.edu/student-centers/hours-and-directions)), but an older page says a Rutgers ID is required to enter | Confirmation from SCA (848-445-1300) that non-Rutgers residents may enter |
| Rutgers Geology Museum | Admission is free, but the museum's site was unreachable and the listed hours conflict (Thu–Fri 10–4 in summer 2025 vs Tue–Fri 10–4) | The current hours from the museum's site |
| Voorhees Mall; Old Queens lawn | Rutgers campus grounds. No public-use or gathering policy was found. | A Rutgers grounds-use policy for small informal groups |
| Kilmer Square | A tree-lined plaza tied to a private office complex at 100 Albany St. Ownership and public-use rules were not found. | The property manager or city record confirming public access |
| Monument Square | A small downtown square at Livingston Ave and George St. No official hours or owner were found. | City confirmation of hours and ownership |
| Raritan riverfront path | Part of Boyd Park's tow path, so it duplicates Boyd Park. Its coordinates were never checked. | Merge into Boyd Park or check its coordinates |
| Plaza by New Brunswick station | No source for public use. It is a transit plaza and a poor meeting spot. | Recommend removing it |

## Accessibility (reviewed 2026-12-07, reviewer Arnav2006-git)

Onboarding lets residents require `step-free`, `low-sensory`, `hearing-support` or `nearby-restroom`. A requirement is a hard rule: a venue is proposed only when the need is confirmed for it. Only a venue's own official page counts as a source.

| Venue | Confirmed | Source | Not marked, and why |
|---|---|---|---|
| New Brunswick Free Public Library | **step-free**: accessible entrance with door switches, ramps with handrails, elevator to all levels | [nbfpl.org/services/accessibility](https://nbfpl.org/services/accessibility) | Restrooms and hearing support are not mentioned (its ASL books and captioned DVDs are not meetup support) |
| Zimmerli Art Museum | **step-free**: ramp entrance left of the main stairs, one elevator to all levels, ramps between galleries | [zimmerli.rutgers.edu/node/102](https://zimmerli.rutgers.edu/node/102) | `nearby-restroom` (accessible bathrooms on site) and `low-sensory` (KultureCity certified, sensory bags) were found but not approved at this review. Sign language and captioning are for events with advance notice only, so not `hearing-support`. |
| Six verified parks | nothing | — | Only auto-generated listings mention paths or restrooms (for example a "paved, wheelchair accessible" Boyd Park tow path); not used |

## Follow-ups

1. **Per-weekday hours.** `closed_days` and `closed_slots` now handle weekday closures. The Zimmerli's late Thursday (to 8 p.m.) is left out to stay conservative: its evening flag is off.
2. **Re-check every 30 days.** The Supabase venue policy hides venues whose `verified_at` is older than 30 days. Next review due by **2027-01-06**. Run `supabase/venue_review_2026-12-07.sql` against the hosted project to apply this review there.
3. **Reach 15–25 verified venues.** Eight are verified. Researched but not added:
   - Joyce Kilmer Park, 143 Joyce Kilmer Ave: city-owned; amenities come only from directory sites. OpenStreetMap: 40.4881, -74.4544.
   - Recreation Park: amenities unknown. OpenStreetMap: 40.4786, -74.4424.
   - Memorial Stadium: a stadium and pool that may charge or restrict use.
   - Murphy Park: not located.
4. **Accessibility for the parks** is unknown. The City of New Brunswick parks department (732-745-5007) is the best source for paths and restrooms. See the Accessibility section above.
5. **Winter.** Parks close around 5:30 p.m. in December (sunset plus 1 hour). The matcher does not consider weather.
