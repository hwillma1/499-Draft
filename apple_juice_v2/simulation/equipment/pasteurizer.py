
class AppleJuicePasteurizer:
    """
    HX-01: Simulated apple juice thermal processing.

    Models:
    - Maximum flow capacity
    - Temperature qualification
    - Residence time
    - Qualified and diverted product
    - In-process liquid inventory

    This is a process simulation, NOT food-safety validation.

    All volumes are measured in liters.
    """

    def __init__(self, config):

        self.equipment_id = config["equipment_id"]

        self.capacity_l_per_min = float(
            config["capacity_l_per_min"]
        )

        self.target_temperature_c = float(
            config["target_temperature_c"]
        )

        self.minimum_hold_seconds = float(
            config["minimum_hold_seconds"]
        )

        self.nominal_process_temperature_c = float(
            config["nominal_process_temperature_c"]
        )

        if self.capacity_l_per_min <= 0:
            raise ValueError("Capacity must be positive.")

        if self.minimum_hold_seconds <= 0:
            raise ValueError("Hold time must be positive.")

        # Approximate volume of the holding section
        self.hold_capacity_l = (
            self.capacity_l_per_min
            * self.minimum_hold_seconds / 60.0
        )

        # Liquid parcels currently in the hold section
        self.parcels = []

        # Cumulative measurements
        self.total_received_l = 0.0
        self.total_qualified_l = 0.0
        self.total_diverted_l = 0.0

        self.last_temperature_c = None

    def get_in_process_l(self):
        return sum(
            parcel["volume_l"]
            for parcel in self.parcels
        )

    def available_capacity_l(self):
        return max(
            0.0,
            self.hold_capacity_l - self.get_in_process_l()
        )

    def process(
        self,
        incoming_l,
        time_step_s,
        temperature_c
    ):
        """
        Advance existing juice through the hold section,
        then admit new juice if space is available.

        Returns volumes of:
        - accepted input
        - qualified output
        - diverted output
        - in-process inventory
        """

        if incoming_l < 0:
            raise ValueError(
                "Incoming volume cannot be negative."
            )

        if time_step_s <= 0:
            raise ValueError(
                "Time step must be positive."
            )

        temperature_c = float(temperature_c)
        self.last_temperature_c = temperature_c

        temperature_ok = (
            temperature_c >= self.target_temperature_c
        )

        qualified_l = 0.0
        diverted_l = 0.0
        remaining_parcels = []

        # Advance existing parcels.
        for parcel in self.parcels:

            parcel["remaining_s"] -= time_step_s

            # A low-temperature observation invalidates
            # the parcel during its residence period.
            if not temperature_ok:
                parcel["qualified"] = False

            if parcel["remaining_s"] <= 1e-9:

                if parcel["qualified"]:
                    qualified_l += parcel["volume_l"]
                else:
                    diverted_l += parcel["volume_l"]

            else:
                remaining_parcels.append(parcel)

        self.parcels = remaining_parcels

        # Admit new liquid only after advancing
        # the existing hold-section inventory.
        max_incoming_l = (
            self.capacity_l_per_min
            * time_step_s / 60.0
        )

        accepted_l = min(
            incoming_l,
            max_incoming_l,
            self.available_capacity_l()
        )

        if accepted_l > 0:

            self.parcels.append({
                "volume_l": accepted_l,
                "remaining_s": self.minimum_hold_seconds,
                "qualified": temperature_ok
            })

        self.total_received_l += accepted_l
        self.total_qualified_l += qualified_l
        self.total_diverted_l += diverted_l

        return {
            "accepted_l": accepted_l,
            "qualified_l": qualified_l,
            "diverted_l": diverted_l,
            "in_process_l": self.get_in_process_l(),
            "temperature_ok": temperature_ok
        }

    def get_status(self):

        return {
            "equipment_id": self.equipment_id,
            "capacity_l_per_min": self.capacity_l_per_min,
            "target_temperature_c": self.target_temperature_c,
            "minimum_hold_seconds": self.minimum_hold_seconds,
            "last_temperature_c": self.last_temperature_c,
            "hold_capacity_l": round(
                self.hold_capacity_l, 3
            ),
            "in_process_l": round(
                self.get_in_process_l(), 3
            ),
            "total_received_l": round(
                self.total_received_l, 3
            ),
            "total_qualified_l": round(
                self.total_qualified_l, 3
            ),
            "total_diverted_l": round(
                self.total_diverted_l, 3
            )
        }
