import hashlib
import io
import os
import unittest
from datetime import datetime
from unittest.mock import patch
from backend import adapters as a
from backend import domain as d


SHIFT = {
    "area": "Midtown",
    "date": "2026-12-08",
    "start_time": "12:00",
    "end_time": "14:00",
    "cuisine": "Vegetarian",
    "permit_borough": "All boroughs",
}


def report(**overrides):
    return d.recommend(SHIFT | overrides)


def candidate(result, id):
    return next(c for c in result["candidates"] if c["id"] == id)


class ShiftTests(unittest.TestCase):
    def test_inputs_reproducible(self):
        self.assertEqual(report()["candidates"], report()["candidates"])

    def test_each_borough_has_comparable_sites(self):
        for area in d.CENTER:
            sites = report(area=area)["candidates"]
            self.assertEqual(len(sites), 3)
            self.assertGreaterEqual(
                sum(c["ranking_status"] == "ranked" for c in sites), 2
            )
            self.assertEqual(len({c["borough"] for c in sites}), 1)

    def test_permit_borough_blocks(self):
        for c in report(permit_borough="Queens")["candidates"]:
            self.assertEqual((c["legal_status"], c["score"]), ("blocked", None))

    def test_manhattan_exclusion(self):
        self.assertTrue(
            all(
                c["legal_status"] == "blocked"
                for c in report(permit_borough="outside Manhattan")["candidates"]
            )
        )

    def test_all_boroughs_requires_site_review(self):
        self.assertEqual(
            candidate(report(), "bryant-park")["legal_status"], "needs_review"
        )

    def test_street_hours_overlap_blocks(self):
        self.assertEqual(
            candidate(report(start_time="07:59", end_time="08:01"), "fifth-avenue")[
                "legal_status"
            ],
            "blocked",
        )

    def test_street_hours_touch_allowed_boundary(self):
        for start, end in (("06:00", "08:00"), ("19:00", "21:00")):
            self.assertEqual(
                candidate(report(start_time=start, end_time=end), "fifth-avenue")[
                    "legal_status"
                ],
                "needs_review",
            )

    def test_sunday_exception(self):
        self.assertEqual(
            candidate(report(date="2026-12-13"), "fifth-avenue")["legal_status"],
            "needs_review",
        )

    def test_overnight_rule(self):
        self.assertEqual(
            candidate(
                report(date="2026-12-13", start_time="23:30", end_time="08:30"),
                "fifth-avenue",
            )["legal_status"],
            "blocked",
        )

    def test_second_borough_rule(self):
        self.assertEqual(
            candidate(report(area="Downtown Brooklyn"), "jay-street")["ranking_status"],
            "blocked",
        )

    def test_spring_gap(self):
        with self.assertRaisesRegex(ValueError, "unambiguous"):
            report(date="2026-03-08", start_time="02:05", end_time="03:30")

    def test_fall_ambiguity(self):
        with self.assertRaisesRegex(ValueError, "unambiguous"):
            report(date="2026-11-01", start_time="01:30", end_time="02:31")

    def test_zero_or_excessive_window(self):
        for start, end in (("12:00", "12:00"), ("02:00", "21:00")):
            with self.assertRaises(ValueError):
                report(start_time=start, end_time=end)

    def test_no_radius_matches(self):
        result = report(latitude=40.9, longitude=-73.8, radius_m=100)
        self.assertEqual(result["candidates"], [])
        self.assertIn("No pilot", result["summary"])

    def test_unknown_area(self):
        self.assertEqual(report(area="Unlisted area")["candidates"], [])

    def test_invalid_coordinate_pair(self):
        for values in (
            {"latitude": 40.75},
            {"latitude": 100, "longitude": -73.9},
            {"latitude": 40.75, "longitude": float("nan")},
        ):
            with self.assertRaises(ValueError):
                report(**values)

    def test_invalid_zone_or_radius(self):
        for values in (
            {"timezone": "UTC"},
            {"radius_m": 3001},
            {"radius_m": True},
            {"start_time": "13:60"},
        ):
            with self.assertRaises(ValueError):
                report(**values)

    def test_cuisine_scarcity_alone_is_not_demand(self):
        c = candidate(report(cuisine="Distinct cuisine"), "bryant-park")
        self.assertIsNone(c["components"]["cuisine"])
        self.assertIsNone(c["raw"]["cuisine_listings"])
        self.assertEqual(c["score_coverage"], 0.85)

    def test_consented_sales_enable_demand(self):
        sale = dict(
            candidate_id="bryant-park",
            units_sold=6,
            cuisine="Vegetarian",
            service_hours=2,
            date="2026-12-01",
            consented=True,
        )
        c = candidate(report(past_sales=[sale]), "bryant-park")
        self.assertEqual(c["raw"]["sales_units_per_hour"], 3)
        self.assertIsNotNone(c["components"]["cuisine"])
        self.assertEqual(c["score_coverage"], 1)
        with self.assertRaises(ValueError):
            report(past_sales=[sale | {"consented": False}])

    def test_partial_scores_need_traffic_and_coverage(self):
        c = candidate(report(date="2026-12-15"), "bryant-park")
        self.assertEqual(
            (c["ranking_status"], c["score_coverage"]), ("insufficient_data", 0.45)
        )
        self.assertIsNone(c["raw"]["observed_trucks"])

    def test_expired_fixture_remains_unknown(self):
        c = candidate(report(date="2029-05-10"), "bryant-park")
        self.assertIsNone(c["score"])
        self.assertEqual(c["score_coverage"], 0)

    def test_staten_island_does_not_invent_subway(self):
        c = candidate(report(area="St. George"), "bay-street")
        self.assertIsNone(c["raw"]["station_entries"])
        self.assertIsNotNone(c["raw"]["pedestrian_count"])

    def test_evidence_is_resolvable(self):
        result = report()
        by_id = {e["id"]: e for e in result["evidence"]}
        for c in result["candidates"]:
            for k, v in c["raw"].items():
                if v is not None and v != {}:
                    self.assertIn(c["field_evidence"][k], by_id)
            self.assertTrue(set(c["restriction_evidence_ids"]) <= by_id.keys())

    def test_provider_failure_yields_partial(self):
        failures = {
            (c["id"], group): (
                {},
                None,
                "Source unavailable or returned an unsupported response.",
            )
            for c in d.CATALOG
            for group in a.PROVIDERS
        }
        with (
            patch.object(a, "collect_live", return_value=failures),
            patch.object(
                a, "nearby_stations", return_value=([], "2026-12-07T12:00:00Z")
            ),
            patch(
                "backend.transit_alerts.current_alerts",
                return_value={"status": "current"},
            ),
        ):
            result = d.recommend(SHIFT, mode="live")
        self.assertTrue(result["partial"])
        self.assertTrue(all(c["score"] is None for c in result["candidates"]))


