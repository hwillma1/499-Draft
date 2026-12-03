
import unittest
import json
from pathlib import Path

from simulation.equipment.filter import AppleJuiceFilter


class TestAppleJuiceFilter(unittest.TestCase):

    def setUp(self):
        project_dir = Path(__file__).resolve().parent.parent
        config_path = project_dir / "config" / "equipment.json"

        with open(config_path, "r", encoding="utf-8") as file:
            config = json.load(file)

        self.filter = AppleJuiceFilter(
            config["filter"],
            juice_density_kg_per_l=config["press"][
                "juice_density_kg_per_l"
            ]
        )

    def test_normal_processing(self):
        result = self.filter.process(
            incoming_l=10.0,
            time_step_s=60.0
        )

        self.assertAlmostEqual(
            result["processed_l"], 10.0
        )

        self.assertAlmostEqual(
            result["filtered_l"], 9.9
        )

        self.assertAlmostEqual(
            result["retained_kg"], 0.105
        )

    def test_capacity_limit(self):
        result = self.filter.process(
            incoming_l=10.0,
            time_step_s=1.0
        )

        self.assertAlmostEqual(
            result["processed_l"], 0.5
        )

    def test_mass_balance(self):
        result = self.filter.process(
            incoming_l=10.0,
            time_step_s=60.0
        )

        incoming_mass = (
            result["processed_l"]
            * self.filter.juice_density_kg_per_l
        )

        self.assertAlmostEqual(
            incoming_mass,
            result["filtered_kg"] + result["retained_kg"]
        )

    def test_negative_input(self):
        with self.assertRaises(ValueError):
            self.filter.process(-1.0, 1.0)

    def test_invalid_time_step(self):
        with self.assertRaises(ValueError):
            self.filter.process(1.0, 0.0)


if __name__ == "__main__":
    unittest.main()
