import json
from pathlib import Path
from datetime import datetime, timezone

from simulation.equipment.receiving import AppleReceiving
from simulation.equipment.washer import AppleWasher
from simulation.equipment.crusher import AppleCrusher
from simulation.equipment.press import AppleJuicePress
from simulation.equipment.raw_juice_tank import RawJuiceTank
from simulation.equipment.filter import AppleJuiceFilter
from simulation.equipment.pasteurizer import AppleJuicePasteurizer
from simulation.equipment.processed_juice_tank import ProcessedJuiceTank
from simulation.equipment.filler import AppleJuiceFiller



class AppleJuiceProductionLine: 
    """
    Central controller for the Apple Juice version 2 simulator"""

    VALID_STATES = {"STOPPED", "RUNNING", "PAUSED", "FAULTED"}

    def __init__(self, config_path=None):

        # Locate the project directory
        self.project_dir = Path(__file__).resolve().parent.parent

        if config_path is None:
            config_path = self.project_dir / "config" / "equipment.json"

        # Load the equipment configuration
        with open(config_path, "r", encoding="utf-8") as file:
            self.config = json.load(file)

        #Initialize simulation settings 
        simulation_config = self.config["simulation"]  

        self.product = simulation_config["product"]
        self.time_step = float(simulation_config["time_step_seconds"])
        self.simulation_speed = float(
            simulation_config["simulation_speed"]
        ) 

        self.state = simulation_config["initial_state"]

        if self.state not in self.VALID_STATES:
            raise ValueError(f"Invalid initial state: {self.state}")

        # Track simulation time 
        self.simulation_time_s = 0.0

        # Initialize equipment components
        self.equipment = {
            name: dict(settings)
            for name, settings in self.config.items()
            if name != "simulation"
        }


        # ----------------------------------------
        # RC-01: Apple Receiving
        # ----------------------------------------

        self.receiving = AppleReceiving(
            self.config["receiving"]
        )

        # ----------------------------------------
        # Automatic Apple Replenishment
        # ----------------------------------------

        # Refill when inventory reaches 100 kg
        self.apple_refill_threshold_kg = 100.0

        # Amount of apples delivered per refill
        self.apple_refill_quantity_kg = 400.0

        # Maximum receiving inventory
        self.apple_max_inventory_kg = 1000.0

        # Track apple deliveries
        self.apple_delivery_count = 0
        self.total_apples_delivered_kg = 0.0

        # ----------------------------------------
        # WS-01: Apple Washing
        # ----------------------------------------

        self.washer = AppleWasher(
            self.config["washer"]
        )
 

        # Initialize apple crusher
        self.crusher = AppleCrusher(
        self.config["crusher"]
        )

        # Intermediate material inventories
        self.clean_apples_inventory_kg = 0.0
        self.apple_mash_inventory_kg = 0.0

        # Initialize the apple juice press
        self.press = AppleJuicePress(
            self.config["press"]
        )

        # Initialize the raw juice storage tank
        self.raw_juice_tank = RawJuiceTank(
            config=self.config["raw_juice_tank"],
            juice_density_kg_per_l=self.press.juice_density_kg_per_l
        )


        # Initialize FL-01 juice filtration system
        self.filter = AppleJuiceFilter(
            config=self.config["filter"],
            juice_density_kg_per_l=self.press.juice_density_kg_per_l
        )

        # Temporary filtered juice inventory
        # This will later feed HX-01 pasteurization
        self.filtered_juice_inventory_kg = 0.0
        self.filtered_juice_inventory_l = 0.0

        # Temporary buffer capacity
        # Configurable as part of the final production system
        self.filtered_juice_buffer_capacity_l = 100.0

        # ----------------------------------------
        # Production Line Flow Control
        # ----------------------------------------

        # Maximum desired transfer from TK-01 to FL-01
        self.raw_juice_filter_flow_lpm = 8.0

        # Maximum desired transfer from filtered buffer to HX-01
        self.pasteurizer_feed_flow_lpm = 8.0

        self.raw_juice_min_start_level_pct = 5.0

        self.raw_juice_filter_enabled = False

        # ----------------------------------------
        # TK-01 Accumulation Control
        # ----------------------------------------

        # Desired positive tank accumulation during
        # normal filtration operation (L/min)
        self.raw_juice_accumulation_target_lpm = 0.75

        # Maximum tank level before accumulation
        # control stops restricting filtration
        self.raw_juice_target_level_pct = 80.0        

        # ----------------------------------------
        # Fault Injection System
        # ----------------------------------------

        # Dictionary of currently active faults
        self.active_faults = {}

        # ----------------------------------------
        # Supported Equipment Faults
        # ----------------------------------------

        self.supported_faults = {
            # Existing faults
            "FILTER_CLOGGING",
            "PRESS_EFFICIENCY_LOSS",
            "PASTEURIZER_HEATING_FAILURE",
            "RAW_TANK_LEAK",

            # New faults
            "WASHER_FLOW_REDUCTION",
            "CRUSHER_MOTOR_DEGRADATION",
            "PRESS_BLOCKAGE",
            "RAW_TANK_SENSOR_DRIFT"
        }

        # Maximum tank leakage at 100% severity
        self.raw_tank_max_leak_lpm = 60.0
        self.leaked_juice_l = 0.0

        # Isolation valves: None, or the stage number being held.
        # Every transfer at or before that stage is stopped.
        # 0 washer, 1 crusher, 2 press, 3 raw tank/filter, 4 pasteurizer
        self.hold_stage = None

        # Flows measured during the most recent step (used by sensors)
        self.last_step = {}

        # Maximum pasteurizer temperature reduction
        # at 100% severity
        self.pasteurizer_max_temp_loss_c = 20.0

        # ----------------------------------------
        # TK-01: Sensor Drift Configuration
        # ----------------------------------------

        # Maximum positive sensor error in percentage points
        self.raw_tank_max_sensor_drift_pct = 10.0


        # ----------------------------------------
        # HX-01: Pasteurizer
        # ----------------------------------------

        self.pasteurizer = AppleJuicePasteurizer(
            self.config["pasteurizer"]
        )

        # Temporary downstream inventories
        # These will eventually connect to TK-02
        self.qualified_juice_inventory_l = 0.0
        self.qualified_juice_inventory_kg = 0.0

        # Juice that failed the simulated thermal conditions
        self.diverted_juice_inventory_l = 0.0
        self.diverted_juice_inventory_kg = 0.0

        # Shared juice density assumption
        self.juice_density_kg_per_l = (
            self.press.juice_density_kg_per_l
        )


        # ----------------------------------------
        # TK-02: Processed Juice Storage
        # ----------------------------------------

        self.processed_juice_tank = ProcessedJuiceTank(
            config=self.config["processed_juice_tank"],
            juice_density_kg_per_l=self.juice_density_kg_per_l
        )

        # ----------------------------------------
        # FM-01: Bottle Filling Station
        # ----------------------------------------

        self.filler = AppleJuiceFiller(
            self.config["filler"]
        )

        # Bottled product inventories
        # These represent juice removed from TK-02.
        self.accepted_bottled_juice_kg = 0.0
        self.rejected_bottled_juice_kg = 0.0


        # ----------------------------------------
        # 6. TK-02 -> FM-01 Bottle Filling
        # ----------------------------------------
        
        # Check minimum tank level and bottle availability.
        filling_permitted = (
            self.processed_juice_tank.can_start_filling()
            and self.filler.bottle_supply_enabled
        )

    
        # Keep track of the system events
        self.events = []

    def log_event(self, event_type, message):
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "simulation_time_s": self.simulation_time_s,
            "event_type": event_type,
            "message": message,
        }

        self.events.append(event)
        return event

    def start(self):
        if self.state == "FAULTED":
            self.log_event("START_BLOCKED", "Cannot start production line while in FAULTED state.")
            return False

        if self.state =="RUNNING":
            return False

        self.state ="RUNNING"
        self.log_event("START", "Production line started")
        return True

    def stop(self):
        if self.state == "STOPPED":
            return False

        self.raw_juice_filter_enabled = False

        self.state = "STOPPED"
        self.log_event("STOP", "Production line stopped")
        return True


    # ----------------------------------------
    # RC-01: Automatic Apple Replenishment
    # ----------------------------------------

    def replenish_apples(self):
        """
        Replenish apple inventory when stock reaches
        the configured minimum threshold.
        """

        current_inventory = self.receiving.inventory_kg

        # Do not replenish if sufficient apples remain
        if current_inventory > self.apple_refill_threshold_kg:
            return 0.0

        # Calculate available receiving storage
        available_space = max(
            0.0,
            self.apple_max_inventory_kg - current_inventory
        )

        # Determine quantity that can be delivered
        delivered_kg = min(
            self.apple_refill_quantity_kg,
            available_space
        )

        if delivered_kg <= 0:
            return 0.0

        # Add apples to receiving inventory
        self.receiving.inventory_kg += delivered_kg

        # Track deliveries
        self.apple_delivery_count += 1
        self.total_apples_delivered_kg += delivered_kg

        # Record delivery event
        self.log_event(
            "APPLE_DELIVERY",
            f"Received {delivered_kg:.1f} kg of apples"
        )

        return delivered_kg


    def inject_fault(self, fault_code, severity=0.5):
        """
        Activate a simulated equipment fault.

        Supported degradation levels:
            0.00 = 0%   (No degradation)
            0.25 = 25%  (Minor degradation)
            0.50 = 50%  (Moderate degradation)
            0.75 = 75%  (Severe degradation)
            1.00 = 100% (Complete failure)
        """

        if fault_code not in self.supported_faults:
            raise ValueError(
                f"Unsupported fault: {fault_code}"
            )

        # Allowed fault severity levels
        allowed_severities = {
            0.00,
            0.10,
            0.25,
            0.50,
            0.75,
            1.00
        }

        if (
            isinstance(severity, bool)
            or not isinstance(severity, (int, float))
            or severity not in allowed_severities
        ):
            raise ValueError(
                "Severity must be one of: "
                "0.00, 0.10, 0.25, 0.50, 0.75, 1.00"
            )

        self.active_faults[fault_code] = float(severity)

        self.log_event(
            "FAULT_INJECTED",
            f"{fault_code} activated at "
            f"{severity * 100:.0f}% severity"
        )

        return True

    def clear_fault(self, fault_code):
        """
        Remove an active equipment fault.

        Returns:
            True if the fault was cleared.
            False if the fault was not active.
        """

        if fault_code not in self.active_faults:
            return False

        # Remove the fault from active tracking
        del self.active_faults[fault_code]

        # Record the event
        self.log_event(
            "FAULT_CLEARED",
            f"{fault_code} cleared"
        )

        return True


    def pause(self):
        if self.state != "RUNNING":
            return False

        self.state = "PAUSED"
        self.log_event("PAUSE", "Production line paused")
        return True


    def update(self):
        """
        Advance the production line by one simulation step.

        Process:
        Receiving -> Washing -> Crushing -> Mash Inventory
        """

        if self.state != "RUNNING":
            return

        dt = self.time_step

        # ----------------------------------------
        # Automatic Apple Inventory Replenishment
        # ----------------------------------------

        self.replenish_apples()

        # ----------------------------------------
        # 1. Receiving -> Washing
        # ----------------------------------------

        receiving_capacity_kg = (
            self.receiving.capacity_kg_per_hour
            * dt / 3600.0
        )

        washer_capacity_kg = (
            self.washer.capacity_kg_per_hour
            * dt / 3600.0
        )

        # ----------------------------------------
        # WS-01: Washer Flow Reduction Fault
        # ----------------------------------------

        washer_fault_severity = self.active_faults.get(
            "WASHER_FLOW_REDUCTION",
            0.0
        )

        washer_capacity_kg *= (1.0 - washer_fault_severity)

        if self._held(0):
            washer_capacity_kg = 0.0


        requested_kg = min(
            receiving_capacity_kg,
            washer_capacity_kg
        )

        incoming_apples_kg = self.receiving.dispatch(
            requested_kg
        )

        washing_result = self.washer.process(
            incoming_apples_kg,
            dt
        )

        # Store clean apples
        self.clean_apples_inventory_kg += (
            washing_result["clean_apples_kg"]
        )

        # ----------------------------------------
        # 2. Clean Apples -> Crusher
        # ----------------------------------------

        # ----------------------------------------
        # CR-01: Crusher Motor Degradation Fault
        # ----------------------------------------

        crusher_fault_severity = self.active_faults.get(
            "CRUSHER_MOTOR_DEGRADATION",
            0.0
        )

        crusher_result = self.crusher.process(
            incoming_kg=(0.0 if self._held(1) else self.clean_apples_inventory_kg),
            time_step_s=dt,
            degradation=crusher_fault_severity
        )

        # Remove only the mass actually processed
        self.clean_apples_inventory_kg -= (
            crusher_result["processed_kg"]
        )

        # Store resulting apple mash
        self.apple_mash_inventory_kg += (
            crusher_result["mash_kg"]
        )

        # Clean up tiny floating-point residue
        self.clean_apples_inventory_kg = max(
            0.0,
            self.clean_apples_inventory_kg
        )

        # ----------------------------------------
        # 3. Apple Mash -> Press -> TK-01
        # ----------------------------------------

        # Determine remaining raw juice tank capacity
        available_tank_l = (
            self.raw_juice_tank.available_capacity_l()
        )

        # Convert available liquid storage into the
        # maximum mass of mash we can safely process
        max_mash_from_storage_kg = (
            available_tank_l
            * self.press.juice_density_kg_per_l
            / self.press.juice_yield_fraction
        )

        # Limit incoming mash based on tank capacity
        permitted_mash_kg = min(
            self.apple_mash_inventory_kg,
            max_mash_from_storage_kg
        )

        # ----------------------------------------
        # PR-01: Press Efficiency Loss Fault
        # ----------------------------------------

        press_fault_severity = self.active_faults.get(
            "PRESS_EFFICIENCY_LOSS",
            0.0
        )

        # Save normal juice extraction efficiency
        normal_juice_yield = (
            self.press.juice_yield_fraction
        )

        # Reduce extraction efficiency during fault
        effective_juice_yield = (
            normal_juice_yield
            * (1.0 - press_fault_severity)
        )

        # ----------------------------------------
        # PR-01: Press Efficiency Loss Fault
        # ----------------------------------------

        # Determine active press fault severity
        press_fault_severity = self.active_faults.get(
            "PRESS_EFFICIENCY_LOSS",
            0.0
        )

        # Store the normal extraction efficiency
        normal_juice_yield = self.press.juice_yield_fraction

        # Calculate degraded extraction efficiency
        effective_juice_yield = (
            normal_juice_yield * (1.0 - press_fault_severity)
        )

        # ----------------------------------------
        # PR-01: Press Blockage Fault
        # ----------------------------------------

        press_blockage_severity = self.active_faults.get(
            "PRESS_BLOCKAGE",
            0.0
        )

        # Temporarily apply degraded efficiency
        try:
            self.press.juice_yield_fraction = effective_juice_yield

            # Process apple mash using degraded yield
            press_result = self.press.process(
                incoming_kg=(0.0 if self._held(2) else permitted_mash_kg),
                time_step_s=dt,
                blockage=press_blockage_severity
            )

        finally:
            # Restore original press configuration
            self.press.juice_yield_fraction = normal_juice_yield



        # Remove mash actually processed
        self.apple_mash_inventory_kg -= (
            press_result["processed_kg"]
        )

        # Transfer extracted juice into TK-01
        accepted_l = self.raw_juice_tank.receive(
            press_result["juice_l"]
        )

        # Measure actual juice entering TK-01
        tank_inflow_l = accepted_l

        # Verify that no produced juice was discarded
        if abs(accepted_l - press_result["juice_l"]) > 1e-8:
            raise RuntimeError(
                "Tank failed to accept all press output."
            )

        # Prevent floating-point residue
        if abs(self.apple_mash_inventory_kg) < 1e-9:
            self.apple_mash_inventory_kg = 0.0

        # ----------------------------------------
        # 4. TK-01 -> FL-01 -> Filtered Juice Buffer
        # ----------------------------------------

        # Determine available filtered juice storage
        available_filtered_l = max(
            0.0,
            self.filtered_juice_buffer_capacity_l
            - self.filtered_juice_inventory_l
        )

        # Recovery factor of the filtration process
        recovery = self.filter.recovery_fraction

        # Calculate maximum raw juice we can process
        # without exceeding filtered buffer capacity
        if recovery > 0:
            max_input_from_buffer_l = (
                available_filtered_l / recovery
            )
        else:
            max_input_from_buffer_l = 0.0

        # Determine equipment capacity for this step
        filter_equipment_capacity_l = (
            self.filter.capacity_l_per_min
            * dt / 60.0
        )

        # Determine desired operating flow
        filter_target_flow_l = (
            self.raw_juice_filter_flow_lpm
            * dt / 60.0
        )

        # Use the smaller of the two limits
        filter_capacity_this_step_l = min(
            filter_equipment_capacity_l,
            filter_target_flow_l
        )

        # ----------------------------------------
        # FL-01: Filter Clogging Fault
        # ----------------------------------------

        # Get current fault severity (0.0 if inactive)
        filter_clogging_severity = self.active_faults.get(
            "FILTER_CLOGGING",
            0.0
        )

        # Reduce filtration capacity according to severity
        filter_capacity_this_step_l *= (
            1.0 - filter_clogging_severity
        )


        # ----------------------------------------
        # TK-01 Minimum Startup Level
        # ----------------------------------------

        # Enable filtration when TK-01 reaches 10%
        if (
            not self.raw_juice_filter_enabled
            and self.raw_juice_tank.get_level_pct()
            >= self.raw_juice_min_start_level_pct
        ):
            self.raw_juice_filter_enabled = True

        # ----------------------------------------
        # TK-01 Dynamic Accumulation Control
        # ----------------------------------------

        if self.raw_juice_filter_enabled:

            tank_level_pct = (
                self.raw_juice_tank.get_level_pct()
            )

            if (
                tank_level_pct
                < self.raw_juice_target_level_pct
            ):

                # Convert desired accumulation rate into
                # volume retained during this update
                accumulation_target_l = (
                    self.raw_juice_accumulation_target_lpm
                    * dt / 60.0
                )

                # Keep downstream flow slightly below
                # the volume received from the press
                allowed_outflow_l = max(
                    0.0,
                    tank_inflow_l - accumulation_target_l
                )

            else:

                # At target level, allow normal filtration
                allowed_outflow_l = (
                    filter_capacity_this_step_l
                )

            requested_filter_l = min(
                self.raw_juice_tank.volume_l,
                filter_capacity_this_step_l,
                max_input_from_buffer_l,
                allowed_outflow_l
            )

        else:
            requested_filter_l = 0.0

        # Clogging restricts whatever flow was being requested
        requested_filter_l = min(
            requested_filter_l,
            min(self.raw_juice_tank.volume_l, tank_inflow_l
                if self.raw_juice_tank.get_level_pct() < self.raw_juice_target_level_pct
                else filter_capacity_this_step_l)
        )
        if filter_clogging_severity:
            requested_filter_l *= (1.0 - filter_clogging_severity)
        if self._held(3):
            requested_filter_l = 0.0

        # Process raw juice through FL-01
        filter_result = self.filter.process(
            incoming_l=requested_filter_l,
            time_step_s=dt
        )

        # Remove only the volume actually processed
        dispatched_l = self.raw_juice_tank.dispatch(
            filter_result["processed_l"]
        )

        # ----------------------------------------
        # FL-01 Fault Diagnostics
        # ----------------------------------------

        actual_filter_flow_lpm = (
            dispatched_l / dt * 60.0
            if dt > 0 else 0.0
        )

        # Ensure the tank and filter agree on transfer
        if abs(
            dispatched_l - filter_result["processed_l"]
        ) > 1e-8:
            raise RuntimeError(
                "Raw juice tank transfer does not match filter input."
            )

        # Accumulate filtered product mass and volume
        self.filtered_juice_inventory_kg += (
            filter_result["filtered_kg"]
        )

        self.filtered_juice_inventory_l += (
            filter_result["filtered_l"]
        )

        # ----------------------------------------
        # 5. Filtered Juice -> HX-01 -> TK-02
        # ----------------------------------------

        # ----------------------------------------
        # HX-01: Pasteurizer Heating Failure
        # ----------------------------------------

        heating_fault_severity = self.active_faults.get(
            "PASTEURIZER_HEATING_FAILURE",
            0.0
        )

        # Normal operating temperature
        normal_temperature_c = (
            self.pasteurizer.nominal_process_temperature_c
        )

        # Simulate a reduction in heating performance
        temperature_loss_c = (
            self.pasteurizer_max_temp_loss_c
            * heating_fault_severity
        )

        process_temperature_c = (
            normal_temperature_c - temperature_loss_c
        )


        # Available space in TK-02
        available_tank_l = (
            self.processed_juice_tank.available_capacity_l()
        )

        # Reserve room for liquid already in HX-01
        in_process_l = self.pasteurizer.get_in_process_l()

        # Limit additional product entering the pasteurizer
        available_for_new_input_l = max(
            0.0,
            available_tank_l - in_process_l
        )

        # Desired pasteurizer feed volume this step
        pasteurizer_feed_limit_l = (
            self.pasteurizer_feed_flow_lpm
            * dt / 60.0
        )

        # Limit flow into HX-01
        requested_pasteurization_l = min(
            self.filtered_juice_inventory_l,
            available_for_new_input_l,
            pasteurizer_feed_limit_l
        )

        if self._held(4):
            requested_pasteurization_l = 0.0

        # TK-01 leak: juice is lost from the tank itself
        leak_l = self.raw_juice_tank.dispatch(
            self.raw_tank_max_leak_lpm
            * self.active_faults.get("RAW_TANK_LEAK", 0.0) * dt / 60.0
        )
        self.leaked_juice_l += leak_l

        # Advance HX-01 and process available input
        pasteurizer_result = self.pasteurizer.process(
            incoming_l=requested_pasteurization_l,
            time_step_s=dt,
            temperature_c=process_temperature_c
        )

        # Remove accepted juice from filtered buffer
        accepted_l = pasteurizer_result["accepted_l"]

        self.filtered_juice_inventory_l -= accepted_l
        self.filtered_juice_inventory_kg -= (
            accepted_l * self.juice_density_kg_per_l
        )

        # ----------------------------------------
        # Qualified Juice -> TK-02
        # ----------------------------------------

        qualified_l = pasteurizer_result["qualified_l"]

        tank_accepted_l = self.processed_juice_tank.receive(
            incoming_l=qualified_l,
            qualified=True
        )

        # All qualified product must be accepted
        if abs(tank_accepted_l - qualified_l) > 1e-8:
            raise RuntimeError(
                "TK-02 could not accept all qualified juice."
            )

        # ----------------------------------------
        # Diverted Juice -> Separate Inventory
        # ----------------------------------------

        diverted_l = pasteurizer_result["diverted_l"]

        self.diverted_juice_inventory_l += diverted_l
        self.diverted_juice_inventory_kg += (
            diverted_l * self.juice_density_kg_per_l
        )

        # Clean tiny numerical residue
        if abs(self.filtered_juice_inventory_l) < 1e-9:
            self.filtered_juice_inventory_l = 0.0

        if abs(self.filtered_juice_inventory_kg) < 1e-9:
            self.filtered_juice_inventory_kg = 0.0


        # Check the minimum tank level and
        # whether empty bottles are available.
        filling_permitted = (
            self.processed_juice_tank.can_start_filling()
            and self.filler.bottle_supply_enabled
        )

        # ----------------------------------------
        # 6. TK-02 -> FM-01 Bottle Filling
        # ----------------------------------------

        if not self.filler.bottle_supply_enabled:
            self.filler.state = "NO_BOTTLES"
            self.filler.bottle_present = False

        elif not self.processed_juice_tank.can_start_filling():
            self.filler.state = "WAITING_FOR_JUICE"
            self.filler.bottle_present = False

        else:
            # Bottle supply and tank level are both sufficient.
            fill_result = self.filler.update(
                time_step_s=dt,
                available_juice_l=self.processed_juice_tank.volume_l
            )

            if fill_result["bottle_completed"]:
                requested_l = fill_result["used_l"]

                dispatched_l = self.processed_juice_tank.dispatch(
                    requested_l
                )

                if abs(dispatched_l - requested_l) > 1e-8:
                    raise RuntimeError(
                        "Bottle fill volume does not match "
                        "TK-02 liquid withdrawal."
                    )

                bottled_mass_kg = (
                    dispatched_l * self.juice_density_kg_per_l
                )

                if fill_result["bottle_accepted"]:
                    self.accepted_bottled_juice_kg += bottled_mass_kg

                elif fill_result["bottle_rejected"]:
                    self.rejected_bottled_juice_kg += bottled_mass_kg
        
        self.last_step = {
            "washer_kg": incoming_apples_kg,
            "crusher_kg": crusher_result["processed_kg"],
            "press_kg": press_result["processed_kg"],
            "press_juice_kg": press_result["juice_kg"],
            "tank_in_l": tank_inflow_l,
            "tank_out_l": filter_result["processed_l"],
            "temperature_c": process_temperature_c,
        }

        self.simulation_time_s += dt

    def _held(self, stage):
        return self.hold_stage is not None and stage <= self.hold_stage
        
    def get_status(self):
        """
        Return the current production line status,
        including equipment and material inventories.
        """
        # ----------------------------------------
        # TK-01: Raw Tank Sensor Drift
        # ----------------------------------------

        raw_tank_status = self.raw_juice_tank.get_status().copy()

        # The actual physical tank level
        actual_level_pct = self.raw_juice_tank.get_level_pct()

        # Get the active fault severity
        sensor_drift_severity = self.active_faults.get(
            "RAW_TANK_SENSOR_DRIFT",
            0.0
        )

        # Calculate the sensor error
        sensor_bias_pct = (
            self.raw_tank_max_sensor_drift_pct
            * sensor_drift_severity
        )

        # Simulate the inaccurate sensor reading
        reported_level_pct = max(
            0.0,
            min(100.0, actual_level_pct + sensor_bias_pct)
        )

        # Preserve actual level for debugging and validation
        raw_tank_status["actual_level_pct"] = round(
            actual_level_pct, 3
        )

        # Update the reading sent to Node-RED
        raw_tank_status["level_pct"] = round(
            reported_level_pct, 3
        )

        # Report whether sensor drift is active
        raw_tank_status["sensor_fault_active"] = (
            sensor_drift_severity > 0.0
        )

        return {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),

            "product": self.product,
            "state": self.state,
            "simulation_time_s": self.simulation_time_s,

            "equipment_count": len(self.equipment),

            "equipment_ids": [
                settings["equipment_id"]
                for settings in self.equipment.values()
            ],

            "event_count": len(self.events),

            # ----------------------------------------
            # Fault Detection and AI Training Data
            # ----------------------------------------

            "fault_active": len(self.active_faults) > 0,

            "fault_count": len(self.active_faults),

            "active_fault_codes": list(
                self.active_faults.keys()
            ),

            "active_faults": self.active_faults.copy(),

            "hold_stage": self.hold_stage,
            "leaked_juice_l": round(self.leaked_juice_l, 3),

            # Receiving and washing
            "receiving": self.receiving.get_status(),

            "apple_delivery_count": self.apple_delivery_count,

            "total_apples_delivered_kg": round(
                self.total_apples_delivered_kg, 3
            ),


            "washer": self.washer.get_status(),

            # Crusher
            "crusher": self.crusher.get_status(),

            # Intermediate inventories
            "clean_apples_inventory_kg": round(
                self.clean_apples_inventory_kg, 3
            ),

            "apple_mash_inventory_kg": round(
                self.apple_mash_inventory_kg, 3
            ),
            # Press equipment readings
            "press": self.press.get_status(),

            "raw_juice_tank": raw_tank_status,

            "raw_juice_inventory_kg": round(
            self.raw_juice_tank.mass_kg, 3
            ),

            "raw_juice_inventory_l": round(
            self.raw_juice_tank.volume_l, 3
            ),

            "filter": self.filter.get_status(),

            "filtered_juice_inventory_kg": round(
                self.filtered_juice_inventory_kg, 3
            ),

            "filtered_juice_inventory_l": round(
                self.filtered_juice_inventory_l, 3
            ),

            "filtered_juice_buffer_capacity_l": (
                self.filtered_juice_buffer_capacity_l
            ),
            
            "pasteurizer": self.pasteurizer.get_status(),

            # Processed juice tank
            "processed_juice_tank": (
                self.processed_juice_tank.get_status()
            ),

            # Compatibility aliases for future dashboard work
            "qualified_juice_inventory_l": round(
                self.processed_juice_tank.volume_l, 3
            ),

            "qualified_juice_inventory_kg": round(
                self.processed_juice_tank.mass_kg, 3
            ),

            "diverted_juice_inventory_l": round(
                self.diverted_juice_inventory_l, 3
            ),

            "diverted_juice_inventory_kg": round(
                self.diverted_juice_inventory_kg, 3
            ),
                    "filler": self.filler.get_status(),

            "accepted_bottled_juice_kg": round(
                self.accepted_bottled_juice_kg, 3
            ),

            "rejected_bottled_juice_kg": round(
                self.rejected_bottled_juice_kg, 3
            ),

            "bottles_completed": self.filler.bottles_completed,

            "bottles_accepted": self.filler.bottles_accepted,

            "bottles_rejected": self.filler.bottles_rejected,
        }