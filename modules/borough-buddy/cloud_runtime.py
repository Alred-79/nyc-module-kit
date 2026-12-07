"""Cloud wiring for the shared host. All secrets stay server-side."""
import json
import os
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import UUID

from persistence import PostgresStore
from service import Service, configure_runtime
from sponsor_tools import draft_friendly_message, suggest_activity_bedrock


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Supabase:
    def __init__(self, url, publishable_key, secret_key=None, *, opener=None, card_store=None):
        parts = urlsplit(url)
        if (parts.scheme != "https" or not parts.hostname or parts.username
                or parts.password or parts.query or parts.fragment or parts.path not in ("", "/")):
            raise ValueError("SUPABASE_URL must be an HTTPS project origin")
        self.url = url.rstrip("/")
        self.publishable_key = publishable_key
        self.secret_key = secret_key
        self.card_store = card_store
        self.opener = opener or build_opener(_NoRedirect()).open

    def _request(self, path, key, *, token=None, payload=None):
        headers = {"apikey": key, "Accept": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        if payload is not None:
            headers["Content-Type"] = "application/json"
        data = None if payload is None else json.dumps(payload).encode()
        with self.opener(Request(self.url + path, data=data, headers=headers), timeout=5) as response:
            raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Supabase response exceeded size limit")
        return json.loads(raw) if raw else None

    def actor_id(self, access_token):
        """Resolve a Supabase session to the UUID the host passes to resident APIs."""
        if not access_token:
            return None
        try:
            user = self._request("/auth/v1/user", self.publishable_key, token=access_token)
            if not isinstance(user, dict) or user.get("is_anonymous"):
                return None
            return str(UUID(user["id"]))
        except HTTPError as error:
            if error.code in (400, 401, 403):
                return None
            raise
        except (KeyError, ValueError, TypeError):
            return None

    def verified_venues(self):
        fields = ("venue_id,name,kind,lat,lon,free,indoor,step_free,accessibility,open,closed_days,"
                  "closed_slots,good_for,verified,opening_hours_verified")
        rows = self._request("/rest/v1/borough_buddy_venues?" + urlencode({
            "select": fields, "order": "venue_id", "limit": 1000,
        }), self.publishable_key)
        if not isinstance(rows, list):
            raise ValueError("Supabase venue catalog is unavailable")
        return rows

    def list_cards(self, access_token):
        """Read card projections with the caller's token, so RLS filters the rows."""
        if not access_token:
            return []
        rows = self._request(
            "/rest/v1/borough_buddy_cards?select=card&order=created_at.desc&limit=100",
            self.publishable_key, token=access_token,
        )
        return [row["card"] for row in rows]

    def publish_card(self, card):
        if self.card_store:
            return self.card_store.publish_card(card)
        if not self.secret_key:
            raise RuntimeError("Supabase card delivery is not configured")
        token = self.secret_key if self.secret_key.startswith("eyJ") else None
        self._request("/rest/v1/rpc/borough_buddy_store_card", self.secret_key, token=token, payload={
            "p_dedupe_key": card["dedupe_key"],
            "p_user_id": str(UUID(card["user_id"])),
            "p_created_at": card["created_at"],
            "p_card": card,
        })


def build_cloud_service(*, publish, **service_options):
    """Host supplies its event publisher and route validation callbacks.

    Returns the coordinator and the identity adapter. The host independently
    subscribes Supabase.publish_card to card.ready using its retrying outbox.
    """
    planner = suggest_activity_bedrock if os.getenv("BOROUGH_BUDDY_BEDROCK_MODEL") else None
    if planner and os.getenv("BOROUGH_BUDDY_ENABLE_MODEL_COPY") == "1":
        service_options.setdefault("counter_writer", draft_friendly_message)
    store = PostgresStore(os.environ["BOROUGH_BUDDY_DATABASE_URL"])
    supabase = Supabase(os.environ["SUPABASE_URL"], os.environ["SUPABASE_PUBLISHABLE_KEY"],
                        card_store=store)
    key = service_options.pop("pseudonym_key", None)
    if key is None:
        key = bytes.fromhex(os.environ["BOROUGH_BUDDY_PSEUDONYM_KEY"])
    if not isinstance(key, bytes) or len(key) < 32:
        raise ValueError("Borough Buddy requires a stable pseudonym key of at least 32 bytes")
    coordinator = Service(venue_loader=supabase.verified_venues, event_sink=publish,
                          activity_planner=planner, store=store,
                          pseudonym_key=key, **service_options)
    return coordinator, supabase


def install_cloud_service(bus, *, event_validator, route_departure_limit,
                          register_discovery_job=None, **service_options):
    """Register Borough Buddy on the shared host bus at startup."""
    if not callable(event_validator) or not callable(route_departure_limit):
        raise TypeError("The host must supply route event authentication and route checks")
    coordinator, supabase = build_cloud_service(
        publish=bus.publish, event_validator=event_validator,
        route_departure_limit=route_departure_limit, **service_options,
    )

    def on_card_ready(card):
        # This topic is shared by all modules. Only our coordinator's cards
        # belong in the Borough Buddy recipient projection.
        if not isinstance(card, dict):
            return
        card_id = card.get("card_id")
        facts = card.get("facts")
        if (isinstance(card_id, str) and card_id.startswith("borough-buddy-")
                and isinstance(facts, list) and len(facts) == 1
                and isinstance(facts[0], dict)
                and facts[0].get("source") == "borough-buddy-plan"):
            supabase.publish_card(card)

    bus.subscribe("card.ready", on_card_ready)
    bus.subscribe("route.affected", coordinator.route_affected)
    if register_discovery_job is not None:
        register_discovery_job(coordinator.plan_neighbor_meetups)
    configure_runtime(coordinator)
    return coordinator, supabase
