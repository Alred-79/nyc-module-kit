# Spec

Module: enroute-waypoint

## What we are building

NYC Waypoint is a mobile-first pedestrian navigation companion that helps people discover independent local businesses along their walking route.

A user enters a destination and asks for something like "an independent Thai restaurant with a good health inspection grade and less than a five-minute detour." The app finds candidates using NYC restaurant inspection data and Google Places, filters out known chains, calculates real walking detours, and asks the user to confirm before adding a stop to the route.

It has three experiences:

- **Ask:** natural-language requests for a niche restaurant, cafe or store along the route, with actual detour times.
- **See:** the user takes one photo of their surroundings and gets contextual help tied to the next verified route instruction, with a simple directional indicator derived from the verified route (not true AR). If the photo does not support reliable guidance, the app falls back to map guidance.
- **Discover:** opt-in, occasional suggestions of related independent businesses as the user walks. Suggestions are triggered by deterministic distance thresholds and cooldowns, not by a model call on every GPS update.

GPS and camera are used only with consent, photos and location history are not stored, and the app asks before changing the route. It never decides whether crossing a street is safe and never invents directions; those come only from verified routing data. No keys or personal data are committed.

## Sponsor tools

* LangChain Deep Agents: The central agent is built with the `deepagents` package. It handles planning, custom tools (route lookup, place search, municipal data lookup, detour calculation, photo analysis, similar-place discovery), trip context, and human-in-the-loop confirmation before any route change.
* E2B: Not used. The app does not need arbitrary code execution.
* AWS: Amazon Bedrock provides the language model for conversation and tool selection, and the multimodal model for photo understanding. The backend runs locally and calls Bedrock for inference.

## Data sources

* NYC DOHMH Restaurant Inspection Results (NYC Open Data): names, cuisine, locations, inspection grades and inspection dates. We show inspection dates and do not present them as a guarantee of current conditions.
* Google Places: ratings, hours and business information.
* Google Routes: walking directions and detour times.
* A configurable known-chain list. A business not on the list is not guaranteed to be independent.
* Offline test fixtures, clearly labeled as simulated data.
