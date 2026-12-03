
import unittest
import json
from pathlib import Path

from simulation.equipment.crusher import AppleCrusher


class TestAppleCrusher(unittest.TestCase):

    def setUp(self):
        project_dir = Path(__file__).resolve().parent.parent

        config_path = (
            project_dir / "config" / "equipment.json"
        )

        with open(config_path, "r", encoding="utf-8") as file:
            config = json.load(file)

        self.crusher = AppleCrusher(config["crusher"])

    def test_normal_processing(self):

        result = self.crusher.process(
            incoming_kg=1.0,
            time_step_s=10.0
        )

        self.assertAlmostEqual(
            result["processed_kg"], 1.0
        )

        self.assertAlmostEqual(
            result["mash_kg"], 0.98
        )

        self.assertAlmostEqual(
            result["loss_kg"], 0.02
        )

    def test_capacity_limit(self):

        result = self.crusher.process(
            incoming_kg=10.0,
            time_step_s=1.0
        )

        expected_capacity = 750 / 3600

        self.assertAlmostEqual(
            result["processed_kg"],
            expected_capacity
        )

    def test_mass_balance(self):

        result = self.crusher.process(
            incoming_kg=2.0,
            time_step_s=10.0
        )

        self.assertAlmostEqual(
            result["processed_kg"],
            result["mash_kg"] + result["loss_kg"]
        )

    def test_negative_input(self):

        with self.assertRaises(ValueError):
            self.crusher.process(
                incoming_kg=-1.0,
                time_step_s=1.0
            )


if __name__ == "__main__":
    unittest.main()