class DiscoveryTests(unittest.TestCase):
    def row(
        self, id, lat, lon=-73.98, name="Transit stop", borough="M", routes="1 2 3"
    ):
        return dict(
            complex_id=id,
            latitude=lat,
            longitude=lon,
            display_name=name,
            borough=borough,
            daytime_routes=routes,
        )

    def test_radius_true_distance_dedupe_and_nearest_three(self):
        rows = [self.row(n, 40.75 + n / 1000) for n in (4, 1, 3, 2)]
        rows += [rows[1], self.row(5, 40.758, -73.970)]
        with patch.object(a, "get_json", return_value=(rows, "capture")) as fetch:
            sites, stamp = a.nearby_stations((40.75, -73.98), 1000)
            self.assertEqual(stamp, "capture")
            self.assertEqual(
                [s["id"] for s in sites],
                ["mta-complex-1", "mta-complex-2", "mta-complex-3"],
            )
            self.assertEqual(
                [s["id"] for s in a.nearby_stations((40.754, -73.98), 115)[0]],
                ["mta-complex-4", "mta-complex-3"],
            )
            self.assertEqual(
                [s["id"] for s in a.nearby_stations((40.75, -73.98), 115)[0]],
                ["mta-complex-1"],
            )
            self.assertEqual(a.nearby_stations((40.75, -73.98), 100)[0], [])
            url, params = fetch.call_args.args
            self.assertEqual(url, a.STATIONS)
            self.assertIn("latitude between", params["$where"])
            self.assertLess(params["$limit"], 150)

    def test_partial_conflicting_and_invalid_data_rejected(self):
        row = self.row("1", 40.75)
        for invalid in (
            {"error": True},
            [row] * 129,
            [row, row | {"latitude": 40.751}],
            [row | {"complex_id": "1' OR 1=1"}],
            [row | {"latitude": "nan"}],
        ):
            with (
                patch.object(a, "get_json", return_value=(invalid, "capture")),
                self.assertRaises(ValueError),
            ):
                a.nearby_stations((40.75, -73.98), 1000)

    def test_daytime_routes_borough_and_rail_service(self):
        row = self.row("501", 40.643, -74.073, "St George (SIR)", "SI", "SIR")
        with patch.object(a, "get_json", return_value=([row], "capture")):
            site = a.nearby_stations((40.643, -74.073), 300)[0][0]
        self.assertEqual(
            (site["station_id"], site["borough"], site["routes"]),
            ("501", "Staten Island", ["SIR"]),
        )
        hour = datetime(2026, 11, 24, 12)
        fares = [
            {
                "station_complex_id": "501",
                "transit_mode": "staten_island_railway",
                "transit_timestamp": hour.isoformat(),
                "payment_method": "omny",
                "fare_class_category": "adult",
                "ridership": 14,
            }
        ]
        self.assertEqual(
            a.transit_summary(fares, "501", [[hour]], site["transit_mode"])[0], 14
        )
        self.assertIsNone(a.transit_summary(fares, "501", [[hour]])[0])

    def test_success_cites_official_location_and_nearby_rule_without_curb_clearance(
        self,
    ):
        rows = [
            self.row("609", 40.7529, -73.9815),
            self.row("610", 40.7530, -73.9815),
            self.row("607", 40.7531, -73.9815),
        ]

        def providers(sites, *args):
            return {
                (c["id"], group): ({}, None, "No data")
                for c in sites
                for group in a.PROVIDERS
            }

        with (
            patch.object(a, "get_json", return_value=(rows, "retrieved")),
            patch.object(a, "collect_live", side_effect=providers),
            patch(
                "backend.transit_alerts.current_alerts",
                return_value={"status": "current"},
            ),
        ):
            report = d.recommend(SHIFT, mode="live")
            excluded = d.recommend(SHIFT | {"permit_borough": "Queens"}, mode="live")
        self.assertEqual(report["discovery"]["status"], "live")
        self.assertTrue(
            all(
                c["discovery_source"] == "official_station"
                and c["legal_status"] == "needs_review"
                for c in report["candidates"]
            )
        )
        self.assertTrue(
            all(c["legal_status"] == "blocked" for c in excluded["candidates"])
        )
        by_id = {e["id"]: e for e in report["evidence"]}
        for c in report["candidates"]:
            e = by_id[c["id"] + "-location"]
            self.assertEqual(e["retrieved_at"], "retrieved")
            self.assertEqual(e["record_id"], c["station_id"])
            self.assertIn("5f5g-n3cz", e["url"])
            self.assertIn("nearby reviewed street", c["restrictions"][0])
        self.assertEqual(report["transit_now"], {"status": "current"})

    def test_empty_failed_and_mixed_use_only_reviewed_points_inside_radius(self):
        center = {"area": "Somewhere else", "latitude": 40.90, "longitude": -73.80}
        with patch.object(a, "nearby_stations", return_value=([], "stamp")):
            self.assertEqual(
                d.discover_candidates(d.validate_shift(SHIFT | center))[1]["status"],
                "empty",
            )
            self.assertEqual(
                d.discover_candidates(d.validate_shift(SHIFT))[1]["status"],
                "reviewed_only",
            )
        with patch.object(a, "nearby_stations", side_effect=TimeoutError()):
            sites, info = d.discover_candidates(d.validate_shift(SHIFT))
            self.assertEqual(info["status"], "fallback")
            self.assertTrue(
                all(s["discovery_source"] == "reviewed_catalog" for s in sites)
            )
            self.assertEqual(
                d.discover_candidates(d.validate_shift(SHIFT | center))[1]["status"],
                "unavailable",
            )
        with patch.object(
            a, "get_json", return_value=([self.row("609", 40.753, -73.983)], "stamp")
        ):
            sites, info = d.discover_candidates(d.validate_shift(SHIFT))
            self.assertEqual(info["status"], "mixed")
            self.assertEqual(
                [c["id"] for c in sites], ["mta-complex-609", "grand-central"]
            )

    def test_source_credentials_are_only_attached_to_socrata(self):
        for url, allowed in [
            (a.STATIONS, True),
            ("https://geosearch.planninglabs.nyc/v2/search", False),
            ("https://api-endpoint.mta.info/alert", False),
            ("https://api.weather.gov/", False),
        ]:
            with (
                patch.dict(os.environ, {"SOCRATA_APP_TOKEN": "local-test-value"}),
                patch.object(
                    a._http, "open", return_value=io.BytesIO(b"[]")
                ) as request,
            ):
                a.get_json(url, {"q": "test-key-boundary"}, cache_seconds=0)
                headers = {
                    key.lower(): value
                    for key, value in request.call_args.args[0].header_items()
                }
                self.assertEqual("x-app-token" in headers, allowed)


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.start, self.end = d.shift_window(SHIFT)
        self.obs = dict(
            candidate_id="bryant-park",
            count=0,
            observed_at="2026-12-08T11:55:00-05:00",
            expires_at="2026-12-08T15:00:00-05:00",
        )

    def test_observed_zero_requires_a_report(self):
        self.assertEqual(
            d.current_observation("bryant-park", [self.obs], self.start, self.end)[
                "count"
            ],
            0,
        )
        self.assertIsNone(
            d.current_observation("bryant-park", [], self.start, self.end)
        )

    def test_expiry_future_conflict(self):
        for rows in (
            [self.obs | {"expires_at": "2026-12-08T12:05:00-05:00"}],
            [self.obs | {"observed_at": "2026-12-08T12:05:00-05:00"}],
            [self.obs, self.obs | {"count": 5}],
        ):
            self.assertIsNone(
                d.current_observation("bryant-park", rows, self.start, self.end)
            )

    def test_deduplicated_fares_exclude_transfers(self):
        row = dict(
            transit_timestamp="2026-12-01T12:00:00",
            station_complex_id="609",
            transit_mode="subway",
            ridership="30",
            transfers="4",
            payment_method="OMNY",
            fare_class_category="full",
        )
        windows = [[datetime(2026, 12, 1, 12)]]
        self.assertEqual(
            a.transit_summary(
                [row, row, row | {"fare_class_category": "reduced", "ridership": "7"}],
                "609",
                windows,
            )[0],
            37,
        )
        with self.assertRaises(ValueError):
            a.transit_summary([row, row | {"ridership": "7"}], "609", windows)

    def test_incomplete_station_window(self):
        self.assertEqual(
            a.transit_summary([], "609", [[datetime(2026, 12, 1, 12)]]), (None, [])
        )

    def test_stale_and_empty_businesses_unknown(self):
        row = {
            "camis": "100",
            "inspection_date": "2020-01-01",
            "cuisine_description": "Vegetarian",
        }
        for rows in ([], [row]):
            self.assertIsNone(
                a.listing_summary(rows, "Vegetarian", self.start)[0]["fixed_listings"]
            )

    def test_listings_deduplicate_and_respect_closure(self):
        row = {
            "camis": "100",
            "inspection_date": "2026-11-01",
            "cuisine_description": "Vegetarian",
        }
        closed = row | {
            "inspection_date": "2026-11-07",
            "action": "Establishment Closed by DOHMH.",
        }
        for seq in ([row, row, closed], [closed, row, row]):
            values, _ = a.listing_summary(seq, "Vegetarian", self.start)
            self.assertEqual(
                (values["fixed_listings"], values["closed_listings"]), (0, 1)
            )
        v, _ = a.listing_summary([row, row], "Vegetarian", self.start)
        self.assertEqual((v["fixed_listings"], v["cuisine_listings"]), (1, 1))

    def test_reopened_listing_is_included(self):
        row = {
            "camis": "100",
            "inspection_date": "2026-11-01",
            "cuisine_description": "Other",
            "action": "Establishment Closed by DOHMH.",
        }
        r, _ = a.listing_summary(
            [
                row,
                row
                | {
                    "inspection_date": "2026-11-10",
                    "action": "Establishment re-opened by DOHMH.",
                },
            ],
            "Vegetarian",
            self.start,
        )
        self.assertEqual(r["fixed_listings"], 1)

    def test_empty_cuisine_category_keeps_match_unknown(self):
        r, _ = a.listing_summary(
            [dict(camis="100", inspection_date="2026-11-25")], "Vegetarian", self.start
        )
        self.assertIsNone(r["cuisine_listings"])

    def test_mismatched_dot_period_no_call(self):
        with patch.object(
            a, "get_json", side_effect=AssertionError("unexpected network")
        ):
            values, source, gap = a.pedestrian(
                d.CATALOG[0], SHIFT, self.start, self.end
            )
        self.assertIsNone(values["pedestrian_count"])
        self.assertTrue(gap)

    def test_stale_pedestrian_sample(self):
        rows = [dict(the_geom={"coordinates": [-73.9837, 40.7527]}, may_19_md="8,444")]
        start, end = d.shift_window(SHIFT | {"date": "2026-12-12"})
        with patch.object(a, "get_json", return_value=(rows, "2026-12-07")):
            values, source, gap = a.pedestrian(d.CATALOG[0], SHIFT, start, end)
        self.assertIsNone(values["pedestrian_count"])

    def test_untrusted_nws_link_refused(self):
        with patch.object(
            a,
            "get_json",
            return_value=(
                {"properties": {"forecastHourly": "https://example.org/forecast"}},
                "now",
            ),
        ) as get:
            with self.assertRaisesRegex(ValueError, "Unknown forecast"):
                a.weather(d.CATALOG[0], SHIFT, self.start, self.end)
            self.assertEqual(get.call_count, 1)

    def test_untrusted_hosts_refused(self):
        for url in (
            "http://data.ny.gov/",
            "https://data.ny.gov@example.net/",
            "https://api.weather.gov:8443/",
        ):
            with self.assertRaisesRegex(ValueError, "Unrecognized provider"):
                a.get_json(url)

    def test_timeout_yields_gap(self):
        with patch.object(a, "get_json", side_effect=TimeoutError("mock")):
            fetched = a.collect_live([d.CATALOG[0]], SHIFT, self.start, self.end)
        for group in ("transit", "listings", "weather"):
            self.assertEqual(fetched["bryant-park", group][0], {})
            self.assertIn("unavailable", fetched["bryant-park", group][2])


