"""Random faults, model-based alerts, isolation valves and repairs."""

import random
import time

from simulation.ml_models import CONFIRM_STEPS, SEVERITIES
from simulation.sensors import FEATURES, SensorSuite

REPAIR_SECONDS = 8
DISMISS_SECONDS = 30
# A fault this subtle for this long is closed so new ones can appear
UNDETECTED_SECONDS = 45
HISTORY_LIMIT = 25

EQUIPMENT = [
    ("RC-01", "Receiving"), ("WS-01", "Washer"), ("CR-01", "Crusher"),
    ("PR-01", "Press"), ("TK-01", "Raw juice tank"), ("FL-01", "Filter"),
    ("HX-01", "Pasteurizer"), ("TK-02", "Processed tank"),
    ("FM-01", "Bottle filler"),
]

BEST_METRICS = ["macro_f1", "recall", "false_alarm_rate",
                "detection_delay_s", "accuracy"]

DEFINITIONS = {
    "NORMAL": "No fault: the equipment is operating as expected.",
    "WASHER_FLOW_REDUCTION": "The washer passes fewer apples than usual.",
    "CRUSHER_MOTOR_DEGRADATION": "The crusher motor is wearing: output falls and current rises.",
    "PRESS_EFFICIENCY_LOSS": "The press gets less juice from the same amount of mash.",
    "PRESS_BLOCKAGE": "The press is obstructed and processes less mash.",
    "RAW_TANK_LEAK": "Juice is escaping from the raw juice tank.",
    "RAW_TANK_SENSOR_DRIFT": "The tank level sensor reads higher than the true level.",
    "FILTER_CLOGGING": "The filter is obstructed: flow falls and pressure difference rises.",
    "PASTEURIZER_HEATING_FAILURE": "The pasteurizer runs too cool, so juice may be diverted.",
}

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
        self.best_metric = "macro_f1"
        # Kept until the Python program restarts
        self.history = []
        self.scores = {name: {"correct": 0, "wrong": 0, "false_alarm": 0,
                              "missed": 0} for name in models}
        self.reset()

    def reset(self):
        self._close_record("Closed: production restarted or stopped")
        self.fault_since = None
        self.fault_alerted = False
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

    def settings(self, model=None, random_faults=None, interval_s=None,
                 best_metric=None):
        if best_metric is not None:
            if best_metric not in BEST_METRICS:
                raise ValueError("Unknown metric")
            self.best_metric = best_metric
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
        self._expire_undetected(now)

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
            self._raise_alert(label, reading)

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

    def _expire_undetected(self, now):
        if not self.line.active_faults:
            self.fault_since = None
            self.fault_alerted = False
            return
        if self.alert:
            return
        if self.fault_since is None:
            self.fault_since = now
        elif now - self.fault_since >= UNDETECTED_SECONDS:
            actual = self._actual_names()
            if not self.fault_alerted:
                self.scores[self.active_model]["missed"] += 1
                self._add_record("No alert", None, "Missed", actual)
                self.message = (f"{actual} was not detected. It was cleared "
                                "as if found during a routine inspection.")
            self.line.active_faults.clear()
            self.fault_since = None
            self.fault_alerted = False
            self.sensors.reset()

    def _actual_names(self):
        names = [FAULT_GUIDE[c][1] for c in self.line.active_faults]
        return ", ".join(names) or "No fault"

    def _add_record(self, diagnosis, confidence, outcome, actual):
        self.history.insert(0, {
            "time_ms": int(time.time() * 1000), "diagnosis": diagnosis,
            "model": self.active_model, "confidence": confidence,
            "outcome": outcome, "actual": actual,
        })
        del self.history[HISTORY_LIMIT:]

    def _close_record(self, outcome):
        """Close the newest open entry and reveal what was really wrong."""
        for record in getattr(self, "history", []):
            if record["actual"] is None:
                record["outcome"] = outcome
                record["actual"] = record.pop("truth")
                return

    def _opinions(self, code, reading):
        """Confidence of the alerting model and whether the others agree."""
        model = self.models[self.active_model]
        confidence = None
        if reading is not None:
            probabilities = model.predict_proba([reading])[0]
            confidence = float(probabilities[list(model.classes_).index(code)])
        others = [n for n in self.models if n != self.active_model]
        agree = sum(self.predictions[n] == code for n in others)
        return confidence, agree, len(others)

    def _raise_alert(self, code, reading=None):
        equipment, name, stage, actions = FAULT_GUIDE[code]
        confidence, agree, others = self._opinions(code, reading)
        self.alert = {
            "code": code, "equipment_id": equipment, "name": name,
            "actions": actions, "model": self.active_model,
            "confidence": confidence, "others_agree": agree,
            "others_total": others,
        }

        score = self.scores[self.active_model]
        if not self.line.active_faults:
            score["false_alarm"] += 1
        elif not self.fault_alerted:
            # Only the first alert for each fault is scored
            score["correct" if code in self.line.active_faults else "wrong"] += 1
            self.fault_alerted = True
        self._add_record(name, confidence, "Waiting for operator", None)
        self.history[0]["truth"] = self._actual_names()
        self.message = None
        self.line.hold_stage = stage
        self.line.log_event("VALVE_HOLD", f"Product held: {name} suspected")

    def accept(self):
        if not self.alert or self.repair_ends is not None:
            return False
        self.repair_ends = self.clock() + REPAIR_SECONDS
        self.history[0]["outcome"] = "Repairing"
        return True

    def dismiss(self):
        if not self.alert or self.repair_ends is not None:
            return False
        self.dismissed[self.alert["code"]] = self.clock() + DISMISS_SECONDS
        self._close_record("Dismissed")
        self._release()
        return True

    def _finish_repair(self):
        code = self.alert["code"]
        repaired = self.line.clear_fault(code)
        self._close_record("Repaired" if repaired else "Repair did not solve it")
        # Give a remaining fault a fresh chance to be detected
        self.fault_since = None
        if repaired:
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

    def equipment_status(self):
        rows = []
        monitored = {guide[0] for guide in FAULT_GUIDE.values()}
        for equipment_id, name in EQUIPMENT:
            state = "Healthy" if self.line.state == "RUNNING" else "Idle"
            if equipment_id not in monitored:
                state = "Not monitored"
            elif self.alert and self.alert["equipment_id"] == equipment_id:
                state = ("Repairing" if self.repair_ends is not None
                         else "Issue detected")
            rows.append({"id": equipment_id, "name": name, "state": state})
        return rows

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
            "best_metric": self.best_metric,
            "scores": self.scores,
            "history": [{k: v for k, v in r.items() if k != "truth"}
                        for r in self.history],
            "equipment": self.equipment_status(),
        }
