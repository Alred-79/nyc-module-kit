import json
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

from intelligence.vision import PHOTO_PROMPT, analyze_photo


class Vision(unittest.TestCase):
    def setUp(self):
        self.image = b"\x89PNG\r\n\x1a\nfixture"
        self.gps = {"lat": 40.74, "lng": -73.99}
        self.instruction = {"street_name": "E 23rd Street", "direction_icon": "right"}
        self.reply = json.dumps({
            "street_signs": ["E 23RD St."],
            "landmarks": [],
            "businesses": [],
            "image_quality": "clear",
        })
        self.call_model = Mock(return_value=self.reply)
        imports = patch.dict(sys.modules, {"PIL": None, "boto3": None})
        imports.start()
        self.addCleanup(imports.stop)
        environment = patch.dict("os.environ", {}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def test_uses_injected_model_without_pillow_boto3_or_credentials(self):
        result = analyze_photo(self.image, self.gps, self.instruction, self.call_model)
        self.call_model.assert_called_once_with(self.image, "png", PHOTO_PROMPT)
        self.assertEqual(result["status"], "supported")
        self.assertEqual(result["direction_icon"], "right")

    def test_bad_or_missing_reply_falls_back(self):
        for reply in (None, "", "not JSON", "{}"):
            with self.subTest(reply=reply):
                self.call_model.return_value = reply
                result = analyze_photo(self.image, self.gps, self.instruction, self.call_model)
                self.assertIs(result["fallback"], True)
                self.assertEqual(result["explanation"], "I can't confirm this from the photo. Follow the map.")
                self.assertIsNone(result["direction_icon"])

    def test_missing_or_invalid_gps_skips_model(self):
        for gps in (None, {}, {"lat": 40.74}, {"lat": 91, "lng": 0}):
            with self.subTest(gps=gps):
                result = analyze_photo(self.image, gps, self.instruction, self.call_model)
                self.assertIs(result["fallback"], True)
        self.call_model.assert_not_called()

    def test_unrecognized_image_skips_model(self):
        result = analyze_photo(b"", self.gps, self.instruction, self.call_model)
        self.assertIs(result["fallback"], True)
        self.call_model.assert_not_called()

    def test_large_image_is_resized_before_inference(self):
        image = MagicMock()
        image.size = (2048, 1536)
        image.save.side_effect = lambda output, format: output.write(b"resized PNG")
        open_image = MagicMock()
        open_image.return_value.__enter__.return_value = image
        pillow = SimpleNamespace(Image=SimpleNamespace(open=open_image))
        with patch.dict(sys.modules, {"PIL": pillow}):
            result = analyze_photo(self.image, self.gps, self.instruction, self.call_model)

        image.thumbnail.assert_called_once_with((1024, 1024))
        self.call_model.assert_called_once_with(b"resized PNG", "png", PHOTO_PROMPT)
        self.assertEqual(result["status"], "supported")
