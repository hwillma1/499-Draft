
class AppleJuiceFilter:
    """
    FL-01: Raw Apple Juice Filtration.

    Separates incoming juice into:
    - Filtered product
    - Retained material

    Uses a fixed juice density and recovery fraction.
    """

    def __init__(self, config, juice_density_kg_per_l):

        self.equipment_id = config["equipment_id"]

        self.capacity_l_per_min = float(
            config["capacity_l_per_min"]
        )

        self.recovery_fraction = float(
            config["product_recovery_fraction"]
        )

        self.juice_density_kg_per_l = float(
            juice_density_kg_per_l
        )

        if self.capacity_l_per_min <= 0:
            raise ValueError(
                "Filter capacity must be greater than zero."
            )

        if not 0 <= self.recovery_fraction <= 1:
            raise ValueError(
                "Recovery fraction must be between 0 and 1."
            )

        if self.juice_density_kg_per_l <= 0:
            raise ValueError(
                "Juice density must be greater than zero."
            )

        self.total_processed_l = 0.0
        self.total_filtered_l = 0.0
        self.total_retained_kg = 0.0

    def process(self, incoming_l, time_step_s):
        """
        Filter juice for one simulation step.

        Returns:
            processed_l
            filtered_l
            filtered_kg
            retained_kg
        """

        if incoming_l < 0:
            raise ValueError(
                "Incoming juice volume cannot be negative."
            )

        if time_step_s <= 0:
            raise ValueError(
                "Time step must be greater than zero."
            )

        maximum_volume_l = (
            self.capacity_l_per_min
            * time_step_s / 60.0
        )

        processed_l = min(
            incoming_l,
            maximum_volume_l
        )

        incoming_mass_kg = (
            processed_l * self.juice_density_kg_per_l
        )

        filtered_kg = (
            incoming_mass_kg * self.recovery_fraction
        )

        retained_kg = (
            incoming_mass_kg - filtered_kg
        )

        filtered_l = (
            filtered_kg / self.juice_density_kg_per_l
        )

        self.total_processed_l += processed_l
        self.total_filtered_l += filtered_l
        self.total_retained_kg += retained_kg

        return {
            "processed_l": processed_l,
            "filtered_l": filtered_l,
            "filtered_kg": filtered_kg,
            "retained_kg": retained_kg
        }

    def get_status(self):
        return {
            "equipment_id": self.equipment_id,
            "capacity_l_per_min": self.capacity_l_per_min,
            "recovery_fraction": self.recovery_fraction,
            "total_processed_l": round(
                self.total_processed_l, 3
            ),
            "total_filtered_l": round(
                self.total_filtered_l, 3
            ),
            "total_retained_kg": round(
                self.total_retained_kg, 3
            )
        }
