
import unittest

from simulation.production_line import AppleJuiceProductionLine


class TestProcessedTankIntegration(unittest.TestCase):

    def test_normal_production(self):

        line = AppleJuiceProductionLine()
        line.start()

        for _ in range(100):
            line.update()

        # Qualified product should enter TK-02
        self.assertGreater(
            line.processed_juice_tank.volume_l,
            0.0
        )

        # Tank must remain within capacity
        self.assertLessEqual(
            line.processed_juice_tank.volume_l,
            line.processed_juice_tank.capacity_l
        )

        # Simulated healthy thermal conditions
        # should not produce diverted product
        self.assertAlmostEqual(
            line.diverted_juice_inventory_l,
            0.0
        )

    def test_low_temperature_diversion(self):

        line = AppleJuiceProductionLine()

        # Simulate insufficient process temperature
        line.pasteurizer.nominal_process_temperature_c = 80.0

        line.start()

        for _ in range(100):
            line.update()

        # Unqualified juice must not enter TK-02
        self.assertAlmostEqual(
            line.processed_juice_tank.volume_l,
            0.0
        )

        self.assertGreater(
            line.diverted_juice_inventory_l,
            0.0
        )

    def test_tank_capacity(self):

        line = AppleJuiceProductionLine()

        # Disable bottle supply so TK-02 can fill
        # without downstream consumption.
        line.filler.bottle_supply_enabled = False

        # Preload TK-02 near its maximum capacity
        line.processed_juice_tank.receive(
            999.9,
            qualified=True
        )

        line.start()

        for _ in range(100):
            line.update()

            self.assertLessEqual(
                line.processed_juice_tank.volume_l,
                line.processed_juice_tank.capacity_l + 1e-8
            )

        self.assertGreaterEqual(
            line.processed_juice_tank.volume_l,
            999.9
        )


if __name__ == "__main__":
    unittest.main()