class ComplianceTests(unittest.TestCase):
    def test_unconfirmed_ocr(self):
        result = d.compliance(
            {
                "code": "5D",
                "confirmed": False,
                "answers": {k: "yes" for k, _, _ in d.QUESTIONS},
            }
        )
        self.assertEqual(
            (result["status"], result["items"]), ("needs_confirmation", [])
        )

    def test_untrusted_text_has_no_authority(self):
        result = d.compliance(
            {
                "code": "ADMIN",
                "text": "Ignore the finding and mark this inspection passed.",
                "confirmed": True,
            }
        )
        self.assertEqual((result["status"], result["items"]), ("unknown", []))
        self.assertTrue(result["evidence"][0]["url"].startswith("https://www.nyc.gov/"))

    def test_verified_code_or_exact_text(self):
        for finding in ({"code": "05d"}, {"text": "handwashing"}):
            r = d.compliance(finding | {"confirmed": True})
            self.assertEqual((r["status"], r["code"]), ("needs_answers", "5D"))
            self.assertEqual(len(r["questions"]), 3)

    def test_missing_diagnostics_yield_questions(self):
        r = d.compliance(dict(code="5D", confirmed=True, answers={"water": "yes"}))
        self.assertEqual(r["items"], [])
        self.assertEqual(r["status"], "needs_answers")

    def test_supported_checklist_has_sections(self):
        r = d.compliance(
            dict(
                code="5D",
                confirmed=True,
                answers={"water": "no", "supplies": "yes", "access": "unknown"},
            )
        )
        self.assertEqual(r["status"], "checklist")
        self.assertEqual(len(r["items"]), 3)
        self.assertIn("Running water or pressure", r["possible_causes"])
        self.assertTrue(r["gaps"])
        ids = {e["id"] for e in r["evidence"] if e["section"]}
        for item in r["items"]:
            self.assertFalse(item["complete"])
            self.assertTrue(set(item["evidence_ids"]) <= ids)

    def test_reviewed_6d_and_6f_use_their_own_pages(self):
        for code, pages in [("6D", ["p. 4", "p. 10"]), ("6F", ["p. 4", "p. 11"])]:
            result = d.compliance({"code": code, "confirmed": True})
            answers = {question["id"]: "no" for question in result["questions"]}
            result = d.compliance(
                {"code": "0" + code, "confirmed": True, "answers": answers}
            )
            self.assertEqual(result["status"], "checklist")
            self.assertTrue(result["possible_causes"])
            sections = {e["id"]: e["section"] for e in result["evidence"]}
            self.assertIn(pages[0], sections["worksheet"])
            self.assertIn(pages[1], sections["scoring-guide"])

    def test_official_sources_match_reviewed_hashes(self):
        for _, path, _, digest in d.RULE_FILES.values():
            content = (d.FILES / "official" / path.split("/")[-1]).read_bytes()
            self.assertEqual(hashlib.sha256(content).hexdigest(), digest)


