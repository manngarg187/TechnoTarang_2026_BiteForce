from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Dict, List, Tuple

import numpy as np

from src.detectors import DetectionResult, MockDetector, YOLODetector
from src.traffic_logic import RoadState, TrafficController
from src.video_sources import RoadSource, build_road_source


CONFIG_PATH = Path("config/sources.example.json")


def load_cv2():
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError(
            "OpenCV is not installed. Run 'python3 -m pip install -r requirements.txt' first."
        ) from exc
    return cv2


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ByteForce smart traffic signal MVP")
    parser.add_argument("--mode", choices=["mock", "live"], default="mock")
    parser.add_argument("--config", default=str(CONFIG_PATH))
    return parser.parse_args()


def load_config(path: str) -> Dict:
    config_path = Path(path)
    with config_path.open("r", encoding="utf-8") as config_file:
        return json.load(config_file)


def build_roads(config: Dict) -> Tuple[List[RoadSource], List[RoadState]]:
    sources: List[RoadSource] = []
    roads: List[RoadState] = []
    for road_entry in config["roads"]:
        source = build_road_source(road_entry)
        sources.append(source)
        roads.append(RoadState(road_id=source.road_id, label=source.label))
    return sources, roads


def build_detector(mode: str, detector_config: Dict):
    if mode == "mock":
        return MockDetector()
    return YOLODetector(
        model_name=detector_config.get("model", "yolov8n.pt"),
        confidence=float(detector_config.get("confidence", 0.35)),
    )


def resolve_capture_backend(cv2, road_source: RoadSource):
    if not road_source.backend:
        return None
    return getattr(cv2, f"CAP_{road_source.backend}", None)


def configure_capture(cv2, capture, road_source: RoadSource) -> None:
    if capture is None:
        return
    if hasattr(cv2, "CAP_PROP_BUFFERSIZE"):
        capture.set(cv2.CAP_PROP_BUFFERSIZE, road_source.buffer_size)
    capture.set(cv2.CAP_PROP_FRAME_WIDTH, road_source.width)
    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, road_source.height)
    for _ in range(road_source.warmup_frames):
        capture.grab()


def open_capture(cv2, road_source: RoadSource, mode: str):
    if mode == "mock" or road_source.is_mock:
        return None

    backend = resolve_capture_backend(cv2, road_source)
    if backend is None:
        capture = cv2.VideoCapture(road_source.source)
    else:
        capture = cv2.VideoCapture(road_source.source, backend)

    if capture is None or not capture.isOpened():
        if capture is not None:
            capture.release()
        return None

    configure_capture(cv2, capture, road_source)
    return capture


def open_captures(cv2, road_sources: List[RoadSource], mode: str):
    captures = {}
    for road_source in road_sources:
        captures[road_source.road_id] = open_capture(cv2, road_source, mode)
    return captures


def release_captures(captures) -> None:
    for capture in captures.values():
        if capture is not None:
            capture.release()


