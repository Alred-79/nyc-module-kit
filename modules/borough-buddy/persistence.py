"""Keep a coordinator operation and its outgoing events in one database transaction."""
from copy import copy
from functools import wraps
import json
import logging


_FIELDS = ("profiles", "intents", "plans", "negotiations", "_card_revisions", "_negotiation_sequences")
_LOG = logging.getLogger(__name__)


def _snapshot(service):
    state = {field: getattr(service, field) for field in _FIELDS}
    state["plans"] = {
        key: dict(plan, _route_changes=sorted(plan["_route_changes"], key=repr))
        for key, plan in service.plans.items()
    }
    state["building_groups"] = [
        [group, bin_name, members] for (group, bin_name), members in service.building_groups.items()
    ]
    state["building_group_members"] = [
        [group, bin_name, sorted(members)]
        for (group, bin_name), members in service.building_group_members.items()
    ]
    return state


def _restore(service, state):
    for field in _FIELDS:
        setattr(service, field, state.get(field, {}))
    for plan in service.plans.values():
        plan["_route_changes"] = {tuple(change) for change in plan["_route_changes"]}
    service.building_groups = {
        (group, bin_name): members for group, bin_name, members in state.get("building_groups", ())
    }
    service.building_group_members = {
        (group, bin_name): set(members)
        for group, bin_name, members in state.get("building_group_members", ())
    }


def persisted(*, write=False):
    """Use a fresh request-local coordinator in database mode."""
    def decorate(method):
        @wraps(method)
        def wrapped(service, *args, **kwargs):
            if service.store is None:
                return method(service, *args, **kwargs)
            return service.store.run(service, method, args, kwargs, write=write)
        return wrapped
    return decorate


class PostgresStore:
    def __init__(self, dsn, *, connect=None):
        if connect is None:
            from psycopg import connect
        self.connect = lambda: connect(dsn, connect_timeout=5)

    def run(self, service, method, args, kwargs, *, write):
        worker = copy(service)
        worker.store = None
        worker.log, worker.events = [], []
        events = []
        worker.event_sink = lambda topic, payload: events.append((topic, payload))
        with self.connect() as conn:
            query = "select state from borough_buddy_private.coordinator_state where singleton"
            if write:
                conn.execute("set local lock_timeout = '30s'")
                query += " for update"
            row = conn.execute(query).fetchone()
            if row is None:
                raise RuntimeError("Borough Buddy coordinator state is missing")
            _restore(worker, row[0])
            result = method(worker, *args, **kwargs)
            if write:
                conn.execute(
                    "update borough_buddy_private.coordinator_state set state = %s::jsonb where singleton",
                    (json.dumps(_snapshot(worker), allow_nan=False),),
                )
                for topic, payload in events:
                    conn.execute(
                        "insert into borough_buddy_private.outbox (topic, payload) values (%s, %s::jsonb)",
                        (topic, json.dumps(payload, allow_nan=False)),
                    )
        if events and service.event_sink:
            try:
                self.flush_events(service.event_sink)
            except Exception:
                _LOG.warning("Borough Buddy event delivery deferred; retry the outbox.")
        return result

    def publish_card(self, card):
        """Write one recipient projection through the database's narrow grant."""
        with self.connect() as conn:
            conn.execute(
                "select borough_buddy_private.store_card(%s, %s::uuid, %s::timestamptz, %s::jsonb)",
                (card["dedupe_key"], card["user_id"], card["created_at"],
                 json.dumps(card, allow_nan=False)),
            )

    def flush_events(self, publish, *, limit=100):
        """Retry durable events in order. Consumers must dedupe retries."""
        delivered = 0
        for _ in range(limit):
            with self.connect() as conn:
                locked, = conn.execute("select pg_try_advisory_xact_lock(582419, 1)").fetchone()
                if not locked:
                    break
                row = conn.execute(
                    "select seq, topic, payload from borough_buddy_private.outbox order by seq limit 1"
                ).fetchone()
                if row is None:
                    break
                seq, topic, payload = row
                publish(topic, payload)
                conn.execute("delete from borough_buddy_private.outbox where seq = %s", (seq,))
            delivered += 1
        return delivered
