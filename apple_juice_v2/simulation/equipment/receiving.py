class AppleReceiving:
    """
    Models the incoming apple inventory
    All apples quantities are in kilograms
    """

    def __init__(self, config):
        self.equipment_id = config["equipment_id"]
        self.capacity_kg_per_hour = float(
            config["capacity_kg_per_hour"]
        )

        self.inventory_kg = float(
            config["initial_apples_kg"]
        )

        self.total_dispatched_kg = 0.0

    def dispatch(self, requested_kg):
        """ 
        Transfer the apples from receiving to the washer
        """

        requested_kg = max(0.0, requested_kg)  # Ensure non-negative request

        dispatched_kg = min(
            requested_kg, self.inventory_kg
        )

        self.inventory_kg -= dispatched_kg
        self.total_dispatched_kg += dispatched_kg

        return dispatched_kg
    def get_status(self):
        return {
            "equipment_id": self.equipment_id,
            "inventory_kg": round(self.inventory_kg, 3),
            "total_dispatched_kg": round(self.total_dispatched_kg, 3)
        }

    