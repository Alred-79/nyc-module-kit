"""Small versioned-record store. A sparse due-time index schedules work and lease recovery."""
import json
import sqlite3
import threading
from contextlib import closing
from pathlib import Path

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError


class Conflict(Exception):
    """A different request or worker changed this version."""


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


class SQLiteStore:
    def __init__(self, path):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS records (
                pk TEXT NOT NULL, sk TEXT NOT NULL, rev INTEGER NOT NULL, body TEXT NOT NULL,
                due INTEGER, PRIMARY KEY(pk,sk))""")
            db.execute("CREATE INDEX IF NOT EXISTS queue ON records(due) WHERE due IS NOT NULL")

    def connect(self):
        return sqlite3.connect(self.path, timeout=10, isolation_level=None)

    def get(self, pk, sk):
        with closing(self.connect()) as db:
            row = db.execute("SELECT rev,body FROM records WHERE pk=? AND sk=?", (pk, sk)).fetchone()
        return (row[0], json.loads(row[1])) if row else (0, None)

    def put(self, pk, sk, value, rev):
        with closing(self.connect()) as db:
            if rev == 0:
                updated = db.execute(
                    "INSERT OR IGNORE INTO records VALUES (?,?,?,?,?)",
                    (pk, sk, 1, encode(value), value.get("due")),
                )
            else:
                updated = db.execute(
                    "UPDATE records SET rev=rev+1,body=?,due=? WHERE pk=? AND sk=? AND rev=?",
                    (encode(value), value.get("due"), pk, sk, rev),
                )
            if not updated.rowcount:
                raise Conflict()

    def delete(self, pk, sk):
        with closing(self.connect()) as db:
            db.execute("DELETE FROM records WHERE pk=? AND sk=?", (pk, sk))

    def records(self, pk, prefix):
        with closing(self.connect()) as db:
            rows = db.execute(
                "SELECT body FROM records WHERE pk=? AND sk>=? AND sk<? ORDER BY sk",
                (pk, prefix, prefix + "\uffff"),
            )
            return [json.loads(row[0]) for row in rows]

    def ready(self, now):
        with closing(self.connect()) as db:
            return db.execute(
                "SELECT pk,sk FROM records WHERE due<=? ORDER BY due LIMIT 16", (now,)
            ).fetchall()


class DynamoStore:
    def __init__(self, table_factory):
        self.table_factory = table_factory
        self.local = threading.local()

    @property
    def table(self):
        # Boto3 resource objects belong to the thread that uses them.
        if not hasattr(self.local, "table"):
            self.local.table = self.table_factory()
        return self.local.table

    def get(self, pk, sk):
        item = self.table.get_item(Key={"pk": pk, "sk": sk}, ConsistentRead=True).get("Item")
        return (int(item["rev"]), json.loads(item["body"])) if item else (0, None)

    def put(self, pk, sk, value, rev):
        item = {"pk": pk, "sk": sk, "rev": rev + 1, "body": encode(value)}
        if "due" in value:
            item.update(qpk="jobs", due=value["due"])
        if "expires" in value:
            item["expires"] = value["expires"]
        condition = {"ConditionExpression": "attribute_not_exists(pk)"}
        if rev:
            condition = {"ConditionExpression": "rev = :old", "ExpressionAttributeValues": {":old": rev}}
        try:
            self.table.put_item(Item=item, **condition)
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise Conflict() from exc
            raise

    def delete(self, pk, sk):
        self.table.delete_item(Key={"pk": pk, "sk": sk})

    def records(self, pk, prefix):
        args = {"KeyConditionExpression": Key("pk").eq(pk) & Key("sk").begins_with(prefix),
                "ConsistentRead": True, "ProjectionExpression": "body"}
        result = []
        while True:
            page = self.table.query(**args)
            result.extend(json.loads(row["body"]) for row in page["Items"])
            if "LastEvaluatedKey" not in page:
                return result
            args["ExclusiveStartKey"] = page["LastEvaluatedKey"]

    def ready(self, now):
        page = self.table.query(
            IndexName="queue", KeyConditionExpression=Key("qpk").eq("jobs") & Key("due").lte(now),
            ProjectionExpression="pk,sk", Limit=16,
        )
        return [(row["pk"], row["sk"]) for row in page["Items"]]


def change(store, pk, sk, edit):
    """Reapply a pure edit against the newest value when writes race."""
    for _ in range(12):
        rev, value = store.get(pk, sk)
        updated = edit(value)
        try:
            store.put(pk, sk, updated, rev)
            return updated
        except Conflict:
            continue
    raise Conflict()
