class AppleJuicePress:
    """
    PR-01: Apple Juice Press

    Converts crushed apple mash into extracted juice
    and apple pomace.

    Input:
        Apple mash in kilograms.

    Outputs:
        Extracted juice mass (kg)
        Extracted juice volume (L)
        Apple pomace mass (kg)
    """

    def __init__(self, config):

        self.equipment_id = config["equipment_id"]

        self.capacity_kg_per_hour = float(
            config["capacity_kg_per_hour"]
        )

        self.juice_yield_fraction = float(
            config["juice_yield_fraction"]
        )

        self.juice_density_kg_per_l = float(
            config["juice_density_kg_per_l"]
        )

        # Validate equipment configuration
        if self.capacity_kg_per_hour <= 0:
            raise ValueError(
                "Press capacity must be greater than zero."
            )

        if not 0 <= self.juice_yield_fraction <= 1:
            raise ValueError(
                "Juice yield must be between 0 and 1."
            )

        if self.juice_density_kg_per_l <= 0:
            raise ValueError(
                "Juice density must be greater than zero."
            )

        # Cumulative production tracking
        self.total_mash_processed_kg = 0.0
        self.total_juice_produced_kg = 0.0
        self.total_juice_produced_l = 0.0
        self.total_pomace_kg = 0.0

    def process(self, incoming_kg, time_step_s, blockage=0.0):
        """
        Process apple mash into juice and pomace.

        Returns a dictionary with:
            processed_kg
            juice_kg
            juice_l
            pomace_kg
        """

        # Validate process inputs
        if incoming_kg < 0:
            raise ValueError(
                "Incoming mash mass cannot be negative."
            )

        if time_step_s <= 0:
            raise ValueError(
                "Time step must be greater than zero."
            )


        # Validate blockage severity
        if (
            isinstance(blockage, bool)
            or not isinstance(blockage, (int, float))
            or not 0.0 <= blockage <= 1.0
        ):
            raise ValueError(
                "Press blockage must be between 0.0 and 1.0."
            )

        # ----------------------------------------
        # PR-01: Press Blockage
        # ----------------------------------------

        # Reduce effective processing capacity
        effective_capacity_kg_per_hour = (
            self.capacity_kg_per_hour
            * (1.0 - blockage)
        )

        # Maximum mash processed during this step
        max_processing_kg = (
            effective_capacity_kg_per_hour
            * time_step_s / 3600.0
        )

        # Respect both available mash and press capacity
        processed_kg = min(
            incoming_kg,
            max_processing_kg
        )

        # Extracted juice mass
        juice_kg = (
            processed_kg * self.juice_yield_fraction
        )

        # Remaining pomace mass
        pomace_kg = processed_kg - juice_kg

        # Convert juice mass to liquid volume
        juice_l = (
            juice_kg / self.juice_density_kg_per_l
        )

        # Update cumulative totals
        self.total_mash_processed_kg += processed_kg
        self.total_juice_produced_kg += juice_kg
        self.total_juice_produced_l += juice_l
        self.total_pomace_kg += pomace_kg

        return {
            "processed_kg": processed_kg,
            "juice_kg": juice_kg,
            "juice_l": juice_l,
            "pomace_kg": pomace_kg
        }

    def get_status(self):
        """
        Return current press readings for
        the dashboard and future data export.
        """

        return {
            "equipment_id": self.equipment_id,
            "capacity_kg_per_hour": self.capacity_kg_per_hour,
            "juice_yield_fraction": self.juice_yield_fraction,
            "juice_density_kg_per_l": self.juice_density_kg_per_l,
            "total_mash_processed_kg": round(
                self.total_mash_processed_kg, 3
            ),
            "total_juice_produced_kg": round(
                self.total_juice_produced_kg, 3
            ),
            "total_juice_produced_l": round(
                self.total_juice_produced_l, 3
            ),
            "total_pomace_kg": round(
                self.total_pomace_kg, 3
            )
        }
