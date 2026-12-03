import argparse 
import json
import math
import random
import time 

from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass
class Config:

    # Storage tank
    tank_capacity_1: float = 1000.0 
    starting_tank_1: float = 800.0

    #bottling specs 
    bottle_target_ml: float = 500.0
    fill_tolerance_ml: float = 10.0

    # Automatic tank replenishment
    refill_rate_lpm: float = 8.0
    refill_start_pct: float = 30.0
    refill_stop_pct: float = 80.0

    #Pump and pipeline
    pump_speed_pct: float = 70.0 
    nominal_flow_lpm: float = 12.0
    nominal_pressure_bar: float = 3.0

    # Alarm threshold
    low_pressure_bar: float = 2.2

    #simulation timing
    tick_seconds: float = 0.1 
    bottle_position_seconds: float = 1.0
    bottle_depart_seconds: float = 0.8

    # Measurement Variability
    sensor_noise_fraction: float = .005

class AppleJuiceLine:
    def __init__(self, config=None, seed=None):
        #Simulation settings
        self.cfg = config or Config()
        #random number generator for sensors
        self.rng = random.Random(seed)
        #simulation clock
        self.time_s = 0.0

        #Storage Tank
        self.tank_1 = self.cfg.starting_tank_1
        
        #Track whether the tank is being refilled
        self.refill_active = False 

        #Pump 
        self.pump_speed_pct = self.cfg.pump_speed_pct

        # CURRENT MALFUNCTION
        self.fault = None

        #Filling Process
        self.mode = "WAITING_FOR_BOTTLE"
        self.mode_time_s = 0.0

        #Current Bottle 
        self.current_bottle_ml = 0.0
        self.bottle_present = False

        # Valves
        self.isolation_open = True
        self.filling_open = False

        # Production Counters
        self.bottles_completed = 0 
        self.bottles_rejected = 0 
        self.total_dispensed_1 = 0.0 
        self.last_bottle_ml = None

        #Overall Production control
        self.line_enabled = True

    def command(self, name, value=None):
        if name == "inject_fault":
            valid_faults = (
                "pump_degradation",
                "filling_valve_restricted",
                "missing_bottle"
            )

            if value not in valid_faults:
                raise ValueError("Unrecognized Fault")
            self.fault = value

        elif name == "clear_fault":
            self.fault = None

        elif name == "set_pump_speed":
            value = float(value)

            if not 40 <= value <= 90:
                raise ValueError(
                    "Pump must be set to 40-90%"
                )

            self.pump_speed_pct = value

        elif name == "stop":
            self.line_enabled = False

        elif name == "start":
            self.line_enabled = True

        else: 
            raise ValueError(
                f"Unknown command: {name}"
            )

    def _process(self):
        #note: No pressure or flow when the production is disabled
        # if the tank is empty, or the supply valve is closed. 
        if(
            not self.line_enabled
            or self.tank_1 <= 0
            or not self.isolation_open
        ):
            return 0.0, 0.0

        # Pump speed relative to nominal operating speed 
        speed = (
            self.pump_speed_pct
            / self.cfg.pump_speed_pct
        )

        pressure = (
            self.cfg.nominal_pressure_bar
            * speed ** 2
        )

        flow = (
            self.cfg.nominal_flow_lpm
            * speed
        )

        if self.fault == "pump_degradation":
            pressure *= 0.60 
            flow *= 0.65 

        if (
            self.fault == "filling_valve_restricted"
            and self.filling_open
        ):
            flow *= 0.35

        return pressure, flow

    def step(self, dt = None):
        dt = (
            self.cfg.tick_seconds
            if dt is None
            else float(dt)
        )

        if not math.isfinite(dt) or dt <= 0:
            raise ValueError(
                "Step duration must be positive and finite"
            )

        self.time_s += dt 
        self.mode_time_s += dt

        # Temporarily. python controls the filling sequence 
        # EAE will take this as its own sequence

        if not self.line_enabled:
            self.filling_open = False 

        elif self.mode == "WAITING_FOR_BOTTLE":
            self.filling_open = False 

            if (
                self.mode_time_s >= 
                self.cfg.bottle_position_seconds
                and self.fault != "missing_bottle"
            ):
                self.bottle_present = True
                self.current_bottle_ml = 0.0
                self.mode = "FILLING"
                self.mode_time_s = 0.0

        elif self.mode == "FILLING":

            pressure, _ = self._process()

            self.filling_open = bool(
                self.bottle_present
                and pressure >= self.cfg.low_pressure_bar
            )

            if (
                self.current_bottle_ml >= 
                self.cfg.bottle_target_ml
            ):
                self.filling_open = False
                self.mode = "DEPARTING"
                self.mode_time_s = 0.0

                self.last_bottle_ml = (
                    self.current_bottle_ml
                )

                self.bottles_completed += 1

                if abs(
                    self.current_bottle_ml
                    - self.cfg.bottle_target_ml
                ) > self.cfg.fill_tolerance_ml:
                    self.bottles_rejected += 1

        elif self.mode == "DEPARTING": 

            self.filling_open = False

            if ( 
                self.mode_time_s >= 
                self.cfg.bottle_depart_seconds
            ):
                self.bottle_present = False
                self.mode = "WAITING_FOR_BOTTLE"
                self.mode_time_s = 0.0

        ## Calculate the current process measurements

        pressure, availabl_flow_lpm = self._process()

        # Flow only reaches the bottle when Valve 2 is open
        actual_flow_lpm = (
            availabl_flow_lpm
            if self.filling_open
            else 0.0
        )


        # Calculate volume dispensed (liters)
        dispensed_1 = min(
            self.tank_1,
            actual_flow_lpm * dt / 60.0
        )

        # Update tank volume
        self.tank_1 = max(
            0.0,
            self.tank_1 - dispensed_1
        )

        # Calculate current tank percentage
        current_tank_pct = (
            self.tank_1 / self.cfg.tank_capacity_1
        ) * 100

        # Start refilling when tank reaches 30%
        if current_tank_pct <= self.cfg.refill_start_pct:
            self.refill_active = True

        # Stop refilling when tank reaches 80%
        elif current_tank_pct >= self.cfg.refill_stop_pct:
            self.refill_active = False

        # Gradually replenish the storage tank
        if self.refill_active:
            refill_l = self.cfg.refill_rate_lpm * dt / 60.0

            self.tank_1 = min(
                self.cfg.tank_capacity_1,
                self.tank_1 + refill_l
            )


        # Track total apple juice dispensed
        self.total_dispensed_1 += dispensed_1

        # Update current bottle volume (mL)
        self.current_bottle_ml += dispensed_1 * 1000

        # Calculate current tank level percentage
        tank_level_pct = (
            self.tank_1 / self.cfg.tank_capacity_1
        ) * 100

        # Simulated pressure sensor measurement
        measured_pressure = max(
            0.0,
            pressure + self.rng.gauss(
                0,
                self.cfg.sensor_noise_fraction
                * max(pressure, 0.01)
            )
        )

        measured_flow = max(
            0.0,
            actual_flow_lpm + (
                self.rng.gauss(
                    0,
                    self.cfg.sensor_noise_fraction
                    * actual_flow_lpm
                )
                if actual_flow_lpm > 0 
                else 0
            )
        )

        # Alarm Detection 
        alarms = []

        if (
            self.line_enabled
            and pressure < self.cfg.low_pressure_bar
        ):
            alarms.append("LOW_PRESSURE")

        if (
            self.tank_1 / self.cfg.tank_capacity_1
            < 0.1
        ):
            alarms.append("LOW_TANK_LEVEL")

        if self.fault == "missing_bottle":
            alarms.append("BOTTLE_NOT_DETECTED")

        if self.fault == "filling_valve_restricted":
            alarms.append("FILLING_VALVE_RESTRICTED")

        ## Return Data for Node-RED integration

        return {
            "timestamp_utc": datetime.now(
                timezone.utc
            ).isoformat(),

            "simulation_time_s" : round(
                self.time_s, 2
            ),

            "product": "apple juice", 

            "state": (
                self.mode
                if self.line_enabled
                else "STOPPED"
            ),

            "tank_level_pct": round(
                tank_level_pct, 2
            ), 

            "tank_volume_1": round(
                self.tank_1, 3
            ),

            "refill_active": self.refill_active,

            "pump_speed_pct": round(
                self.pump_speed_pct, 1
            ),

            "pump_running": (
                self.line_enabled and pressure > 0
            ),

            "isolation_valve_open": self.isolation_open,
            "filling_valve_open": self.filling_open,

            "pressure_bar": round(
                measured_pressure, 3
            ),

            "flow_lpm": round(
                measured_flow, 3
            ),

            "bottle_present": self.bottle_present,

            "bottle_fill_ml": round(
                self.current_bottle_ml, 1
            ), 

            "last_completed_fill_ml": (
                None
                if self.last_bottle_ml is None 
                else round(self.last_bottle_ml, 1)
            ),
            "bottles_completed": self.bottles_completed,
            "bottles_rejected": self.bottles_rejected, 
            "fault": self.fault,
            "alarms": alarms,
        }

def main():
    parser = argparse.ArgumentParser(
        description="Apple Juice production line simulator"
    )

    parser.add_argument(
        "--steps",
        type=int,
        default=300,
        help="Number of Simulation Steps"
    )

    parser.add_argument(
        "--realtime",
        action="store_true",
        help="Sleep between samples"
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional repeatable sensor noise"
    )

    parser.add_argument(
        "--fault-at",
        type=int,
        default=None,
        help="Step to inject a fault"
    )

    parser.add_argument(
        "--fault",
        choices=(
            "pump_degradation",
            "filling_valve_restricted",
            "missing_bottle"
        ),
        default="pump_degradation"
    )

    parser.add_argument(
        "--clear-at",
        type=int,
        default=None,
        help="Step to clear injected fault"
    )

    args = parser.parse_args()

    line = AppleJuiceLine(seed=args.seed)

    try: 
        for i in range(args.steps):

            if i == args.fault_at:
                line.command(
                    "inject_fault",
                    args.fault
                )

            if i == args.clear_at:
                line.command("clear_fault")

            print(
                json.dumps(line.step()),
                flush=True
            )

            if args.realtime:
                time.sleep(line.cfg.tick_seconds)
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()