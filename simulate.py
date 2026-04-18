from __future__ import annotations

from src.traffic_logic import RoadState, TrafficController


def build_example_controller() -> TrafficController:
    roads = [
        RoadState(road_id=1, label="Road 1"),
        RoadState(road_id=2, label="Road 2"),
        RoadState(road_id=3, label="Road 3"),
        RoadState(road_id=4, label="Road 4"),
    ]
    controller = TrafficController(roads=roads)
    controller.update_road_counts(1, {"bike": 2, "car": 1, "truck": 0})
    controller.update_road_counts(2, {"bike": 23, "car": 20, "truck": 5})
    controller.update_road_counts(3, {"bike": 0, "car": 0, "truck": 0})
    controller.update_road_counts(4, {"bike": 5, "car": 3, "truck": 1})
    return controller


def main() -> None:
    controller = build_example_controller()
    snapshot = controller.tick(now=0.0)

    print("ByteForce sample scoring")
    print("-" * 36)
    for road in snapshot.roads:
        print(
            f"{road.label}: bikes={road.counts['bike']} cars={road.counts['car']} "
            f"trucks={road.counts['truck']} score={road.score} green={road.suggested_green_seconds}s"
        )

    print("-" * 36)
    print(f"Current green road: {snapshot.current_green_label}")
    print(f"Remaining time: {snapshot.current_green_remaining_seconds}s")


if __name__ == "__main__":
    main()
