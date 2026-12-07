-- Import the existing New Brunswick candidates for curator review.
-- The review flags keep all seed records out of the public catalog.
insert into public.borough_buddy_venues
  (venue_id, name, kind, lat, lon, free, indoor, step_free, "open", good_for)
select venue_id, name, kind, lat, lon, free, indoor, step_free, "open", good_for
from jsonb_to_recordset($venues$
[
  {
    "venue_id": "nb-buccleuch-park",
    "name": "Buccleuch Park",
    "kind": "park",
    "lat": 40.5048,
    "lon": -74.4596,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": false
    },
    "good_for": [
      "running",
      "dogs",
      "hiking",
      "photography",
      "basketball",
      "yoga"
    ]
  },
  {
    "venue_id": "nb-boyd-park",
    "name": "Elmer B. Boyd Park",
    "kind": "park",
    "lat": 40.4905,
    "lon": -74.4363,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": false
    },
    "good_for": [
      "running",
      "photography",
      "live music",
      "yoga",
      "dogs"
    ]
  },
  {
    "venue_id": "nb-feaster-park",
    "name": "Feaster Park",
    "kind": "park",
    "lat": 40.4846,
    "lon": -74.4428,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": false
    },
    "good_for": [
      "basketball",
      "running",
      "gardening",
      "dogs"
    ]
  },
  {
    "venue_id": "nb-pittman-park",
    "name": "Pittman Park",
    "kind": "park",
    "lat": 40.4834,
    "lon": -74.4415,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": false
    },
    "good_for": [
      "basketball",
      "running",
      "dogs"
    ]
  },
  {
    "venue_id": "nb-kossuth-park",
    "name": "Kossuth Park",
    "kind": "park",
    "lat": 40.4957,
    "lon": -74.4535,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": false
    },
    "good_for": [
      "dogs",
      "coffee",
      "books",
      "chess"
    ]
  },
  {
    "venue_id": "nb-free-public-library",
    "name": "New Brunswick Free Public Library",
    "kind": "library",
    "lat": 40.4916,
    "lon": -74.4457,
    "free": true,
    "indoor": true,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": true
    },
    "good_for": [
      "books",
      "chess",
      "board games",
      "volunteering",
      "film"
    ]
  },
  {
    "venue_id": "nb-monument-square",
    "name": "Monument Square",
    "kind": "plaza",
    "lat": 40.4938,
    "lon": -74.4437,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": true
    },
    "good_for": [
      "coffee",
      "art",
      "photography"
    ]
  },
  {
    "venue_id": "nb-kilmer-square",
    "name": "Kilmer Square",
    "kind": "plaza",
    "lat": 40.4966,
    "lon": -74.444,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": true
    },
    "good_for": [
      "coffee",
      "live music",
      "trivia",
      "comedy"
    ]
  },
  {
    "venue_id": "nb-voorhees-mall",
    "name": "Voorhees Mall",
    "kind": "campus",
    "lat": 40.5002,
    "lon": -74.4495,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": false
    },
    "good_for": [
      "books",
      "yoga",
      "photography",
      "board games"
    ]
  },
  {
    "venue_id": "nb-alexander-library",
    "name": "Alexander Library (Rutgers)",
    "kind": "library",
    "lat": 40.5032,
    "lon": -74.4518,
    "free": true,
    "indoor": true,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": true
    },
    "good_for": [
      "books",
      "chess",
      "film"
    ]
  },
  {
    "venue_id": "nb-zimmerli",
    "name": "Zimmerli Art Museum",
    "kind": "museum",
    "lat": 40.4988,
    "lon": -74.4485,
    "free": true,
    "indoor": true,
    "step_free": null,
    "open": {
      "morning": false,
      "afternoon": true,
      "evening": false
    },
    "good_for": [
      "art",
      "photography"
    ]
  },
  {
    "venue_id": "nb-geology-museum",
    "name": "Rutgers Geology Museum",
    "kind": "museum",
    "lat": 40.4978,
    "lon": -74.4466,
    "free": true,
    "indoor": true,
    "step_free": null,
    "open": {
      "morning": false,
      "afternoon": true,
      "evening": false
    },
    "good_for": [
      "hiking",
      "photography",
      "volunteering"
    ]
  },
  {
    "venue_id": "nb-student-center",
    "name": "Rutgers Student Center lobby",
    "kind": "community",
    "lat": 40.5025,
    "lon": -74.4513,
    "free": true,
    "indoor": true,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": true
    },
    "good_for": [
      "board games",
      "trivia",
      "coffee",
      "chess"
    ]
  },
  {
    "venue_id": "nb-old-queens",
    "name": "Old Queens lawn",
    "kind": "campus",
    "lat": 40.4988,
    "lon": -74.4463,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": false
    },
    "good_for": [
      "books",
      "photography",
      "coffee"
    ]
  },
  {
    "venue_id": "nb-raritan-riverwalk",
    "name": "Raritan riverfront path (Albany St Bridge)",
    "kind": "park",
    "lat": 40.4955,
    "lon": -74.4385,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": false
    },
    "good_for": [
      "running",
      "photography",
      "hiking",
      "dogs"
    ]
  },
  {
    "venue_id": "nb-station-plaza",
    "name": "Plaza by New Brunswick train station",
    "kind": "plaza",
    "lat": 40.4964,
    "lon": -74.4464,
    "free": true,
    "indoor": false,
    "step_free": null,
    "open": {
      "morning": true,
      "afternoon": true,
      "evening": true
    },
    "good_for": [
      "coffee",
      "art"
    ]
  }
]
$venues$::jsonb) as candidate(
  venue_id text, name text, kind text, lat double precision, lon double precision,
  free boolean, indoor boolean, step_free boolean, "open" jsonb, good_for text[]
)
on conflict (venue_id) do nothing;
