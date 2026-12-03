
import unittest

from simulation.production_line import AppleJuiceProductionLine


class TestTankIntegration(unittest.TestCase):  
    def test_nearly_full_tank(self):

        line = AppleJuiceProductionLine()

        # Start with TK-01 nearly full
        line.raw_juice_tank.receive(999.9)

        line.start()

        for _ in range(100):
            line.update()

            # Tank must never exceed its physical capacity
            self.assertLessEqual(
                line.raw_juice_tank.volume_l,
                line.raw_juice_tank.capacity_l + 1e-8
            )

            # Tank volume must never be negative
            self.assertGreaterEqual(
                line.raw_juice_tank.volume_l,
                -1e-8
            )

        # Verify tank volume balance
        expected_volume = (
            line.raw_juice_tank.total_received_l
            - line.raw_juice_tank.total_dispatched_l
        )

        self.assertAlmostEqual(
            line.raw_juice_tank.volume_l,
            expected_volume,
            places=6
        )

        # Verify press output was accepted by tank
        initial_tank_volume_l = 999.9

        self.assertAlmostEqual(
            line.press.total_juice_produced_l,
            line.raw_juice_tank.total_received_l
            - initial_tank_volume_l,
            places=6
        )


if __name__ == "__main__":
    unittest.main()
