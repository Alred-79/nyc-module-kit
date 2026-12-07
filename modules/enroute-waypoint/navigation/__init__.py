"""Navigation and municipal data for NYC Waypoint (Person 2).

Pure logic (geo, chains, detour, municipal parsing) has no third-party imports, so the
repository checks can test it without packages or keys. Network calls go through
navigation.http, which tests replace with fakes.
"""
