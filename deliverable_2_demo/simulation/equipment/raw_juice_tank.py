
class RawJuiceTank:
    """
    TK-01: Raw Apple Juice Storage Tank.

    Tracks liquid volume and mass, inlet/outlet
    transfers, and tank level.

    Units:
        Volume: liters
        Mass: kilograms
        Density: kg/L
    """

    def __init__(self, config, juice_density_kg_per_l):

        self.equipment_id = config["equipment_id"]
        self.capacity_l = float(config["capacity_l"])
        self.volume_l = float(config["initial_volume_l"])
        self.juice_density_kg_per_l = float(
            juice_density_kg_per_l
        )

        # Validate equipment parameters
        if self.capacity_l <= 0:
            raise ValueError(
                "Tank capacity must be greater than zero."
            )

        if self.juice_density_kg_per_l <= 0:
            raise ValueError(
                "Juice density must be greater than zero."
            )

        if not 0 <= self.volume_l <= self.capacity_l:
            raise ValueError(
                "Initial volume must be between zero "
                "and tank capacity."
            )

        # Derive mass from volume and density
        self.mass_kg = (
            self.volume_l * self.juice_density_kg_per_l
        )

        self.total_received_l = 0.0
        self.total_dispatched_l = 0.0

        # Track whether tank is at capacity
        self.is_full = (
            self.volume_l >= self.capacity_l
        )

    def available_capacity_l(self):
        """Return remaining tank space."""

        return max(
            0.0,
            self.capacity_l - self.volume_l
        )

    def receive(self, incoming_l):
        """
        Transfer juice into tank.

        Returns the actual volume accepted.
        """

        if incoming_l < 0:
            raise ValueError(
                "Incoming volume cannot be negative."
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

        self.is_full = (
            self.available_capacity_l() <= 1e-9
        )

        return accepted_l

    def dispatch(self, requested_l):
        """
        Remove available juice from tank.

        Returns the actual volume dispatched.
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

        # Avoid negligible floating-point residue
        if abs(self.volume_l) < 1e-9:
            self.volume_l = 0.0

        if abs(self.mass_kg) < 1e-9:
            self.mass_kg = 0.0

        self.total_dispatched_l += dispatched_l

        self.is_full = False

        return dispatched_l

    def get_level_pct(self):
        """Return tank fill percentage."""

        return (
            self.volume_l / self.capacity_l
        ) * 100.0

    def get_status(self):
        """Return tank readings for the simulation."""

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
            "is_full": self.is_full
        }
