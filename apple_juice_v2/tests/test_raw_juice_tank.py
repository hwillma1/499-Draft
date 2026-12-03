
import unittest
import json
from pathlib import Path

from simulation.equipment.raw_juice_tank import RawJuiceTank


class TestRawJuiceTank(unittest.TestCase):

    def setUp(self):

        project_dir = Path(__file__).resolve().parent.parent

        config_path = (
            project_dir / "config" / "equipment.json"
        )

        with open(config_path, "r", encoding="utf-8") as file:
            config = json.load(file)

        self.tank = RawJuiceTank(
            config=config["raw_juice_tank"],
            juice_density_kg_per_l=config["press"][
                "juice_density_kg_per_l"
            ]
        )

    def test_initial_state(self):

        self.assertEqual(self.tank.volume_l, 0.0)
        self.assertEqual(self.tank.mass_kg, 0.0)
        self.assertEqual(self.tank.get_level_pct(), 0.0)

    def test_receive_juice(self):

        accepted = self.tank.receive(100.0)

        self.assertAlmostEqual(accepted, 100.0)
        self.assertAlmostEqual(self.tank.volume_l, 100.0)
        self.assertAlmostEqual(self.tank.mass_kg, 105.0)
        self.assertAlmostEqual(
            self.tank.get_level_pct(), 10.0
        )

    def test_capacity_limit(self):

        self.tank.receive(990.0)

        accepted = self.tank.receive(25.0)

        self.assertAlmostEqual(accepted, 10.0)
        self.assertAlmostEqual(self.tank.volume_l, 1000.0)
        self.assertTrue(self.tank.is_full)

    def test_dispatch_juice(self):

        self.tank.receive(100.0)

        dispatched = self.tank.dispatch(40.0)

        self.assertAlmostEqual(dispatched, 40.0)
        self.assertAlmostEqual(self.tank.volume_l, 60.0)
        self.assertAlmostEqual(self.tank.mass_kg, 63.0)

    def test_cannot_dispatch_more_than_available(self):

        self.tank.receive(20.0)

        dispatched = self.tank.dispatch(50.0)

        self.assertAlmostEqual(dispatched, 20.0)
        self.assertAlmostEqual(self.tank.volume_l, 0.0)

    def test_negative_input(self):

        with self.assertRaises(ValueError):
            self.tank.receive(-1.0)

        with self.assertRaises(ValueError):
            self.tank.dispatch(-1.0)

    def test_volume_mass_consistency(self):

        self.tank.receive(250.0)
        self.tank.dispatch(75.0)

        expected_mass = (
            self.tank.volume_l
            * self.tank.juice_density_kg_per_l
        )

        self.assertAlmostEqual(
            self.tank.mass_kg,
            expected_mass,
            places=8
        )


if __name__ == "__main__":
    unittest.main()
