import unittest

from src.traffic_logic import RoadState, TrafficController, compute_green_time, compute_score


class TrafficLogicTests(unittest.TestCase):
    def test_example_scores_match_problem_statement(self):
        self.assertEqual(compute_score({"bike": 2, "car": 1, "truck": 0}), 4)
        self.assertEqual(compute_score({"bike": 23, "car": 20, "truck": 5}), 88)
        self.assertEqual(compute_score({"bike": 0, "car": 0, "truck": 0}), 0)
        self.assertEqual(compute_score({"bike": 5, "car": 3, "truck": 1}), 16)

    def test_green_time_rules(self):
        self.assertEqual(compute_green_time(0), 0)
        self.assertEqual(compute_green_time(1), 16)
        self.assertEqual(compute_green_time(5), 16)
        self.assertEqual(compute_green_time(16), 21)
        self.assertEqual(compute_green_time(200), 60)

    def test_empty_roads_are_skipped(self):
        roads = [
            RoadState(road_id=1, label="Road 1"),
            RoadState(road_id=2, label="Road 2"),
            RoadState(road_id=3, label="Road 3"),
            RoadState(road_id=4, label="Road 4"),
        ]
        controller = TrafficController(roads)
        controller.update_road_counts(1, {"bike": 0, "car": 0, "truck": 0})
        controller.update_road_counts(2, {"bike": 1, "car": 0, "truck": 0})
        controller.update_road_counts(3, {"bike": 0, "car": 0, "truck": 0})
        controller.update_road_counts(4, {"bike": 0, "car": 1, "truck": 0})

        snapshot = controller.tick(now=0.0)
        self.assertEqual(snapshot.current_green_road, 2)


if __name__ == "__main__":
    unittest.main()