def blank_frame(cv2, label: str, width: int = 640, height: int = 360):
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:] = (30, 30, 30)
    cv2.putText(frame, label, (30, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (240, 240, 240), 2)
    return frame


def rotate_frame(cv2, frame, rotate: str | None):
    if rotate in {"90", "clockwise"}:
        return cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
    if rotate == "180":
        return cv2.rotate(frame, cv2.ROTATE_180)
    if rotate in {"270", "counterclockwise"}:
        return cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
    return frame


def read_frame(cv2, captures, road_source: RoadSource, mode: str):
    capture = captures.get(road_source.road_id)

    if mode == "mock" or road_source.is_mock:
        return blank_frame(cv2, f"{road_source.label} - mock view")

    if capture is None or not capture.isOpened():
        capture = open_capture(cv2, road_source, mode)
        captures[road_source.road_id] = capture
        if capture is None:
            return blank_frame(cv2, f"{road_source.label} - waiting for phone stream")

    success, frame = capture.read()
    if not success or frame is None:
        capture.release()
        capture = open_capture(cv2, road_source, mode)
        captures[road_source.road_id] = capture
        if capture is None:
            return blank_frame(cv2, f"{road_source.label} - reconnecting")
        success, frame = capture.read()
        if not success or frame is None:
            return blank_frame(cv2, f"{road_source.label} - feed unavailable")

    frame = rotate_frame(cv2, frame, road_source.rotate)
    if road_source.flip_horizontal:
        frame = cv2.flip(frame, 1)
    return cv2.resize(frame, (640, 360))


def annotate_frame(
    cv2,
    frame,
    road_state: RoadState,
    detection_result: DetectionResult,
    is_green: bool,
) -> None:
    status_color = (0, 200, 0) if is_green else (0, 0, 220)
    status_text = "GREEN" if is_green else "RED"

    for x1, y1, x2, y2, label, confidence in detection_result.boxes:
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 200, 255), 2)
        cv2.putText(
            frame,
            f"{label} {confidence:.2f}",
            (x1, max(20, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 200, 255),
            2,
        )

    cv2.rectangle(frame, (0, 0), (640, 110), (15, 15, 15), -1)
    cv2.putText(frame, f"{road_state.label} [{status_text}]", (16, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, status_color, 2)
    cv2.putText(
        frame,
        f"Bike: {road_state.counts['bike']}  Car: {road_state.counts['car']}  Truck: {road_state.counts['truck']}",
        (16, 58),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.62,
        (255, 255, 255),
        2,
    )
    cv2.putText(
        frame,
        f"Score: {road_state.score}  Suggested green: {road_state.suggested_green_seconds}s",
        (16, 86),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.62,
        (255, 255, 255),
        2,
    )


def build_status_panel(cv2, controller_snapshot) -> np.ndarray:
    panel = np.zeros((170, 1280, 3), dtype=np.uint8)
    panel[:] = (16, 16, 16)

    main_color = (0, 210, 0) if not controller_snapshot.all_red_mode else (0, 180, 255)
    current_line = (
        "Current green: none"
        if controller_snapshot.current_green_road is None
        else (
            f"Current green: {controller_snapshot.current_green_label} "
            f"({controller_snapshot.current_green_remaining_seconds}s left)"
        )
    )
    next_line = (
        "Next road: waiting"
        if controller_snapshot.next_green_road is None
        else f"Next road: {controller_snapshot.next_green_label}"
    )

    cv2.putText(panel, "ByteForce Smart Traffic Control MVP", (24, 38), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
    cv2.putText(panel, current_line, (24, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.8, main_color, 2)
    cv2.putText(panel, next_line, (24, 116), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.putText(
        panel,
        "Rules: bike=1, car=2, truck=5 | 0 score => skip | 1-5 => 16s | above 5 => 16 + (score-5)/2.5",
        (24, 152),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (180, 180, 180),
        1,
    )
    return panel


def compose_dashboard(cv2, frames: List[np.ndarray], status_panel: np.ndarray) -> np.ndarray:
    top = np.hstack(frames[:2])
    bottom = np.hstack(frames[2:4])
    grid = np.vstack([top, bottom, status_panel])
    return cv2.resize(grid, (1280, 890))


def run() -> int:
    args = parse_args()
    config = load_config(args.config)
    cv2 = load_cv2()

    detector_config = config.get("detector", {})
    timing_config = config.get("timing", {})
    weights = config.get("weights", {"bike": 1, "car": 2, "truck": 5})
    detect_every_n_frames = int(detector_config.get("detect_every_n_frames", 5))

    road_sources, roads = build_roads(config)
    controller = TrafficController(
        roads=roads,
        weights=weights,
        min_green=int(timing_config.get("min_green", 16)),
        max_green=int(timing_config.get("max_green", 60)),
        base_threshold=int(timing_config.get("base_threshold", 5)),
        score_divisor=float(timing_config.get("score_divisor", 2.5)),
        decision_buffer_seconds=int(timing_config.get("decision_buffer_seconds", 2)),
    )
    detector = build_detector(args.mode, detector_config)
    captures = open_captures(cv2, road_sources, args.mode)

    detection_cache: Dict[int, DetectionResult] = {
        road_source.road_id: DetectionResult(counts={"bike": 0, "car": 0, "truck": 0}, boxes=[])
        for road_source in road_sources
    }
    frame_count = 0

    try:
        while True:
            dashboard_frames = []

            for road_source in road_sources:
                frame = read_frame(cv2, captures, road_source, args.mode)

                if frame_count % max(1, detect_every_n_frames) == 0:
                    detection_cache[road_source.road_id] = detector.detect(frame, road_source.road_id)
                    controller.update_road_counts(
                        road_source.road_id,
                        detection_cache[road_source.road_id].counts,
                        timestamp=time.time(),
                    )

                road_state = next(road for road in roads if road.road_id == road_source.road_id)
                snapshot = controller.tick()
                annotate_frame(
                    cv2,
                    frame,
                    road_state=road_state,
                    detection_result=detection_cache[road_source.road_id],
                    is_green=road_state.road_id == snapshot.current_green_road,
                )
                dashboard_frames.append(frame)

            snapshot = controller.tick()
            status_panel = build_status_panel(cv2, snapshot)
            dashboard = compose_dashboard(cv2, dashboard_frames, status_panel)
            cv2.imshow("ByteForce Traffic Control", dashboard)

            pressed_key = cv2.waitKey(1) & 0xFF
            if pressed_key == ord("q"):
                break

            frame_count += 1
    finally:
        release_captures(captures)
        cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    sys.exit(run())
