import unittest

from src.video_sources import build_road_source, parse_source_value


class VideoSourceTests(unittest.TestCase):
    def test_parse_source_value_converts_numeric_strings(self):
        self.assertEqual(parse_source_value("0"), 0)
        self.assertEqual(parse_source_value("8080"), 8080)
        self.assertEqual(parse_source_value("http://192.168.1.20:8080/video"), "http://192.168.1.20:8080/video")

    def test_build_road_source_supports_phone_stream_options(self):
        road_source = build_road_source(
            {
                "road_id": 1,
                "label": "Road 1",
                "source": {
                    "url": "http://192.168.1.20:8080/video",
                    "buffer_size": 1,
                    "warmup_frames": 2,
                    "rotate": "90",
                    "flip_horizontal": True,
                    "backend": "ffmpeg",
                },
            }
        )

        self.assertEqual(road_source.road_id, 1)
        self.assertEqual(road_source.label, "Road 1")
        self.assertEqual(road_source.source, "http://192.168.1.20:8080/video")
        self.assertFalse(road_source.is_mock)
        self.assertEqual(road_source.buffer_size, 1)
        self.assertEqual(road_source.warmup_frames, 2)
        self.assertEqual(road_source.rotate, "90")
        self.assertTrue(road_source.flip_horizontal)
        self.assertEqual(road_source.backend, "FFMPEG")

    def test_build_road_source_keeps_mock_compatibility(self):
        road_source = build_road_source(
            {
                "road_id": 2,
                "label": "Road 2",
                "source": "mock",
            }
        )

        self.assertTrue(road_source.is_mock)
        self.assertEqual(road_source.source, "mock")


if __name__ == "__main__":
    unittest.main()
