class AppleWasher:
    """
    Models washing apples and removing rejected material
    """

    def __init__(self, config):
        self.equipment_id = config["equipment_id"]

        self.capacity_kg_per_hour = float(
            config["capacity_kg_per_hour"]
        )

        self.water_usage_liters_per_kg = float(
            config["water_usage_l_per_kg"]
        )

        ##Initial assumption: 2% of apples are rejected
        self.reject_fraction = 0.02 

        self.total_processed_kg = 0.0
        self.total_clean_apples_kg = 0.0 
        self.total_rejected_kg = 0.0
        self.total_water_used_liters = 0.0

    def process(self, incoming_kg, time_step_s):

        # Maximum processing capacity for this time step
        max_processing_kg = (
            self.capacity_kg_per_hour
            * time_step_s / 3600
        )

        processed_kg = min(
            max(0.0, incoming_kg),
            max_processing_kg
        )

        rejected_kg = processed_kg * self.reject_fraction

        clean_kg = processed_kg - rejected_kg

        water_used_liters = (
            processed_kg * self.water_usage_liters_per_kg
        )

        self.total_processed_kg += processed_kg
        self.total_clean_apples_kg += clean_kg
        self.total_rejected_kg += rejected_kg
        self.total_water_used_liters += water_used_liters

        return {
            "processed_kg": processed_kg,
            "clean_apples_kg": clean_kg,
            "rejected_kg": rejected_kg,
            "water_used_liters": water_used_liters
        }

    def get_status(self):
        return {
            "equipment_id": self.equipment_id,
            "total_processed_kg": self.total_processed_kg,
            "total_clean_apples_kg": self.total_clean_apples_kg,
            "total_rejected_kg": self.total_rejected_kg,
            "total_water_used_liters": self.total_water_used_liters
        }