from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass
class RoadSource:
    road_id: int
    label: str
    source: Any
    is_mock: bool = False
    backend: Optional[str] = None
    buffer_size: int = 1
    warmup_frames: int = 0
    width: int = 640
    height: int = 360
    rotate: Optional[str] = None
    flip_horizontal: bool = False


def parse_source_value(raw_source: Any) -> Any:
    if isinstance(raw_source, int):
        return raw_source
    if isinstance(raw_source, str):
        normalized = raw_source.strip()
        if normalized.isdigit():
            return int(normalized)
        return normalized
    return raw_source


def normalize_backend_name(raw_backend: Any) -> Optional[str]:
    if raw_backend is None:
        return None
    backend = str(raw_backend).strip().upper()
    if not backend:
        return None
    if backend.startswith("CAP_"):
        backend = backend[4:]
    return backend


def normalize_rotate_value(raw_rotate: Any) -> Optional[str]:
    if raw_rotate is None:
        return None
    rotate = str(raw_rotate).strip().lower()
    valid_values = {"90", "180", "270", "clockwise", "counterclockwise"}
    return rotate if rotate in valid_values else None


def build_road_source(road_entry: Dict[str, Any]) -> RoadSource:
    raw_source = road_entry["source"]
    source_config = raw_source if isinstance(raw_source, dict) else {"value": raw_source}
    raw_value = source_config.get("value", source_config.get("url", source_config.get("source", "mock")))
    source = parse_source_value(raw_value)
    is_mock = isinstance(source, str) and source.lower() == "mock"

    return RoadSource(
        road_id=int(road_entry["road_id"]),
        label=str(road_entry["label"]),
        source=source,
        is_mock=is_mock,
        backend=normalize_backend_name(source_config.get("backend")),
        buffer_size=max(1, int(source_config.get("buffer_size", 1))),
        warmup_frames=max(0, int(source_config.get("warmup_frames", 0))),
        width=max(1, int(source_config.get("width", 640))),
        height=max(1, int(source_config.get("height", 360))),
        rotate=normalize_rotate_value(source_config.get("rotate")),
        flip_horizontal=bool(source_config.get("flip_horizontal", False)),
    )
