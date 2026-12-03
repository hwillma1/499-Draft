class AppleCrusher: 
    """
    CR-01: Apple Crusher 

    Converts washed apples into crushed apple mash

    Tracks: 
    - Input mass
    - Mash output
    - Handling losses
    - Total Material processed

    All material quantities are in kilograms
    """

    def __init__(self, config): 

        self.equipment_id = config["equipment_id"]

        self.capacity_kg_per_hour = float(
            config["capacity_kg_per_hour"]
        )

        self.mash_recovery_fraction = float(
            config["mash_recovery_fraction"]
        )

        # Validate configuration
        if self.capacity_kg_per_hour <= 0:
            raise ValueError(
                "Crusher capacity must be greater than zero."
            )

        if not 0 <= self.mash_recovery_fraction <= 1:
            raise ValueError(
                "Mash recovery fraction must be between 0 and 1."
            )

        # Cumulative Production totals
        self.total_processed_kg = 0.0
        self.total_mash_produced_kg = 0.0
        self.total_loss_kg = 0.0

    def process(self, incoming_kg, time_step_s, degradation=0.0):
        """
        Process washed apples into apple mash.

        Returns:
            processed_kg: Total apples processed
            mash_kg: Usable apple mash produced
            loss_kg: Material lost during processing
        """

        # Validate inputs before calculations
        if incoming_kg < 0:
            raise ValueError(
                "Incoming apple mass cannot be negative."
            )

        if time_step_s <= 0:
            raise ValueError(
                "Time step must be greater than zero."
            )

        if not 0.0 <= degradation <= 1.0:
            raise ValueError(
                "Crusher degradation must be between 0 and 1."
            )

        # ----------------------------------------
        # CR-01: Motor Degradation
        # ----------------------------------------

        # Calculate the effective capacity of the crusher.
        effective_capacity_kg_per_hour = (
            self.capacity_kg_per_hour
            * (1.0 - degradation)
        )

        # Calculate how many apples can be crushed
        # during this simulation step.
        max_processing_kg = (
            effective_capacity_kg_per_hour
            * time_step_s / 3600.0
        )
        # Only process available apples up to capacity
        processed_kg = min(
            incoming_kg,
            max_processing_kg
        )

        # Calculate usable mash
        mash_kg = (
            processed_kg * self.mash_recovery_fraction
        )

        # Calculate handling losses
        loss_kg = processed_kg - mash_kg

        # Update cumulative production totals
        self.total_processed_kg += processed_kg
        self.total_mash_produced_kg += mash_kg
        self.total_loss_kg += loss_kg

        return {
            "processed_kg": processed_kg,
            "mash_kg": mash_kg,
            "loss_kg": loss_kg
        }

    def get_status(self):
        return {
            "equipment_id": self.equipment_id,
            "capacity_kg_per_hour": self.capacity_kg_per_hour,
            "mash_recovery_fraction": self.mash_recovery_fraction,
            "total_processed_kg": round(self.total_processed_kg, 3),
            "total_mash_produced_kg": round(self.total_mash_produced_kg, 3),
            "total_loss_kg": round(self.total_loss_kg, 3)
        }