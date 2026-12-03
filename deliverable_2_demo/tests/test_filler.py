
import unittest
import json
from pathlib import Path

from simulation.equipment.filler import AppleJuiceFiller


class TestAppleJuiceFiller(unittest.TestCase):

    def setUp(self):

        project_dir = Path(__file__).resolve().parent.parent

        config_path = (
            project_dir / "config" / "equipment.json"
        )

        with open(config_path, "r", encoding="utf-8") as file:
            config = json.load(file)

        self.filler = AppleJuiceFiller(
            config["filler"]
        )

    def test_initial_state(self):

        self.assertEqual(
            self.filler.bottles_completed, 0
        )

        self.assertEqual(
            self.filler.state, "IDLE"
        )

    def test_normal_filling(self):

        # Two simulated seconds per bottle
        self.filler.update(1.0, 10.0)
        result = self.filler.update(1.0, 10.0)

        self.assertTrue(
            result["bottle_completed"]
        )

        self.assertTrue(
            result["bottle_accepted"]
        )

        self.assertAlmostEqual(
            result["used_l"], 0.5
        )

        self.assertEqual(
            self.filler.bottles_accepted, 1
        )

    def test_insufficient_juice(self):

        self.filler.update(1.0, 0.1)
        result = self.filler.update(1.0, 0.1)

        self.assertFalse(
            result["bottle_completed"]
        )

        self.assertEqual(
            self.filler.bottles_completed, 0
        )

    def test_rejected_bottle(self):

        self.filler.fill_bias_ml = -10.0

        self.filler.update(1.0, 10.0)
        result = self.filler.update(1.0, 10.0)

        self.assertTrue(
            result["bottle_rejected"]
        )

        self.assertEqual(
            self.filler.bottles_rejected, 1
        )

        self.assertAlmostEqual(
            result["used_l"], 0.49
        )

    def test_no_bottle_supply(self):

        self.filler.bottle_supply_enabled = False

        result = self.filler.update(
            time_step_s=2.0,
            available_juice_l=10.0
        )

        self.assertFalse(
            result["bottle_completed"]
        )

        self.assertEqual(
            self.filler.state, "NO_BOTTLES"
        )

    def test_multiple_bottles(self):

        for _ in range(10):
            self.filler.update(1.0, 10.0)

        self.assertEqual(
            self.filler.bottles_completed, 5
        )

        self.assertEqual(
            self.filler.bottles_accepted, 5
        )

        self.assertAlmostEqual(
            self.filler.total_dispensed_ml, 2500.0
        )

    def test_bottle_record(self):

        self.filler.update(1.0, 10.0)
        self.filler.update(1.0, 10.0)

        self.assertEqual(
            len(self.filler.bottle_records), 1
        )

        record = self.filler.bottle_records[0]

        self.assertEqual(
            record["bottle_id"], 1
        )

        self.assertAlmostEqual(
            record["actual_fill_ml"], 500.0
        )

    def test_negative_juice(self):

        with self.assertRaises(ValueError):
            self.filler.update(1.0, -1.0)

    def test_invalid_time_step(self):

        with self.assertRaises(ValueError):
            self.filler.update(0.0, 1.0)


if __name__ == "__main__":
    unittest.main()
