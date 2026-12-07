"""Dependency-free tests for the Google Routes and Places clients, using a fake HTTP layer."""
import unittest

from navigation import places, routing

O, D = (40.7411, -73.9897), (40.7359, -73.9911)
S1, S2 = (40.7390, -73.9890), (40.7380, -73.9920)


class FakeHttp:
    def __init__(self, *responses):
        self.responses, self.calls = list(responses), []

    def post_json(self, url, body, headers=None):
        self.calls.append((url, body, headers))
        return self.responses.pop(0)


ROUTE_RESPONSE = {"routes": [{
    "duration": "512s", "distanceMeters": 640, "polyline": {"encodedPolyline": "abc"},
    "legs": [{"steps": [
        {"navigationInstruction": {"instructions": "Head south on Broadway"}, "distanceMeters": 400,
         "startLocation": {"latLng": {"latitude": 40.7411, "longitude": -73.9897}},
         "endLocation": {"latLng": {"latitude": 40.738, "longitude": -73.990}}},
        {"navigationInstruction": {}, "distanceMeters": 5},
        {"navigationInstruction": {"instructions": "Turn left onto E 14th St\nDestination will be on the right"},
         "distanceMeters": 240},  # Google puts line breaks inside some instructions
    ]}],
}]}


class Routes(unittest.TestCase):
    def test_parse_duration(self):
        self.assertEqual(routing.parse_duration("165s"), 165)
        self.assertEqual(routing.parse_duration("3.5s"), 4)
        self.assertIsNone(routing.parse_duration(None))

    def test_walk_request_has_no_routing_preference(self):
        body = routing.route_request(O, D, [S1])
        self.assertEqual(body["travelMode"], "WALK")
        self.assertNotIn("routingPreference", body)
        self.assertEqual(body["intermediates"][0]["location"]["latLng"]["latitude"], S1[0])

    def test_compute_route_parses_and_keeps_destination(self):
        http = FakeHttp(ROUTE_RESPONSE)
        r = routing.compute_route(O, D, [S1], http=http, key="k")
        self.assertEqual((r["duration_seconds"], r["distance_meters"], r["polyline"]), (512, 640, "abc"))
        self.assertEqual(r["steps"], ["Head south on Broadway",
                                      "Turn left onto E 14th St Destination will be on the right"])
        self.assertEqual(r["destination"], {"lat": D[0], "lng": D[1]})
        self.assertEqual(r["stops"], [{"lat": S1[0], "lng": S1[1]}])
        url, _, headers = http.calls[0]
        self.assertEqual(url, routing.ROUTES_URL)
        self.assertIn("routes.polyline.encodedPolyline", headers["X-Goog-FieldMask"])

    def test_no_route_raises(self):
        with self.assertRaises(routing.RoutingError):
            routing.compute_route(O, D, http=FakeHttp({}), key="k")

    def test_too_many_stops(self):
        with self.assertRaises(routing.RoutingError):
            routing.route_request(O, D, [S1] * 26)

    def test_walking_legs_two_small_matrices(self):
        first = [  # origin -> [S1, S2, D]; elements may arrive in any order
            {"originIndex": 0, "destinationIndex": 2, "condition": "ROUTE_EXISTS", "duration": "500s"},
            {"originIndex": 0, "destinationIndex": 0, "condition": "ROUTE_EXISTS", "duration": "200s"},
            {"originIndex": 0, "destinationIndex": 1, "condition": "ROUTE_NOT_FOUND"},
        ]
        second = [  # [S1, S2] -> D
            {"destinationIndex": 0, "originIndex": 1, "condition": "ROUTE_EXISTS", "duration": "150s"},
            {"originIndex": 0, "destinationIndex": 0, "condition": "ROUTE_EXISTS", "duration": "390s",
             "status": {}},
        ]
        http = FakeHttp(first, second)
        direct, legs = routing.walking_legs(O, D, [S1, S2], http=http, key="k")
        self.assertEqual(direct, 500)
        self.assertEqual(legs, [(200, 390), (None, 150)])
        self.assertEqual(len(http.calls[0][1]["destinations"]), 3)
        self.assertEqual(len(http.calls[1][1]["origins"]), 2)

    def test_matrix_error_status_dropped(self):
        http = FakeHttp([{"originIndex": 0, "destinationIndex": 0, "condition": "ROUTE_EXISTS",
                          "duration": "9s", "status": {"code": 5}}])
        self.assertEqual(routing.walking_legs(O, D, [], http=http, key="k"), (None, []))

    def test_missing_key(self):
        import os
        saved = os.environ.pop("GOOGLE_MAPS_API_KEY", None)
        try:
            with self.assertRaises(routing.RoutingError):
                routing.api_key()
        finally:
            if saved is not None:
                os.environ["GOOGLE_MAPS_API_KEY"] = saved


