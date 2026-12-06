# borough-buddy

Borough Buddy forms small groups (4 to 6) of nearby neighbours and picks a free public place for them to meet. Test region: New Brunswick, NJ. Spec: [specs/borough-buddy.md](../../specs/borough-buddy.md).

Standard library only. No network, no keys.

## Files

| File | What it does |
|---|---|
| `matching.py` | `find_candidate_groups(residents)`: the deterministic matcher (ported from the team's TypeScript engine). Same input, same groups. |
| `residents.py` | `make_residents(n, seed)`: made-up New Brunswick residents. No real people. |
| `venues.json` | 16 free public places in New Brunswick (parks, libraries, plazas, free museums). Locations checked Dec 6 against the US Census geocoder, Wikipedia and USGS place names; 4 are marked `coords_checked: false` because they are only accurate to about 150-200 m. |
| `venues.py` | `find_suitable_venues(group)`: ranks venues for a group by distance, activity fit, opening time and weather. |
| `service.py` | `post_intent`, `list_matches` (names from [SHARED.md](../../plan/SHARED.md)). Applies the 15-person rule and builds proposed `Plan`s. |

## Try it

```bash
cd modules/borough-buddy
python3 -c "from residents import make_residents; from matching import find_candidate_groups; from venues import find_suitable_venues; g = find_candidate_groups(make_residents(20))[0]; print(g); print(find_suitable_venues(g))"
python3 -m unittest
```

## Rules the code follows

- **Matching:** score out of 100 = proximity 35, interests 25, availability 25, social vibe 10, budget 5. A group is never suggested if anyone is under 18, not opted in or suspended, if there is no shared free slot, if someone blocked someone else, or if the meeting area is past anyone's walking limit.
- **15-person rule:** fewer than 15 opted-in people for one activity, time and area means no group. A demo circle (`circle_id`) is exempt, and the log says so.
- **Privacy:** outputs never carry home locations, full availability, ages or block lists. The meeting area is rounded to about 500 m.
- **Venues:** free only, open at the chosen time, within 1.5 km. "Step-free" is never promised until a venue's access is checked (`step_free` is `null` for all of them today).

## Limits

- Venue hours were entered by hand and are not checked. Four venue locations are approximate (see `coords_note`).
- Not built yet: `respond`, `solve_group` (quorum on plan versions), re-plan on `route.affected`, building groups, E2B simulations, Deep Agents message writer.
