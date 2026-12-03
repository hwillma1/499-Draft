"""
Simulated plant sensors.

Models only ever see these readings, never the true fault codes or the
true tank level. Symptoms and noise levels are simulation assumptions,
not validated equipment behavior.
"""

import random
from collections import deque

FEATURES = [
    "washer_flow_kgph",
    "crusher_flow_kgph",
    "crusher_current_a",
    "press_feed_kgph",
    "press_yield",
    "filter_flow_lpm",
    "filter_dp_kpa",
    "pasteurizer_temp_c",
    "tank_level_discrepancy_pct",
]

WINDOW = 8


class SensorSuite:

    def __init__(self, line, seed=None):
        self.line = line
        self.random = random.Random(seed)
        self.reset()

    def reset(self):
        """Clear history and re-zero the calculated tank volume."""
        self.window = deque(maxlen=WINDOW)
        self.calculated_volume_l = self.line.raw_juice_tank.volume_l

    def read(self):
        """Call once after each line.update(). Returns smoothed readings."""
        line, step = self.line, self.line.last_step
        dt = line.time_step
        noise = self.random.gauss
        faults = line.active_faults
        tank = line.raw_juice_tank

        # Volume the flow meters say should be in TK-01
        self.calculated_volume_l += step["tank_in_l"] - step["tank_out_l"]

        reported_pct = (
            tank.get_level_pct()
            + line.raw_tank_max_sensor_drift_pct
            * faults.get("RAW_TANK_SENSOR_DRIFT", 0.0)
        )
        calculated_pct = self.calculated_volume_l / tank.capacity_l * 100.0

        yield_ratio = (
            step["press_juice_kg"] / step["press_kg"]
            if step["press_kg"] > 1e-9 else 0.0
        )

        def flow(kg_or_l, per):
            return max(0.0, kg_or_l / dt * per * (1.0 + noise(0, 0.04)))

        self.window.append([
            flow(step["washer_kg"], 3600),
            flow(step["crusher_kg"], 3600),
            30.0 + 16.0 * faults.get("CRUSHER_MOTOR_DEGRADATION", 0.0) + noise(0, 2.5),
            flow(step["press_kg"], 3600),
            yield_ratio + noise(0, 0.025),
            flow(step["tank_out_l"], 60),
            40.0 + 60.0 * faults.get("FILTER_CLOGGING", 0.0) + noise(0, 8.0),
            step["temperature_c"] + noise(0, 1.5),
            reported_pct - calculated_pct + noise(0, 0.6),
        ])

        return [sum(column) / len(self.window) for column in zip(*self.window)]

    def ready(self):
        return len(self.window) == WINDOW


def prime(line, steps=60):
    """Warm start: put juice in TK-01 so every machine is already working."""
    line.start()
    line.raw_juice_tank.receive(400.0)
    line.raw_juice_filter_enabled = True
    for _ in range(steps):
        line.update()
