import unittest

import numpy as np

from app import classify_hsv, create_app, detect_color, detect_presence


class ColorClassificationTests(unittest.TestCase):
    def test_classifies_basic_hue_ranges(self):
        samples = {
            "rouge": (0, 220, 200),
            "orange": (18, 220, 200),
            "jaune": (30, 220, 200),
            "vert": (60, 220, 200),
            "cyan": (90, 220, 200),
            "bleu": (115, 220, 200),
            "violet": (140, 220, 200),
            "rose": (160, 220, 200),
        }
        for expected, hsv in samples.items():
            with self.subTest(color=expected):
                self.assertEqual(classify_hsv(*hsv), expected)

    def test_classifies_neutral_and_dark_samples(self):
        self.assertEqual(classify_hsv(0, 0, 230), "blanc")
        self.assertEqual(classify_hsv(0, 0, 100), "gris")
        self.assertEqual(classify_hsv(90, 200, 20), "noir")

    def test_detects_a_colored_object_in_the_center_region(self):
        frame = np.full((480, 640, 3), 255, dtype=np.uint8)
        frame[180:300, 260:380] = (0, 0, 255)

        detection, _ = detect_color(frame)

        self.assertEqual(detection["color"], "rouge")

    def test_reference_comparison_distinguishes_empty_and_present_roi(self):
        reference = np.full((480, 640, 3), 255, dtype=np.uint8)
        empty_frame = reference.copy()
        object_frame = reference.copy()
        object_frame[180:300, 260:380] = (0, 0, 255)

        self.assertFalse(detect_presence(empty_frame, reference)[0])
        present, _, _, contour = detect_presence(object_frame, reference)
        self.assertTrue(present)
        self.assertIsNotNone(contour)


class ApiTests(unittest.TestCase):
    def test_detection_endpoint_reports_camera_unavailable(self):
        class UnavailableCamera:
            def snapshot(self):
                return {
                    "status": "error",
                    "camera_status": "error",
                    "error": "camera unavailable",
                }

        client = create_app(UnavailableCamera()).test_client()
        response = client.get("/api/detection")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["status"], "error")

    def test_no_object_response_has_no_color(self):
        class EmptySceneCamera:
            def snapshot(self):
                return {
                    "status": "no_object",
                    "camera_status": "ok",
                    "reference_ready": True,
                    "object_present": False,
                    "color": None,
                }

        response = create_app(EmptySceneCamera()).test_client().get("/api/detection")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json["object_present"])
        self.assertIsNone(response.json["color"])

    def test_reference_endpoint_reports_camera_not_ready(self):
        class CameraNotReady:
            def capture_reference(self):
                return False

        response = create_app(CameraNotReady()).test_client().post("/api/reference")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["status"], "error")

    def test_demo_page_loads(self):
        client = create_app().test_client()
        response = client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Détecteur de couleur".encode(), response.data)


if __name__ == "__main__":
    unittest.main()