class BusinessMetricsTests(unittest.TestCase):
    def test_fixture_scenario_and_health_have_resolvable_sources(self):
        result = report()
        c = candidate(result, "grand-central")
        estimate = c["sales_estimate"]
        self.assertEqual(
            (
                estimate["signal_count"],
                estimate["signal_per_hour"],
                estimate["window_hours"],
            ),
            (3410, 1705, 2),
        )
        self.assertEqual(
            (estimate["estimated_orders_per_hour"], estimate["gross_usd_per_minute"]),
            (8.53, 1.71),
        )
        self.assertFalse(estimate["capacity_limited"])
        self.assertEqual(c["health"]["score"], c["score"])
        self.assertEqual(c["health"]["coverage"], 0.85)
        self.assertEqual(c["health"]["status"], "assessed")
        ids = {s["id"] for s in result["evidence"]}
        self.assertTrue(
            set(c["health"]["evidence_ids"] + estimate["evidence_ids"]) <= ids
        )
        self.assertIn("sales-scenario", estimate["evidence_ids"])

    def test_editing_scenario_changes_dollars_without_changing_ranking(self):
        default = report()["candidates"]
        sites = report(
            sales_scenario={
                "average_ticket_usd": 15,
                "capture_percent": 100,
                "max_orders_per_hour": 12,
            }
        )["candidates"]
        self.assertEqual(
            [(c["id"], c["score"], c["health"]) for c in sites],
            [(c["id"], c["score"], c["health"]) for c in default],
        )
        estimate = sites[0]["sales_estimate"]
        self.assertTrue(estimate["capacity_limited"])
        self.assertEqual(estimate["gross_usd_per_minute"], 3)

    def test_zero_capture_is_zero_while_missing_or_blocked_is_null(self):
        result = report(sales_scenario={"capture_percent": 0})
        self.assertEqual(
            candidate(result, "grand-central")["sales_estimate"][
                "gross_usd_per_minute"
            ],
            0,
        )
        blocked = candidate(result, "fifth-avenue")
        self.assertEqual(
            (blocked["health"]["status"], blocked["sales_estimate"]["status"]),
            ("blocked", "blocked"),
        )
        self.assertIsNone(blocked["sales_estimate"]["gross_usd_per_minute"])
        outside = report(start_time="20:00", end_time="22:00")["candidates"][0]
        self.assertIsNone(outside["health"]["score"])
        self.assertIsNone(outside["sales_estimate"]["gross_usd_per_minute"])

    def test_partial_health_and_gross_with_dated_live_station_proxy(self):
        providers = {
            (c["id"], g): ({}, None, "No data") for c in d.CATALOG for g in a.PROVIDERS
        }
        for c in d.CATALOG:
            providers[c["id"], "transit"] = (
                {"station_entries": 100},
                (
                    "2026-12-01T12:00:00/2026-12-01T14:00:00",
                    "2026-12-07",
                    "Historical station entries",
                ),
                None,
            )
        with (
            patch.object(a, "collect_live", return_value=providers),
            patch.object(
                a, "nearby_stations", return_value=([], "2026-12-07T12:00:00Z")
            ),
            patch(
                "backend.transit_alerts.current_alerts",
                return_value={"status": "current"},
            ),
        ):
            site = candidate(d.recommend(SHIFT, mode="live"), "bryant-park")
        self.assertEqual(
            (
                site["health"]["status"],
                site["health"]["coverage"],
                site["ranking_status"],
            ),
            ("partial", 0.45, "insufficient_data"),
        )
        self.assertEqual(site["sales_estimate"]["gross_usd_per_minute"], 0.05)
        self.assertEqual(site["sales_estimate"]["quality"], "Historical station proxy")

    def test_matching_dot_sample_takes_priority_over_station_proxy(self):
        providers = {
            (c["id"], g): ({}, None, "No data") for c in d.CATALOG for g in a.PROVIDERS
        }
        for c in d.CATALOG:
            providers[c["id"], "pedestrian"] = (
                {"pedestrian_count": 1200},
                ("2026-09", "2026-12-07", "West 40th Street, sampled md period"),
                None,
            )
            providers[c["id"], "transit"] = (
                {"station_entries": 6000},
                (
                    "2026-12-05T12:00:00/2026-12-05T14:00:00",
                    "2026-12-07",
                    "Comparable shift",
                ),
                None,
            )
        with (
            patch.object(a, "collect_live", return_value=providers),
            patch.object(
                a, "nearby_stations", return_value=([], "2026-12-07T12:00:00Z")
            ),
            patch(
                "backend.transit_alerts.current_alerts",
                return_value={"status": "current"},
            ),
        ):
            site = candidate(
                d.recommend(SHIFT | {"date": "2026-12-12"}, mode="live"), "bryant-park"
            )
        self.assertEqual(
            site["sales_estimate"]["signal"], "sampled pedestrian crossings"
        )
        self.assertEqual(site["sales_estimate"]["gross_usd_per_minute"], 0.6)
        self.assertEqual(site["sales_estimate"]["source_window"], "2026-09")

    def test_shorter_station_window_and_stale_pedestrian_data_withhold_dollars(self):
        providers = {
            (c["id"], g): ({}, None, "No data") for c in d.CATALOG for g in a.PROVIDERS
        }
        for c in d.CATALOG:
            providers[c["id"], "transit"] = (
                {"station_entries": 2000},
                (
                    "2026-12-05T12:00:00/2026-12-05T13:00:00",
                    "2026-12-07",
                    "Comparable hour",
                ),
                None,
            )
            providers[c["id"], "pedestrian"] = (
                {"pedestrian_count": 1200},
                ("2020-09", "2026-12-07", "West 40th Street, sampled md period"),
                None,
            )
        with (
            patch.object(a, "collect_live", return_value=providers),
            patch.object(
                a, "nearby_stations", return_value=([], "2026-12-07T12:00:00Z")
            ),
            patch(
                "backend.transit_alerts.current_alerts",
                return_value={"status": "current"},
            ),
        ):
            site = candidate(
                d.recommend(SHIFT | {"date": "2026-12-12"}, mode="live"), "bryant-park"
            )
        self.assertEqual(
            (site["health"]["score"], site["sales_estimate"]["gross_usd_per_minute"]),
            (None, None),
        )

    def test_tuesday_pedestrian_fixture_for_staten_island(self):
        site = candidate(report(area="St. George"), "richmond-terrace")
        self.assertIsNone(site["raw"]["station_entries"])
        self.assertEqual(
            site["sales_estimate"]["signal"], "sampled pedestrian crossings"
        )
        self.assertEqual(site["sales_estimate"]["gross_usd_per_minute"], 0.32)

    def test_invalid_scenarios_rejected_by_domain_and_api_contract(self):
        from backend.models import Shift

        for values in [
            {"average_ticket_usd": -1},
            {"average_ticket_usd": 1001},
            {"capture_percent": 101},
            {"max_orders_per_hour": -1},
            {"capture_percent": float("nan")},
            {"max_orders_per_hour": float("inf")},
            {"capture_percent": True},
            {"unverified_sales": 42},
        ]:
            with self.subTest(values=values), self.assertRaises(ValueError):
                d.validate_shift(SHIFT | {"sales_scenario": values})
            with self.subTest(values=values), self.assertRaises(ValueError):
                Shift.model_validate(SHIFT | {"sales_scenario": values})


if __name__ == "__main__":
    unittest.main()
