import glob
import logging
import os
import threading
import time
from datetime import datetime, timezone

import cv2
import numpy as np
from flask import Flask, Response, current_app, jsonify, render_template


def classify_hsv(hue: float, saturation: float, value: float) -> str:
    """Map an OpenCV HSV sample (H: 0-179, S/V: 0-255) to a basic color name."""
    if value < 45:
        return "noir"
    if saturation < 40:
        if value > 200:
            return "blanc"
        return "gris"
    if hue <= 10 or hue >= 170:
        return "rouge"
    if hue <= 22:
        return "orange"
    if hue <= 34:
        return "jaune"
    if hue <= 84:
        return "vert"
    if hue <= 99:
        return "cyan"
    if hue <= 125:
        return "bleu"
    if hue <= 149:
        return "violet"
    return "rose"


def center_roi(frame: np.ndarray) -> tuple[int, int, int, int]:
    height, width = frame.shape[:2]
    roi_width = max(1, width // 2)
    roi_height = max(1, height // 2)
    x1 = (width - roi_width) // 2
    y1 = (height - roi_height) // 2
    x2 = x1 + roi_width
    y2 = y1 + roi_height
    return x1, y1, x2, y2


def detect_presence(
    frame: np.ndarray, reference: np.ndarray
) -> tuple[bool, float, tuple[int, int, int, int], np.ndarray | None]:
    x1, y1, x2, y2 = center_roi(frame)
    current_roi = cv2.GaussianBlur(frame[y1:y2, x1:x2], (5, 5), 0)
    reference_roi = cv2.GaussianBlur(reference[y1:y2, x1:x2], (5, 5), 0)
    difference = cv2.absdiff(current_roi, reference_roi)
    difference = np.max(difference, axis=2).astype(np.uint8)
    _, mask = cv2.threshold(difference, 30, 255, cv2.THRESH_BINARY)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))

    changed_pixels = cv2.countNonZero(mask)
    roi_pixels = mask.shape[0] * mask.shape[1]
    changed_ratio = changed_pixels / roi_pixels
    present = changed_pixels >= max(30, roi_pixels // 100)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    object_contour = None
    if present and contours:
        object_contour = cv2.convexHull(max(contours, key=cv2.contourArea))
        object_contour += np.array([[[x1, y1]]], dtype=object_contour.dtype)
    return present, changed_ratio, (x1, y1, x2, y2), object_contour


def detect_color(frame: np.ndarray) -> tuple[dict, tuple[int, int, int, int]]:
    x1, y1, x2, y2 = center_roi(frame)
    hsv_roi = cv2.cvtColor(frame[y1:y2, x1:x2], cv2.COLOR_BGR2HSV)
    pixels = hsv_roi.reshape(-1, 3)
    colored_pixels = pixels[(pixels[:, 1] >= 40) & (pixels[:, 2] >= 45)]

    # Ignore a neutral background when a vivid Lego piece is inside the sample area.
    sample = colored_pixels if len(colored_pixels) >= max(10, len(pixels) // 20) else pixels
    hue, saturation, value = np.median(sample, axis=0)
    detection = {
        "color": classify_hsv(float(hue), float(saturation), float(value)),
        "hsv": {
            "h": round(float(hue)),
            "s": round(float(saturation)),
            "v": round(float(value)),
        },
        "sample_pixels": int(len(sample)),
    }
    return detection, (x1, y1, x2, y2)


def camera_candidates() -> list[int | str]:
    configured_device = os.getenv("CAMERA_DEVICE")
    if configured_device:
        return [int(configured_device) if configured_device.isdecimal() else configured_device]

    linux_devices = sorted(glob.glob("/dev/video*"))
    candidates: list[int | str] = []
    for device in linux_devices:
        suffix = device.removeprefix("/dev/video")
        if suffix.isdecimal():
            candidates.append(int(suffix))
    if not candidates:
        candidates.append(0)
    return candidates


class CameraService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._latest_jpeg: bytes | None = None
        self._latest_frame: np.ndarray | None = None
        self._reference_frame: np.ndarray | None = None
        self._detection: dict | None = None
        self._status = "starting"
        self._error: str | None = None
        self._device: int | str | None = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2)

    def snapshot(self) -> dict:
        with self._lock:
            result = {
                "status": self._status,
                "camera_status": self._status,
                "camera_device": self._device,
                "error": self._error,
                "reference_ready": self._reference_frame is not None,
                "object_present": False,
                "color": None,
            }
            if self._status != "ok":
                return result
            if self._latest_frame is None or self._detection is None:
                result["status"] = "starting"
                return result
            if self._reference_frame is None:
                result["status"] = "reference_required"
                return result
            if self._detection is not None:
                result.update(self._detection)
            return result

    def latest_jpeg(self) -> bytes | None:
        with self._lock:
            return self._latest_jpeg

    def capture_reference(self) -> bool:
        with self._lock:
            if self._status != "ok" or self._latest_frame is None:
                return False
            self._reference_frame = self._latest_frame.copy()
            self._detection = None
            return True

    def _update_status(
        self, status: str, error: str | None = None, device: int | str | None = None
    ) -> None:
        with self._lock:
            self._status = status
            self._error = error
            if device is not None:
                self._device = device
            elif status != "ok":
                self._device = None

    def _capture_loop(self) -> None:
        while not self._stop_event.is_set():
            capture = None
            selected_device = None
            for candidate in camera_candidates():
                capture = cv2.VideoCapture(candidate)
                if capture.isOpened():
                    selected_device = candidate
                    break
                capture.release()
                capture = None

            if capture is None or selected_device is None:
                candidates = ", ".join(str(device) for device in camera_candidates())
                self._update_status(
                    "error",
                    f"Impossible d'ouvrir la caméra (périphériques essayés : {candidates}). "
                    "Vérifiez les permissions d'accès et définissez CAMERA_DEVICE pour choisir son index.",
                )
                self._stop_event.wait(2)
                continue

            capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            capture.set(cv2.CAP_PROP_FPS, 15)
            self._update_status("ok", device=selected_device)

            try:
                while not self._stop_event.is_set():
                    success, frame = capture.read()
                    if not success:
                        self._update_status("error", "La caméra est ouverte, mais aucune image n'est reçue.")
                        break

                    with self._lock:
                        reference = (
                            None
                            if self._reference_frame is None
                            else self._reference_frame.copy()
                        )

                    if reference is None:
                        detection = {
                            "status": "reference_required",
                            "object_present": False,
                            "color": None,
                        }
                        roi = center_roi(frame)
                        object_contour = None
                    else:
                        present, changed_ratio, roi, object_contour = detect_presence(
                            frame, reference
                        )
                        detection = {
                            "status": "object_detected" if present else "no_object",
                            "object_present": present,
                            "color": None,
                            "changed_ratio": round(changed_ratio, 4),
                        }
                        if present:
                            detection.update(detect_color(frame)[0])

                    x1, y1, x2, y2 = roi
                    annotated = frame.copy()
                    cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 180, 255), 2)
                    if object_contour is not None:
                        cv2.drawContours(annotated, [object_contour], -1, (0, 255, 0), 2)
                    label = (
                        f"Couleur: {detection['color']}"
                        if detection["object_present"]
                        else "Aucun objet"
                        if detection["status"] == "no_object"
                        else "Calibrer le fond vide"
                    )
                    cv2.putText(
                        annotated,
                        label,
                        (12, 30),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 255, 0),
                        2,
                    )
                    encoded, jpeg = cv2.imencode(
                        ".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 80]
                    )
                    if not encoded:
                        self._update_status("error", "Impossible d'encoder l'image de la caméra.")
                        break

                    with self._lock:
                        self._detection = {
                            **detection,
                            "captured_at": datetime.now(timezone.utc).isoformat(),
                        }
                        self._latest_frame = frame.copy()
                        self._latest_jpeg = jpeg.tobytes()
                        self._status = "ok"
                        self._error = None
            except cv2.error as error:
                logging.exception("Erreur OpenCV lors de la capture")
                self._update_status("error", f"Erreur OpenCV : {error}")
            finally:
                capture.release()

            if not self._stop_event.is_set():
                self._stop_event.wait(1)


