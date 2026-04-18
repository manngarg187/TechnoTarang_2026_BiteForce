from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Dict, List, Optional, Tuple


BoundingBox = Tuple[int, int, int, int, str, float]


@dataclass
class DetectionResult:
    counts: Dict[str, int]
    boxes: List[BoundingBox]


class BaseDetector:
    def detect(self, frame, road_id: int) -> DetectionResult:
        raise NotImplementedError


class MockDetector(BaseDetector):
    def __init__(self) -> None:
        self.started_at = time.time()
        self.scenarios = [
            {
                1: {"bike": 2, "car": 1, "truck": 0},
                2: {"bike": 23, "car": 20, "truck": 5},
                3: {"bike": 0, "car": 0, "truck": 0},
                4: {"bike": 5, "car": 3, "truck": 1},
            },
            {
                1: {"bike": 4, "car": 2, "truck": 0},
                2: {"bike": 18, "car": 12, "truck": 3},
                3: {"bike": 2, "car": 1, "truck": 0},
                4: {"bike": 7, "car": 4, "truck": 1},
            },
            {
                1: {"bike": 8, "car": 5, "truck": 1},
                2: {"bike": 12, "car": 8, "truck": 2},
                3: {"bike": 3, "car": 2, "truck": 0},
                4: {"bike": 6, "car": 3, "truck": 1},
            },
            {
                1: {"bike": 1, "car": 0, "truck": 0},
                2: {"bike": 10, "car": 7, "truck": 1},
                3: {"bike": 9, "car": 4, "truck": 1},
                4: {"bike": 4, "car": 2, "truck": 0},
            },
        ]

    def detect(self, frame, road_id: int) -> DetectionResult:
        elapsed = int(time.time() - self.started_at)
        scenario_index = (elapsed // 8) % len(self.scenarios)
        counts = self.scenarios[scenario_index].get(road_id, {"bike": 0, "car": 0, "truck": 0})
        return DetectionResult(counts=counts, boxes=[])


class YOLODetector(BaseDetector):
    VEHICLE_LABEL_MAP = {
        "motorcycle": "bike",
        "car": "car",
        "truck": "truck",
        "bus": "truck",
    }

    def __init__(self, model_name: str = "yolov8n.pt", confidence: float = 0.35) -> None:
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError(
                "Ultralytics is not installed. Run 'python3 -m pip install -r requirements.txt' first."
            ) from exc

        self.model = YOLO(model_name)
        self.confidence = confidence

    def detect(self, frame, road_id: int) -> DetectionResult:
        counts = {"bike": 0, "car": 0, "truck": 0}
        boxes: List[BoundingBox] = []

        results = self.model(frame, verbose=False, conf=self.confidence)
        if not results:
            return DetectionResult(counts=counts, boxes=boxes)

        result = results[0]
        model_names = result.names
        raw_boxes = getattr(result, "boxes", None)
        if raw_boxes is None:
            return DetectionResult(counts=counts, boxes=boxes)

        for box in raw_boxes:
            class_id = int(box.cls[0])
            label = model_names[class_id]
            mapped_label = self.VEHICLE_LABEL_MAP.get(label)
            if mapped_label is None:
                continue

            confidence = float(box.conf[0])
            x1, y1, x2, y2 = (int(value) for value in box.xyxy[0].tolist())
            boxes.append((x1, y1, x2, y2, mapped_label, confidence))
            counts[mapped_label] += 1

        return DetectionResult(counts=counts, boxes=boxes)