class Errors(unittest.TestCase):
    def test_google_error_names_the_service(self):
        from navigation.http import summarize_error
        body = ('{"error": {"code": 403, "message": "Permission denied on the service.", '
                '"status": "PERMISSION_DENIED", "details": [{"reason": "ACCESS_DENIED", '
                '"metadata": {"service": "places.googleapis.com", "consumer": "projects/1"}}]}}')
        out = summarize_error(body)
        self.assertIn("PERMISSION_DENIED", out)
        self.assertIn("service=places.googleapis.com", out)

    def test_plain_text_error(self):
        from navigation.http import summarize_error
        self.assertEqual(summarize_error("Service  down\n"), "Service down")

    def test_timeout_mid_reply_becomes_http_error(self):
        # Seen live: NYC Open Data stopped sending mid-reply, and socket.timeout escaped every handler.
        import socket
        from unittest import mock
        from navigation.http import Http, HttpError

        class Stalls:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                raise socket.timeout("The read operation timed out")

        for failure in (Stalls(), ConnectionResetError(54, "reset")):
            with self.subTest(failure):
                opened = mock.Mock(side_effect=failure) if isinstance(failure, Exception) else mock.Mock(return_value=failure)
                with mock.patch("urllib.request.urlopen", opened), self.assertRaises(HttpError) as caught:
                    Http(retry=False).get_json("https://example.test/x", {"token": "secret"})
                self.assertEqual(caught.exception.status, 0)
                self.assertNotIn("secret", str(caught.exception))


class Places(unittest.TestCase):
    def test_request_along_route(self):
        body = places.search_request("thai restaurant", encoded_polyline="xyz")
        self.assertEqual(body["searchAlongRouteParameters"]["polyline"]["encodedPolyline"], "xyz")
        self.assertEqual(body["pageSize"], 20)
        self.assertNotIn("maxResultCount", body)

    def test_request_near_point(self):
        body = places.search_request("cafe", center=O, radius_m=300)
        self.assertEqual(body["locationBias"]["circle"]["radius"], 300.0)

    def test_parse_drops_closed_and_unlocated(self):
        resp = {"places": [
            {"id": "p1", "displayName": {"text": "Lucky Thai"}, "location": {"latitude": 1.0, "longitude": 2.0},
             "rating": 4.6, "userRatingCount": 210, "businessStatus": "OPERATIONAL",
             "currentOpeningHours": {"openNow": True}},
            {"id": "p2", "displayName": {"text": "Gone"}, "location": {"latitude": 1, "longitude": 2},
             "businessStatus": "CLOSED_PERMANENTLY"},
            {"id": "p3", "displayName": {"text": "Nowhere"}},
        ]}
        [p] = places.parse_places(resp)
        self.assertEqual((p["place_id"], p["name"], p["rating"], p["open_now"]), ("p1", "Lucky Thai", 4.6, True))
        self.assertEqual(p["source"], "google-places")

    def test_search_sends_field_mask(self):
        http = FakeHttp({"places": []})
        self.assertEqual(places.search("cafe", "xyz", http=http, key="k"), [])
        self.assertIn("places.id", http.calls[0][2]["X-Goog-FieldMask"])


if __name__ == "__main__":
    unittest.main()