camera_service = CameraService()


def create_app(service: CameraService | None = None) -> Flask:
    app = Flask(__name__)
    app.config["CAMERA_SERVICE"] = service or camera_service

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/detection")
    def api_detection():
        result = current_app.config["CAMERA_SERVICE"].snapshot()
        status_code = 200 if result["camera_status"] == "ok" else 503
        return jsonify(result), status_code

    @app.post("/api/reference")
    def api_capture_reference():
        camera = current_app.config["CAMERA_SERVICE"]
        if not camera.capture_reference():
            return jsonify(
                {
                    "status": "error",
                    "error": "Caméra non prête; impossible de capturer l'image de référence.",
                }
            ), 503
        return jsonify(
            {
                "status": "reference_captured",
                "message": "Référence du fond vide enregistrée.",
            }
        )

    @app.get("/video_feed")
    def video_feed():
        camera = current_app.config["CAMERA_SERVICE"]

        def generate():
            last_frame = None
            while True:
                frame = camera.latest_jpeg()
                if frame is None or frame == last_frame:
                    time.sleep(0.05)
                    continue
                last_frame = frame
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"

        return Response(
            generate(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
        )

    return app


app = create_app()


if __name__ == "__main__":
    camera_service.start()
    try:
        app.run(host="127.0.0.1", port=5000, threaded=True, use_reloader=False)
    finally:
        camera_service.stop()
