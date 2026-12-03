
import unittest
import json
from pathlib import Path

from simulation.equipment.processed_juice_tank import (
    ProcessedJuiceTank
)


class TestProcessedJuiceTank(unittest.TestCase):

    def setUp(self):

        project_dir = Path(__file__).resolve().parent.parent

        config_path = (
            project_dir / "config" / "equipment.json"
        )

        with open(config_path, "r", encoding="utf-8") as file:
            config = json.load(file)

        self.tank = ProcessedJuiceTank(
            config=config["processed_juice_tank"],
            juice_density_kg_per_l=config["press"][
                "juice_density_kg_per_l"
            ]
        )

    def test_initial_state(self):
        self.assertEqual(self.tank.volume_l, 0.0)
        self.assertEqual(self.tank.mass_kg, 0.0)
        self.assertFalse(self.tank.can_start_filling())

    def test_receive_qualified_juice(self):
        accepted = self.tank.receive(
            incoming_l=100.0,
            qualified=True
        )

        self.assertAlmostEqual(accepted, 100.0)
        self.assertAlmostEqual(self.tank.volume_l, 100.0)
        self.assertAlmostEqual(self.tank.mass_kg, 105.0)

    def test_reject_unqualified_juice(self):
        with self.assertRaises(ValueError):
            self.tank.receive(
                incoming_l=10.0,
                qualified=False
            )

    def test_capacity_limit(self):
        self.tank.receive(990.0)

        accepted = self.tank.receive(25.0)

        self.assertAlmostEqual(accepted, 10.0)
        self.assertAlmostEqual(self.tank.volume_l, 1000.0)

    def test_dispatch(self):
        self.tank.receive(100.0)

        dispatched = self.tank.dispatch(25.0)

        self.assertAlmostEqual(dispatched, 25.0)
        self.assertAlmostEqual(self.tank.volume_l, 75.0)
        self.assertAlmostEqual(self.tank.mass_kg, 78.75)

    def test_filling_permission(self):
        self.tank.receive(40.0)
        self.assertFalse(self.tank.can_start_filling())

        self.tank.receive(20.0)
        self.assertTrue(self.tank.can_start_filling())

    def test_low_level_alarm(self):
        self.assertIn(
            "LOW_TANK_LEVEL",
            self.tank.get_alarms()
        )

    def test_high_level_alarm(self):
        self.tank.receive(950.0)

        self.assertIn(
            "HIGH_TANK_LEVEL",
            self.tank.get_alarms()
        )

    def test_mass_consistency(self):
        self.tank.receive(300.0)
        self.tank.dispatch(75.0)

        self.assertAlmostEqual(
            self.tank.mass_kg,
            self.tank.volume_l
            * self.tank.juice_density_kg_per_l
        )

    def test_negative_input(self):
        with self.assertRaises(ValueError):
            self.tank.receive(-1.0)

        with self.assertRaises(ValueError):
            self.tank.dispatch(-1.0)


if __name__ == "__main__":
    unittest.main()
