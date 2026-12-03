# Spec

Module: borough-buddy

## What we are building
Borough Buddy helps NYC renters aged 22 to 35 make friends with people who live a short walk away. A person signs up, adds their interests, free times and rough neighborhood, and the app puts them in a small group of 4 to 6 compatible neighbors. It then picks a free public place nearby (a park, plaza, library or public space), suggests a time that works for everyone, collects RSVPs and opens a group chat. After the meetup each person gives private feedback, and groups that click are offered another meetup.

For this hackathon we cover one pilot neighborhood (East Village), a catalog of 15 to 25 checked venues and a demo with six test accounts going from sign-up to a confirmed meetup and a follow-up suggestion. Matching, scheduling and venue ranking are plain rules that give the same answer every time; an AI model only writes friendly messages.

Privacy and consent: home locations, full availability, ages, block lists and feedback never leave our backend. Only public venue locations are shown. Nobody is put in a group, RSVP'd or messaged without opting in, and the app never accepts an invitation on someone's behalf. The demo uses made-up residents only.

Not included: payments, ads, landlord tools, public profiles, direct messages between strangers, or coverage beyond one neighborhood.

## Sponsor tools
- LangChain Deep Agents: runs the meetup coordinator. It takes a group from our matching engine, calls our own tools to rank venues, check the weather and find a shared time slot, then drafts the invitation and a few icebreakers for people to approve. It only sees group interests, time slots and public venue details, never home locations.
- E2B: runs our matching and venue code in a sandbox with no keys and internet off. We use it to simulate neighborhoods of hundreds of made-up residents to test and tune the matching weights, and to run the scripts that turn city datasets into our venue catalog.
- AWS:

## Data sources
- NYC DOT Pedestrian Plazas: https://data.cityofnewyork.us/d/5dck-9m6g
- Privately Owned Public Spaces (POPS), NYC Planning: https://www.arcgis.com/home/item.html?id=3b86a13803e043179781b43ac950fcb1
- NYC Parks Properties: https://www.arcgis.com/home/item.html?id=aa0d71a384f5434baa321e24a2f81ad2
- GreenThumb community gardens: https://data.cityofnewyork.us/d/p78i-pat6
- NYPL library locations: https://data.cityofnewyork.us/d/feuq-due4
- NYC Parks public events, next 14 days: https://data.cityofnewyork.us/d/w3wp-dpdi
- 2020 Neighborhood Tabulation Areas, for the pilot boundary: https://data.cityofnewyork.us/d/9nt8-h7nd
- National Weather Service forecasts: https://www.weather.gov/documentation/services-web-api
- OpenStreetMap, small one-off lookups only: https://wiki.openstreetmap.org/wiki/Overpass_API
- Google Places API, for extra venue details such as opening hours, fetched when needed and not stored beyond place IDs: https://developers.google.com/maps/documentation/places/web-service
