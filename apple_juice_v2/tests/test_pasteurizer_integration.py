
import unittest

from simulation.production_line import AppleJuiceProductionLine


class TestPasteurizerIntegration(unittest.TestCase):

    def test_normal_production(self):
        line = AppleJuiceProductionLine()

        line.start()

        for _ in range(100):
            line.update()

        # Qualified product should reach TK-02
        self.assertGreater(
            line.processed_juice_tank.volume_l,
            0.0
        )

        # Normal temperature should not produce
        # diverted juice in our current model
        self.assertAlmostEqual(
            line.diverted_juice_inventory_l,
            0.0
        )

        # Filtered inventory should not be negative
        self.assertGreaterEqual(
            line.filtered_juice_inventory_l,
            -1e-8
        )

        # TK-02 must remain within capacity
        self.assertLessEqual(
            line.processed_juice_tank.volume_l,
            line.processed_juice_tank.capacity_l + 1e-8
        )

    def test_low_temperature_diversion(self):
        line = AppleJuiceProductionLine()

        # Force an illustrative low-temperature condition
        line.pasteurizer.nominal_process_temperature_c = 80.0

        line.start()

        for _ in range(100):
            line.update()

        self.assertAlmostEqual(
            line.qualified_juice_inventory_l,
            0.0
        )

        self.assertGreater(
            line.diverted_juice_inventory_l,
            0.0
        )

    def test_pasteurizer_volume_balance(self):
        line = AppleJuiceProductionLine()

        line.start()

        for _ in range(100):
            line.update()

        accounted_volume = (
            line.pasteurizer.total_qualified_l
            + line.pasteurizer.total_diverted_l
            + line.pasteurizer.get_in_process_l()
        )

        self.assertAlmostEqual(
            line.pasteurizer.total_received_l,
            accounted_volume,
            places=8
        )


if __name__ == "__main__":
    unittest.main()
