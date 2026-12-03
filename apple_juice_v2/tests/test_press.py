
import unittest
import json
from pathlib import Path

from simulation.equipment.press import AppleJuicePress


class TestAppleJuicePress(unittest.TestCase):

    def setUp(self):

        project_dir = Path(__file__).resolve().parent.parent
        config_path = project_dir / "config" / "equipment.json"

        with open(config_path, "r", encoding="utf-8") as file:
            config = json.load(file)

        self.press = AppleJuicePress(config["press"])

    def test_normal_processing(self):

        result = self.press.process(
            incoming_kg=10.0,
            time_step_s=120.0
        )

        self.assertAlmostEqual(
            result["processed_kg"], 10.0
        )

        self.assertAlmostEqual(
            result["juice_kg"], 6.5
        )

        self.assertAlmostEqual(
            result["pomace_kg"], 3.5
        )

        self.assertAlmostEqual(
            result["juice_l"], 6.5 / 1.05
        )

    def test_capacity_limit(self):

        result = self.press.process(
            incoming_kg=10.0,
            time_step_s=1.0
        )

        expected_capacity = 600 / 3600

        self.assertAlmostEqual(
            result["processed_kg"],
            expected_capacity
        )

    def test_mass_balance(self):

        result = self.press.process(
            incoming_kg=2.0,
            time_step_s=10.0
        )

        self.assertAlmostEqual(
            result["processed_kg"],
            result["juice_kg"] + result["pomace_kg"]
        )

    def test_negative_input(self):

        with self.assertRaises(ValueError):
            self.press.process(
                incoming_kg=-1.0,
                time_step_s=1.0
            )

    def test_cumulative_production(self):

        self.press.process(
            incoming_kg=1.0,
            time_step_s=10.0
        )

        self.press.process(
            incoming_kg=1.0,
            time_step_s=10.0
        )

        self.assertAlmostEqual(
            self.press.total_mash_processed_kg,
            2.0
        )

        self.assertAlmostEqual(
            self.press.total_juice_produced_kg,
            1.3
        )


if __name__ == "__main__":
    unittest.main()
