from __future__ import annotations

import time

from src.detectors import MockDetector
from src.traffic_logic import RoadState, TrafficController


def clear_screen() -> None:
    print("\033[2J\033[H", end="")


def main() -> None:
    roads = [
        RoadState(road_id=1, label="Road 1"),
        RoadState(road_id=2, label="Road 2"),
        RoadState(road_id=3, label="Road 3"),
        RoadState(road_id=4, label="Road 4"),
    ]
    controller = TrafficController(roads=roads)
    detector = MockDetector()

    print("ByteForce terminal demo")
    print("Press Ctrl+C to stop.\n")
    time.sleep(1)

    try:
        while True:
            for road in roads:
                result = detector.detect(frame=None, road_id=road.road_id)
                controller.update_road_counts(road.road_id, result.counts)

            snapshot = controller.tick()

            clear_screen()
            print("ByteForce Smart Traffic Control MVP")
            print("=" * 44)
            print(
                f"Current green: {snapshot.current_green_label} "
                f"({snapshot.current_green_remaining_seconds}s left)"
                if snapshot.current_green_road is not None
                else "Current green: none"
            )
            print(
                f"Next road: {snapshot.next_green_label}"
                if snapshot.next_green_road is not None
                else "Next road: waiting"
            )
            print("-" * 44)

            for road in snapshot.roads:
                signal = "GREEN" if road.road_id == snapshot.current_green_road else "RED"
                print(
                    f"{road.label} | {signal} | "
                    f"bike={road.counts['bike']} car={road.counts['car']} truck={road.counts['truck']} | "
                    f"score={road.score} | green={road.suggested_green_seconds}s"
                )

            print("-" * 44)
            print("Rules: bike=1, car=2, truck=5")
            print("0 score => skip, 1-5 => 16s, above 5 => 16 + (score-5)/2.5")
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nDemo stopped.")


if __name__ == "__main__":
    main()
