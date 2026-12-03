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

        self.receiving = AppleReceiving(
            self.config["receiving"]
        )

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

        self.state = "STOPPED"
        self.log_event("STOP", "Production line stopped")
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

        crusher_result = self.crusher.process(
            incoming_kg=self.clean_apples_inventory_kg,
            time_step_s=dt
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

        # Process only permitted mash
        press_result = self.press.process(
            incoming_kg=permitted_mash_kg,
            time_step_s=dt
        )

        # Remove mash actually processed
        self.apple_mash_inventory_kg -= (
            press_result["processed_kg"]
        )

        # Transfer extracted juice into TK-01
        accepted_l = self.raw_juice_tank.receive(
            press_result["juice_l"]
        )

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

        # Determine flow limited by equipment capacity
        filter_capacity_this_step_l = (
            self.filter.capacity_l_per_min
            * dt / 60.0
        )

        # Never request more juice than TK-01 contains
        requested_filter_l = min(
            self.raw_juice_tank.volume_l,
            filter_capacity_this_step_l,
            max_input_from_buffer_l
        )

        # Process raw juice through FL-01
        filter_result = self.filter.process(
            incoming_l=requested_filter_l,
            time_step_s=dt
        )

        # Remove only the volume actually processed
        dispatched_l = self.raw_juice_tank.dispatch(
            filter_result["processed_l"]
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

        process_temperature_c = (
            self.pasteurizer.nominal_process_temperature_c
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

        requested_pasteurization_l = min(
            self.filtered_juice_inventory_l,
            available_for_new_input_l
        )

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
        
        self.simulation_time_s += dt
        
    def get_status(self):
        """
        Return the current production line status,
        including equipment and material inventories.
        """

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

            # Receiving and washing
            "receiving": self.receiving.get_status(),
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

            "raw_juice_tank": self.raw_juice_tank.get_status(),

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