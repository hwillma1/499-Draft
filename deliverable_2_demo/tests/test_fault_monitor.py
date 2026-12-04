import unittest

from simulation.ml_models import train_and_evaluate
from simulation.monitor import FaultMonitor, FAULT_GUIDE, REPAIR_SECONDS
from simulation.production_line import AppleJuiceProductionLine
from simulation.sensors import prime


class TestFaultMonitor(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.models, cls.evaluation = train_and_evaluate()

    def setUp(self):
        self.now = 0.0
        self.line = AppleJuiceProductionLine()
        prime(self.line)
        self.monitor = FaultMonitor(
            self.line, self.models, self.evaluation,
            clock=lambda: self.now, seed=3)
        self.monitor.settings(random_faults=False)

    def run_steps(self, count, until_alert=False):
        for _ in range(count):
            self.line.update()
            self.monitor.step()
            self.now += 0.2
            if until_alert and self.monitor.alert:
                return

    def test_every_fault_is_diagnosed_held_and_repaired(self):
        for code in sorted(FAULT_GUIDE):
            with self.subTest(code=code):
                self.setUp()
                self.run_steps(40)
                self.assertIsNone(self.monitor.alert)
                self.line.inject_fault(code, 0.75)
                self.run_steps(150, until_alert=True)
                self.assertEqual(self.monitor.alert["code"], code)
                self.assertEqual(self.line.hold_stage, FAULT_GUIDE[code][2])

                received = self.line.washer.total_processed_kg
                self.run_steps(5)
                self.assertEqual(self.line.washer.total_processed_kg, received)

                self.assertTrue(self.monitor.accept())
                self.run_steps(int(REPAIR_SECONDS / 0.2) + 2)
                self.assertNotIn(code, self.line.active_faults)
                self.assertIsNone(self.line.hold_stage)
                self.run_steps(100)
                self.assertIsNone(self.monitor.alert)

    def test_wrong_repair_leaves_the_fault(self):
        self.line.inject_fault("FILTER_CLOGGING", 0.5)
        self.monitor._raise_alert("PRESS_BLOCKAGE")
        self.monitor.accept()
        self.now += REPAIR_SECONDS
        self.run_steps(1)
        self.assertIn("FILTER_CLOGGING", self.line.active_faults)
        self.assertIn("did not solve", self.monitor.message)

    def test_dismiss_reopens_valves(self):
        self.monitor._raise_alert("PRESS_BLOCKAGE")
        self.assertTrue(self.monitor.dismiss())
        self.assertIsNone(self.line.hold_stage)

    def test_random_injection(self):
        self.monitor.settings(random_faults=True, interval_s=5)
        self.run_steps(60)
        self.assertEqual(len(self.line.active_faults), 1)

    def test_scoreboard_history_and_confidence(self):
        self.run_steps(40)
        self.line.inject_fault("PRESS_BLOCKAGE", 1.0)
        self.run_steps(150, until_alert=True)
        status = self.monitor.status()
        self.assertGreater(status["alert"]["confidence"], 0.5)
        self.assertEqual(status["scores"][self.monitor.active_model]["correct"], 1)
        self.assertIsNone(status["history"][0]["actual"])
        self.monitor.accept()
        self.run_steps(int(REPAIR_SECONDS / 0.2) + 2)
        record = self.monitor.status()["history"][0]
        self.assertEqual(record["outcome"], "Repaired")
        self.assertEqual(record["actual"], "Press blockage")

    def test_long_healthy_run_has_no_alert(self):
        self.run_steps(6000, until_alert=True)
        self.assertIsNone(self.monitor.alert)


if __name__ == "__main__":
    unittest.main()
