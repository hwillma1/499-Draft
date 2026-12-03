
class AppleJuiceFiller:
    """
    FM-01: Apple Juice Bottle Filling Station.

    Simplified single-station, discrete-cycle model.

    The production controller is responsible for
    supplying juice from TK-02.

    Volume units:
        Bottle fills: milliliters
        Tank transfers: liters
    """

    def __init__(self, config):

        self.equipment_id = config["equipment_id"]

        self.bottle_size_ml = float(
            config["bottle_size_ml"]
        )

        self.bottles_per_min = float(
            config["bottles_per_min"]
        )

        self.fill_tolerance_ml = float(
            config["fill_tolerance_ml"]
        )

        self.fill_bias_ml = float(
            config["fill_bias_ml"]
        )

        self.bottle_supply_enabled = bool(
            config["bottle_supply_enabled"]
        )

        # Validate equipment configuration
        if self.bottle_size_ml <= 0:
            raise ValueError(
                "Bottle size must be positive."
            )

        if self.bottles_per_min <= 0:
            raise ValueError(
                "Filling rate must be positive."
            )

        if self.fill_tolerance_ml < 0:
            raise ValueError(
                "Fill tolerance cannot be negative."
            )

        if (
            self.bottle_size_ml + self.fill_bias_ml
        ) <= 0:
            raise ValueError(
                "Configured fill volume must be positive."
            )

        # Cycle duration
        self.cycle_time_s = (
            60.0 / self.bottles_per_min
        )

        # Operating state
        self.state = "IDLE"
        self.elapsed_cycle_s = 0.0
        self.bottle_present = False

        # Production counters
        self.bottles_completed = 0
        self.bottles_accepted = 0
        self.bottles_rejected = 0

        # Material accounting
        self.total_dispensed_ml = 0.0
        self.total_accepted_ml = 0.0
        self.total_rejected_ml = 0.0

        # Individual bottle records
        self.bottle_records = []

    def required_fill_ml(self):
        """
        Actual amount dispensed per bottle under
        the configured systematic fill bias.
        """
        return (
            self.bottle_size_ml + self.fill_bias_ml
        )

    def required_fill_l(self):
        return self.required_fill_ml() / 1000.0

    def update(self, time_step_s, available_juice_l):
        """
        Advance the filling machine one time step.

        A completed bottle is reported only when
        enough juice was made available.

        The caller must withdraw result['used_l']
        from TK-02 exactly once.

        Returns a dictionary of cycle results.
        """

        if time_step_s <= 0:
            raise ValueError(
                "Time step must be positive."
            )

        if available_juice_l < 0:
            raise ValueError(
                "Available juice cannot be negative."
            )

        result = {
            "used_l": 0.0,
            "bottle_completed": False,
            "bottle_accepted": False,
            "bottle_rejected": False,
            "reason": None
        }

        if not self.bottle_supply_enabled:
            self.state = "NO_BOTTLES"
            self.bottle_present = False
            return result

        self.bottle_present = True

        # Prevent bottle completion without juice
        if available_juice_l + 1e-9 < self.required_fill_l():
            self.state = "WAITING_FOR_JUICE"
            return result

        self.state = "FILLING"
        self.elapsed_cycle_s += time_step_s

        # Bottle has not completed its cycle
        if self.elapsed_cycle_s + 1e-9 < self.cycle_time_s:
            return result

        # Complete one bottle per update at most.
        # Remaining elapsed time is retained.
        self.elapsed_cycle_s -= self.cycle_time_s

        actual_fill_ml = self.required_fill_ml()
        used_l = actual_fill_ml / 1000.0

        fill_error_ml = (
            actual_fill_ml - self.bottle_size_ml
        )

        accepted = (
            abs(fill_error_ml) <= self.fill_tolerance_ml
        )

        self.bottles_completed += 1
        self.total_dispensed_ml += actual_fill_ml

        if accepted:
            self.bottles_accepted += 1
            self.total_accepted_ml += actual_fill_ml
        else:
            self.bottles_rejected += 1
            self.total_rejected_ml += actual_fill_ml

        bottle_record = {
            "bottle_id": self.bottles_completed,
            "target_fill_ml": self.bottle_size_ml,
            "actual_fill_ml": actual_fill_ml,
            "fill_error_ml": fill_error_ml,
            "accepted": accepted,
            "rejection_reason": (
                None if accepted else "FILL_OUT_OF_TOLERANCE"
            )
        }

        self.bottle_records.append(bottle_record)

        self.state = "IDLE"
        self.bottle_present = False

        result["used_l"] = used_l
        result["bottle_completed"] = True
        result["bottle_accepted"] = accepted
        result["bottle_rejected"] = not accepted
        result["reason"] = bottle_record["rejection_reason"]

        return result

    def get_status(self):
        """
        Return machine data for monitoring and export.
        """

        return {
            "equipment_id": self.equipment_id,
            "state": self.state,
            "bottle_present": self.bottle_present,
            "bottle_size_ml": self.bottle_size_ml,
            "cycle_time_s": round(self.cycle_time_s, 3),
            "fill_bias_ml": self.fill_bias_ml,
            "bottles_completed": self.bottles_completed,
            "bottles_accepted": self.bottles_accepted,
            "bottles_rejected": self.bottles_rejected,
            "total_dispensed_ml": round(
                self.total_dispensed_ml, 3
            ),
            "total_accepted_ml": round(
                self.total_accepted_ml, 3
            ),
            "total_rejected_ml": round(
                self.total_rejected_ml, 3
            )
        }
