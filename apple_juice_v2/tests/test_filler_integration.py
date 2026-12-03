
import unittest

from simulation.production_line import AppleJuiceProductionLine


class TestFillerIntegration(unittest.TestCase):

    def test_low_tank_level_blocks_filling(self):
        """
        Verify filling cannot begin while TK-02
        is below its minimum filling level.
        """

        line = AppleJuiceProductionLine()
        line.start()

        for _ in range(100):
            line.update()

        self.assertFalse(
            line.processed_juice_tank.can_start_filling()
        )

        self.assertEqual(
            line.filler.bottles_completed,
            0
        )

        self.assertAlmostEqual(
            line.accepted_bottled_juice_kg,
            0.0
        )

    def test_bottle_filling_with_preloaded_tank(self):
        """
        Verify juice is removed from TK-02 when
        the filler completes a bottle.
        """

        line = AppleJuiceProductionLine()

        # Preload TK-02 with simulated qualified juice
        line.processed_juice_tank.receive(
            100.0,
            qualified=True
        )

        initial_volume_l = (
            line.processed_juice_tank.volume_l
        )

        line.start()

        # 30 bottles/minute = 2 seconds per bottle
        for _ in range(10):
            line.update()

        self.assertEqual(
            line.filler.bottles_completed,
            5
        )

        self.assertEqual(
            line.filler.bottles_accepted,
            5
        )

        self.assertEqual(
            line.filler.bottles_rejected,
            0
        )

        self.assertAlmostEqual(
            line.filler.total_dispensed_ml,
            2500.0
        )

        # Include juice entering TK-02 from HX-01
        expected_volume_l = (
            initial_volume_l
            + line.processed_juice_tank.total_received_l
            - line.filler.total_dispensed_ml / 1000.0
        )

        # total_received_l includes the 100 L preload,
        # so subtract it to avoid double counting.
        expected_volume_l -= initial_volume_l

        self.assertAlmostEqual(
            line.processed_juice_tank.volume_l,
            expected_volume_l,
            places=6
        )

        self.assertAlmostEqual(
            line.accepted_bottled_juice_kg,
            2.5 * line.juice_density_kg_per_l,
            places=6
        )

    def test_rejected_bottle_mass_accounting(self):
        """
        Verify an underfilled bottle is rejected,
        but the liquid remains accounted for.
        """

        line = AppleJuiceProductionLine()

        line.processed_juice_tank.receive(
            100.0,
            qualified=True
        )

        # Simulate a 10 mL underfill
        line.filler.fill_bias_ml = -10.0

        line.start()

        for _ in range(10):
            line.update()

        self.assertEqual(
            line.filler.bottles_completed,
            5
        )

        self.assertEqual(
            line.filler.bottles_rejected,
            5
        )

        self.assertEqual(
            line.filler.bottles_accepted,
            0
        )

        # Five bottles with 490 mL each
        expected_rejected_l = 5 * 0.490

        self.assertAlmostEqual(
            line.rejected_bottled_juice_kg,
            expected_rejected_l
            * line.juice_density_kg_per_l,
            places=6
        )

        self.assertAlmostEqual(
            line.accepted_bottled_juice_kg,
            0.0
        )

    def test_no_bottle_supply(self):
        """
        Verify the filler stops when no bottles
        are available.
        """

        line = AppleJuiceProductionLine()

        line.processed_juice_tank.receive(
            100.0,
            qualified=True
        )

        line.filler.bottle_supply_enabled = False

        line.start()

        for _ in range(10):
            line.update()

        self.assertEqual(
            line.filler.bottles_completed,
            0
        )

        self.assertEqual(
            line.filler.state,
            "NO_BOTTLES"
        )

        self.assertAlmostEqual(
            line.accepted_bottled_juice_kg,
            0.0
        )

    def test_bottled_juice_mass_balance(self):
        """
        Verify the liquid withdrawn from TK-02
        equals accepted plus rejected bottled mass.
        """

        line = AppleJuiceProductionLine()

        line.processed_juice_tank.receive(
            100.0,
            qualified=True
        )

        line.start()

        for _ in range(20):
            line.update()

        total_bottled_mass_kg = (
            line.accepted_bottled_juice_kg
            + line.rejected_bottled_juice_kg
        )

        expected_bottled_mass_kg = (
            line.filler.total_dispensed_ml
            / 1000.0
            * line.juice_density_kg_per_l
        )

        self.assertAlmostEqual(
            total_bottled_mass_kg,
            expected_bottled_mass_kg,
            places=6
        )

        self.assertAlmostEqual(
            line.processed_juice_tank.total_dispatched_l,
            line.filler.total_dispensed_ml / 1000.0,
            places=6
        )


if __name__ == "__main__":
    unittest.main()
