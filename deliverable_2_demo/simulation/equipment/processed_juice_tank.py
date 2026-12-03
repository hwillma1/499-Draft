
class ProcessedJuiceTank:
    """
    TK-02: Processed Apple Juice Holding Tank.

    Stores juice that completed the simulated
    thermal qualification process.

    Volume: liters
    Mass: kilograms
    Density: kg/L

    This model does not itself verify food safety.
    """

    def __init__(self, config, juice_density_kg_per_l):

        self.equipment_id = config["equipment_id"]

        self.capacity_l = float(
            config["capacity_l"]
        )

        self.volume_l = float(
            config["initial_volume_l"]
        )

        self.juice_density_kg_per_l = float(
            juice_density_kg_per_l
        )

        self.low_level_alarm_pct = float(
            config["low_level_alarm_pct"]
        )

        self.high_level_alarm_pct = float(
            config["high_level_alarm_pct"]
        )

        self.minimum_filling_level_pct = float(
            config["minimum_filling_level_pct"]
        )

        # Validate configuration
        if self.capacity_l <= 0:
            raise ValueError(
                "Tank capacity must be positive."
            )

        if self.juice_density_kg_per_l <= 0:
            raise ValueError(
                "Juice density must be positive."
            )

        if not 0 <= self.volume_l <= self.capacity_l:
            raise ValueError(
                "Initial volume outside tank capacity."
            )

        if not (
            0 <= self.minimum_filling_level_pct
            <= self.low_level_alarm_pct
            < self.high_level_alarm_pct <= 100
        ):
            raise ValueError(
                "Invalid tank level thresholds."
            )

        # Material inventory
        self.mass_kg = (
            self.volume_l * self.juice_density_kg_per_l
        )

        # Cumulative transfer totals
        self.total_received_l = 0.0
        self.total_dispatched_l = 0.0

    def available_capacity_l(self):
        """Available space in tank."""

        return max(
            0.0,
            self.capacity_l - self.volume_l
        )

    def get_level_pct(self):
        """Current tank level percentage."""

        return (
            self.volume_l / self.capacity_l
        ) * 100.0

    def receive(self, incoming_l, qualified=True):
        """
        Receive qualified simulated product only.

        Returns the actual volume accepted.
        """

        if incoming_l < 0:
            raise ValueError(
                "Incoming volume cannot be negative."
            )

        if not qualified:
            raise ValueError(
                "TK-02 cannot accept unqualified product."
            )

        accepted_l = min(
            incoming_l,
            self.available_capacity_l()
        )

        self.volume_l += accepted_l

        self.mass_kg += (
            accepted_l * self.juice_density_kg_per_l
        )

        self.total_received_l += accepted_l

        return accepted_l

    def can_start_filling(self):
        """
        Determine if tank meets the minimum
        level requirement for bottle filling.
        """

        return (
            self.get_level_pct()
            >= self.minimum_filling_level_pct
        )

    def dispatch(self, requested_l):
        """
        Remove available juice.

        The future filling controller must check
        can_start_filling() before starting.
        """

        if requested_l < 0:
            raise ValueError(
                "Requested volume cannot be negative."
            )

        dispatched_l = min(
            requested_l,
            self.volume_l
        )

        self.volume_l -= dispatched_l

        self.mass_kg -= (
            dispatched_l * self.juice_density_kg_per_l
        )

        if abs(self.volume_l) < 1e-9:
            self.volume_l = 0.0

        if abs(self.mass_kg) < 1e-9:
            self.mass_kg = 0.0

        self.total_dispatched_l += dispatched_l

        return dispatched_l

    def get_alarms(self):
        """Return currently active level alarms."""

        alarms = []
        level_pct = self.get_level_pct()

        if level_pct <= self.low_level_alarm_pct:
            alarms.append("LOW_TANK_LEVEL")

        if level_pct >= self.high_level_alarm_pct:
            alarms.append("HIGH_TANK_LEVEL")

        return alarms

    def get_status(self):
        """Return tank data for monitoring and export."""

        return {
            "equipment_id": self.equipment_id,
            "capacity_l": self.capacity_l,
            "volume_l": round(self.volume_l, 3),
            "mass_kg": round(self.mass_kg, 3),
            "level_pct": round(
                self.get_level_pct(), 3
            ),
            "available_capacity_l": round(
                self.available_capacity_l(), 3
            ),
            "total_received_l": round(
                self.total_received_l, 3
            ),
            "total_dispatched_l": round(
                self.total_dispatched_l, 3
            ),
            "can_start_filling": self.can_start_filling(),
            "alarms": self.get_alarms()
        }
