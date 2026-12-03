
import unittest

from simulation.production_line import AppleJuiceProductionLine


class TestProductionMassBalance(unittest.TestCase):

    def test_mass_conservation(self):

        line = AppleJuiceProductionLine()

        initial_mass = line.receiving.inventory_kg

        line.start()

        for _ in range(100):
            line.update()

        # Density is assumed constant in the thermal stage
        in_process_pasteurizer_kg = (
            line.pasteurizer.get_in_process_l()
            * line.juice_density_kg_per_l
        )

        accounted_mass = (
            line.receiving.inventory_kg
            + line.clean_apples_inventory_kg
            + line.apple_mash_inventory_kg
            + line.raw_juice_tank.mass_kg
            + line.filtered_juice_inventory_kg
            + in_process_pasteurizer_kg
            + line.processed_juice_tank.mass_kg
            + line.diverted_juice_inventory_kg
            + line.washer.total_rejected_kg
            + line.crusher.total_loss_kg
            + line.press.total_pomace_kg
            + line.filter.total_retained_kg
        )


        print("\n--- MASS BALANCE DIAGNOSTICS ---")

        mass_components = {
            "Receiving inventory":
                line.receiving.inventory_kg,

            "Clean apple inventory":
                line.clean_apples_inventory_kg,

            "Apple mash inventory":
                line.apple_mash_inventory_kg,

            "Raw juice inventory":
                line.raw_juice_tank.mass_kg,

            "Washer rejects":
                line.washer.total_rejected_kg,

            "Crusher losses":
                line.crusher.total_loss_kg,

            "Press pomace":
                line.press.total_pomace_kg,

            "Filtered juice inventory":
                line.filtered_juice_inventory_kg,

            "Filter retained material":
                line.filter.total_retained_kg,

            "Pasteurizer in-process juice":
                in_process_pasteurizer_kg,

            "Processed juice tank":
                line.processed_juice_tank.mass_kg,

            "Diverted juice inventory":
                line.diverted_juice_inventory_kg,  

        }

        for name, mass in mass_components.items():
            print(f"{name}: {mass:.6f} kg")

        print(f"\nInitial mass: {initial_mass:.6f} kg")
        print(f"Accounted mass: {accounted_mass:.6f} kg")
        print(
            f"Mass balance error: "
            f"{accounted_mass - initial_mass:.6f} kg"
        )

        self.assertAlmostEqual(
            initial_mass,
            accounted_mass,
            places=6
        )


if __name__ == "__main__":
    unittest.main()
