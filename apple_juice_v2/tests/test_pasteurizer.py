
import unittest
import json
from pathlib import Path

from simulation.equipment.pasteurizer import (
    AppleJuicePasteurizer
)


class TestAppleJuicePasteurizer(unittest.TestCase):

    def setUp(self):

        project_dir = Path(__file__).resolve().parent.parent
        config_path = project_dir / "config" / "equipment.json"

        with open(config_path, "r", encoding="utf-8") as file:
            config = json.load(file)

        self.pasteurizer = AppleJuicePasteurizer(
            config["pasteurizer"]
        )

    def test_initial_state(self):

        self.assertEqual(
            self.pasteurizer.get_in_process_l(), 0.0
        )

        self.assertEqual(
            self.pasteurizer.total_qualified_l, 0.0
        )

    def test_flow_capacity(self):

        result = self.pasteurizer.process(
            incoming_l=10.0,
            time_step_s=1.0,
            temperature_c=92.0
        )

        self.assertAlmostEqual(
            result["accepted_l"], 25.0 / 60.0
        )

    def test_residence_time(self):

        first = self.pasteurizer.process(
            incoming_l=1.0,
            time_step_s=1.0,
            temperature_c=92.0
        )

        self.assertEqual(first["qualified_l"], 0.0)

        # Advance 9 seconds: nothing released yet.
        for _ in range(9):
            result = self.pasteurizer.process(
                incoming_l=0.0,
                time_step_s=1.0,
                temperature_c=92.0
            )

        self.assertEqual(result["qualified_l"], 0.0)

        # The 10th subsequent second completes holding.
        result = self.pasteurizer.process(
            incoming_l=0.0,
            time_step_s=1.0,
            temperature_c=92.0
        )

        self.assertGreater(result["qualified_l"], 0.0)

    def test_low_temperature_diversion(self):

        self.pasteurizer.process(
            incoming_l=0.4,
            time_step_s=1.0,
            temperature_c=85.0
        )

        for _ in range(10):
            result = self.pasteurizer.process(
                incoming_l=0.0,
                time_step_s=1.0,
                temperature_c=85.0
            )

        self.assertEqual(result["qualified_l"], 0.0)
        self.assertAlmostEqual(
            self.pasteurizer.total_diverted_l, 0.4
        )

    def test_temperature_drop_during_hold(self):

        self.pasteurizer.process(
            incoming_l=0.4,
            time_step_s=1.0,
            temperature_c=92.0
        )

        # A temperature drop invalidates the parcel.
        self.pasteurizer.process(
            incoming_l=0.0,
            time_step_s=1.0,
            temperature_c=80.0
        )

        for _ in range(9):
            self.pasteurizer.process(
                incoming_l=0.0,
                time_step_s=1.0,
                temperature_c=92.0
            )

        self.assertAlmostEqual(
            self.pasteurizer.total_diverted_l, 0.4
        )

    def test_volume_conservation(self):

        for _ in range(30):
            self.pasteurizer.process(
                incoming_l=0.3,
                time_step_s=1.0,
                temperature_c=92.0
            )

        accounted_volume = (
            self.pasteurizer.total_qualified_l
            + self.pasteurizer.total_diverted_l
            + self.pasteurizer.get_in_process_l()
        )

        self.assertAlmostEqual(
            self.pasteurizer.total_received_l,
            accounted_volume,
            places=8
        )

    def test_negative_input(self):

        with self.assertRaises(ValueError):
            self.pasteurizer.process(
                -1.0, 1.0, 92.0
            )


if __name__ == "__main__":
    unittest.main()
