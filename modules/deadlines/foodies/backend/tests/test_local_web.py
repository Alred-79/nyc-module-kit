import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.adapters import PROVIDERS
from backend.main import create_app


class LocalPublicTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = str(Path(directory.name) / "public.sqlite3")
        self.env = patch.dict(
            os.environ,
            {
                "SCOUT_MODE": "live",
                "AWS_PROFILE": "ambient-account",
                "SCOUT_LOCAL_BEDROCK_PROFILE": "",
                "BEDROCK_MODEL_ID": "ambient-model",
            },
        )
        self.env.start()
        self.addCleanup(self.env.stop)
        self.app = create_app(local_public=True, db_path=self.path, start_worker=False)
        self.api = TestClient(
            self.app, base_url="http://127.0.0.1", client=("127.0.0.1", 61000)
        )
        self.addCleanup(self.api.close)

    def test_local_auth_real_adapter_routing_and_deterministic_planner(self):
        self.assertEqual(
            self.api.get("/health").json(),
            {"status": "ok", "mode": "live", "auth": "local"},
        )
        session = self.api.post("/v1/demo-session").json()
        self.assertEqual(session["mode"], "live")
        headers = {"Authorization": "Bearer " + session["access_token"]}
        shift = {
            "area": "Midtown",
            "cuisine": "Bowls",
            "permit_borough": "All boroughs",
            "permit_category": "Mobile food vending",
            "date": "2026-12-08",
        }

        def no_coverage(candidates, shift, start, end):
            return {
                (c["id"], group): ({}, None, "No matching observation.")
                for c in candidates
                for group in PROVIDERS
            }

        with (
            patch("backend.adapters.collect_live", side_effect=no_coverage) as adapters,
            patch("backend.adapters.nearby_stations", return_value=([], "2026-12-07T12:00:00Z")),
            patch("backend.transit_alerts.current_alerts", return_value={"status": "unavailable"}),
            patch("backend.agent._bedrock_model") as model,
        ):
            ids = []
            for start, end in [("12:00", "14:00"), ("17:00", "19:00")]:
                job = self.api.post(
                    "/v1/recommendation-jobs",
                    headers=headers,
                    json={**shift, "start_time": start, "end_time": end},
                )
                self.assertEqual(job.status_code, 202, job.text)
                pk, sk = self.app.state.store.ready(int(time.time()))[0]
                self.app.state.worker.process(pk, sk)
                report_id = job.json()["id"]
                ids.append(report_id)
                report = self.api.get(
                    "/v1/reports/" + report_id, headers=headers
                ).json()
                self.assertEqual(report["mode"], "live")
                self.assertEqual(report["planner"], {"source": "fallback"})
                self.assertTrue(report["candidates"])
                self.assertTrue(
                    any(
                        e["source"] == "MTA Subway Hourly Ridership"
                        for e in report["evidence"]
                    )
                )
                self.assertFalse(
                    any(e["kind"] == "fixture" for e in report["evidence"])
                )
                self.assertEqual(
                    self.api.get("/v1/reports/" + report_id).status_code, 401
                )
                other = self.api.post("/v1/demo-session").json()["access_token"]
                self.assertEqual(
                    self.api.get(
                        "/v1/reports/" + report_id,
                        headers={"Authorization": "Bearer " + other},
                    ).status_code,
                    404,
                )
            followup = self.api.post(
                f"/v1/reports/{ids[0]}/ask",
                headers=headers,
                json={"question": "Traffic?"},
            ).json()
            comparison = self.api.post(
                "/v1/shift-comparisons",
                headers=headers,
                json={
                    "first_report_id": ids[0],
                    "second_report_id": ids[1],
                    "question": "Compare transit",
                },
            ).json()
            for result in (followup, comparison):
                self.assertTrue(result["answer"])
                self.assertEqual(result["planner"], {"source": "fallback"})
            self.assertEqual(adapters.call_count, 2)
            model.assert_not_called()
        no_ocr = self.api.post(
            "/v1/uploads",
            headers=headers,
            json={"content_type": "image/png", "consent": True, "size_bytes": 10},
        )
        self.assertEqual(no_ocr.status_code, 503)

    def test_city_address_search_requires_identity_and_returns_distinct_nyc_points(self):
        endpoint = "/v1/location-search"
        params = {"q": "120 Broadway"}
        self.assertEqual(self.api.get(endpoint, params=params).status_code, 401)
        token = self.api.post("/v1/demo-session").json()["access_token"]
        headers = {"Authorization": "Bearer " + token}
        point = {
            "geometry": {"type": "Point", "coordinates": [-74.010542, 40.708233]},
            "properties": {"label": "120 Broadway", "borough": "Manhattan"},
        }
        non_city = {**point, "properties": {"label": "Out of city", "borough": "Jersey City"}}
        with patch("backend.geocode.get_json", return_value=({"features": [point, point, non_city]}, "now")) as lookup:
            result = self.api.get(endpoint, params=params, headers=headers)
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json(), {"results": [{
                "label": "120 Broadway", "borough": "Manhattan", "latitude": 40.708233, "longitude": -74.010542,
            }]})
            self.assertEqual(lookup.call_args.args[1], {"text": "120 Broadway", "size": 8})
        with patch("backend.geocode.get_json", side_effect=TimeoutError):
            self.assertEqual(self.api.get(endpoint, params=params, headers=headers).status_code, 503)

    def test_refuses_remote_peers_hosts_origins_and_forwarding(self):
        with TestClient(
            self.app, base_url="http://localhost", client=("198.51.100.10", 3500)
        ) as remote:
            self.assertEqual(remote.post("/v1/demo-session").status_code, 403)
        for headers in (
            {"Host": "other.example"},
            {"Origin": "https://other.example"},
            {"X-Forwarded-For": "127.0.0.1"},
            {"Origin": "null"},
        ):
            self.assertEqual(
                self.api.post("/v1/demo-session", headers=headers).status_code, 403
            )
        origin = "http://localhost:8081"
        preflight = self.api.options(
            "/v1/recommendation-jobs",
            headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
        )
        self.assertEqual(preflight.headers["access-control-allow-origin"], origin)

    def test_ecs_guard_and_explicit_profile(self):
        with (
            patch.dict(os.environ, {"AWS_EXECUTION_ENV": "AWS_ECS_FARGATE"}),
            self.assertRaises(RuntimeError),
        ):
            create_app(local_public=True, db_path=self.path)
        with patch.dict(os.environ, {"SCOUT_LOCAL_BEDROCK_PROFILE": "operator-choice"}):
            enabled = create_app(
                local_public=True, db_path=self.path, start_worker=False
            )
            self.assertEqual(
                enabled.state.worker.planner_options,
                {"use_model": True, "profile_name": "operator-choice"},
            )
            with (
                patch.dict(os.environ, {"BEDROCK_MODEL_ID": ""}),
                self.assertRaises(RuntimeError),
            ):
                create_app(local_public=True, db_path=self.path)
        with patch.dict(os.environ, {"SCOUT_LOCAL_BEDROCK_PROFILE": "irrelevant"}):
            fixture = create_app(mode="fixture", db_path=self.path, start_worker=False)
            with TestClient(fixture) as client:
                self.assertEqual(
                    client.get("/health").json(), {"status": "ok", "mode": "fixture"}
                )
