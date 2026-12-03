"""Random faults, model-based alerts, isolation valves and repairs."""

import random
import time

from simulation.ml_models import CONFIRM_STEPS, SEVERITIES
from simulation.sensors import FEATURES, SensorSuite

REPAIR_SECONDS = 8
DISMISS_SECONDS = 30

# code: (equipment, name, valve stage, troubleshooting steps)
FAULT_GUIDE = {
    "WASHER_FLOW_REDUCTION": ("WS-01", "Washer flow reduction", 0, [
        "Inspect and clear the spray nozzles",
        "Check the wash water pump and supply pressure"]),
    "CRUSHER_MOTOR_DEGRADATION": ("CR-01", "Crusher motor degradation", 1, [
        "Lock out the crusher and inspect the motor and bearings",
        "Check for jammed material and service the drive"]),
    "PRESS_EFFICIENCY_LOSS": ("PR-01", "Press efficiency loss", 2, [
        "Check press pressure and cycle settings",
        "Inspect press cloths or screens for wear"]),
    "PRESS_BLOCKAGE": ("PR-01", "Press blockage", 2, [
        "Stop the press and remove the blockage",
        "Clean the drainage channels"]),
    "RAW_TANK_LEAK": ("TK-01", "Raw juice tank leak", 3, [
        "Inspect seals, fittings and the drain valve",
        "Repair or replace the failed seal"]),
    "RAW_TANK_SENSOR_DRIFT": ("TK-01", "Tank level sensor drift", 3, [
        "Compare the level sensor with a manual measurement",
        "Recalibrate or replace the level sensor"]),
    "FILTER_CLOGGING": ("FL-01", "Filter clogging", 3, [
        "Backflush the filter",
        "Replace the filter element if pressure stays high"]),
    "PASTEURIZER_HEATING_FAILURE": ("HX-01", "Pasteurizer heating failure", 4, [
        "Check the heating element and steam or power supply",
        "Verify the temperature controller and probe"]),
}


class FaultMonitor:

    def __init__(self, line, models, evaluation, clock=time.monotonic, seed=None):
        self.line = line
        self.models = models
        self.evaluation = evaluation
        self.clock = clock
        self.random = random.Random(seed)
        self.sensors = SensorSuite(line)
        self.active_model = evaluation["best_model"]
        self.random_faults = True
        self.fault_interval_s = (15, 40)
        self.reset()

    def reset(self):
        self.sensors.reset()
        self.alert = None
        self.repair_ends = None
        self.message = None
        self.predictions = {name: None for name in self.models}
        self.readings = None
        self.next_fault_at = None
        self.dismissed = {}
        self.streak = (None, 0)
        self.line.hold_stage = None

    def stop(self):
        """Stopping production pauses monitoring and abandons any repair."""
        self.line.active_faults.clear()
        self.reset()

    def settings(self, model=None, random_faults=None, interval_s=None):
        if model is not None:
            if model not in self.models:
                raise ValueError("Unknown model")
            self.active_model = model
            self.streak = (None, 0)
        if random_faults is not None:
            self.random_faults = bool(random_faults)
            self.next_fault_at = None
        if interval_s is not None:
            low = max(5, float(interval_s))
            self.fault_interval_s = (low, low * 2)
            self.next_fault_at = None

    def step(self):
        """Call after every line.update()."""
        now = self.clock()
        reading = self.sensors.read()
        self.readings = dict(zip(FEATURES, (round(v, 3) for v in reading)))

        if self.repair_ends is not None:
            if now >= self.repair_ends:
                self._finish_repair()
            return

        self._maybe_inject(now)

        # While an alert is open the valves are closed, so readings are not
        # representative. Keep the original diagnosis.
        if self.alert or not self.sensors.ready():
            return

        for name, model in self.models.items():
            self.predictions[name] = str(model.predict([reading])[0])

        label = self.predictions[self.active_model]
        count = self.streak[1] + 1 if label == self.streak[0] else 1
        self.streak = (label, count)

        if (label != "NORMAL" and count >= CONFIRM_STEPS
                and now >= self.dismissed.get(label, 0)):
            self._raise_alert(label)

    def _maybe_inject(self, now):
        if not self.random_faults or self.line.active_faults or self.alert:
            self.next_fault_at = None
        elif self.next_fault_at is None:
            self.next_fault_at = now + self.random.uniform(*self.fault_interval_s)
        elif now >= self.next_fault_at:
            codes = sorted(self.line.supported_faults)
            # A leak from a nearly empty tank would show no symptoms
            if self.line.raw_juice_tank.volume_l < 100:
                codes.remove("RAW_TANK_LEAK")
            self.line.inject_fault(
                self.random.choice(codes), self.random.choice(SEVERITIES))
            self.next_fault_at = None

    def _raise_alert(self, code):
        equipment, name, stage, actions = FAULT_GUIDE[code]
        self.alert = {
            "code": code, "equipment_id": equipment, "name": name,
            "actions": actions, "model": self.active_model,
        }
        self.message = None
        self.line.hold_stage = stage
        self.line.log_event("VALVE_HOLD", f"Product held: {name} suspected")

    def accept(self):
        if not self.alert or self.repair_ends is not None:
            return False
        self.repair_ends = self.clock() + REPAIR_SECONDS
        return True

    def dismiss(self):
        if not self.alert or self.repair_ends is not None:
            return False
        self.dismissed[self.alert["code"]] = self.clock() + DISMISS_SECONDS
        self._release()
        return True

    def _finish_repair(self):
        code = self.alert["code"]
        if self.line.clear_fault(code):
            self.message = f"{self.alert['name']} repaired. Production resumed."
        else:
            # Wrong diagnosis: the real fault is still there
            self.message = (f"The {self.alert['name'].lower()} repair did not "
                            "solve the problem. Monitoring again.")
        self.repair_ends = None
        self._release()

    def _release(self):
        self.alert = None
        self.line.hold_stage = None
        self.streak = (None, 0)
        # Also re-zeroes the calculated tank volume
        self.sensors.reset()

    def status(self):
        remaining = (None if self.repair_ends is None
                     else max(0, round(self.repair_ends - self.clock())))
        return {
            "alert": self.alert,
            "repair_seconds_remaining": remaining,
            "message": self.message,
            "active_model": self.active_model,
            "model_names": list(self.models),
            "predictions": self.predictions,
            "random_faults": self.random_faults,
            "fault_interval_s": self.fault_interval_s[0],
            "valves_holding": self.line.hold_stage is not None,
            "line_state": self.line.state,
            "readings": self.readings,
        }
