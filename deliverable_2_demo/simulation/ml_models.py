"""Training data generation, the three classifiers, and their evaluation."""

import random
import time

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from simulation.production_line import AppleJuiceProductionLine
from simulation.sensors import SensorSuite, prime

SEVERITIES = [0.10, 0.25, 0.50, 0.75, 1.00]
CONFIRM_STEPS = 12         # same prediction this many times before alerting
STEP_SECONDS = 0.2         # real seconds per simulation step in the bridge
FAULT_STEPS = 100


def build_models():
    return {
        "Decision Tree": DecisionTreeClassifier(
            max_depth=12, min_samples_leaf=5, random_state=1),
        "Random Forest": RandomForestClassifier(
            n_estimators=60, min_samples_leaf=3, random_state=1),
        "K-Nearest Neighbors": make_pipeline(
            StandardScaler(), KNeighborsClassifier(n_neighbors=9)),
    }


def simulate_run(code, severity, seed):
    """One run: normal operation, then (optionally) a fault."""
    rng = random.Random(seed)
    line = AppleJuiceProductionLine()
    prime(line, steps=rng.randint(40, 120))
    sensors = SensorSuite(line, seed=seed)
    onset = rng.randint(30, 60)
    rows, labels = [], []

    for step in range(onset + FAULT_STEPS):
        if code and step == onset:
            line.inject_fault(code, severity)
        line.update()
        reading = sensors.read()
        if sensors.ready():
            rows.append(reading)
            labels.append(code if code and step >= onset else "NORMAL")

    first_fault_row = onset - (onset + FAULT_STEPS - len(rows))
    return rows, labels, (first_fault_row if code else None)


def generate_runs(repeats, seed_start):
    codes = sorted(AppleJuiceProductionLine().supported_faults)
    runs, seed = [], seed_start
    for _ in range(repeats):
        for code in codes:
            for severity in SEVERITIES:
                runs.append(simulate_run(code, severity, seed))
                seed += 1
        for _ in range(6):
            runs.append(simulate_run(None, 0.0, seed))
            seed += 1
    return runs


def _flatten(runs):
    rows = [row for run in runs for row in run[0]]
    labels = [label for run in runs for label in run[1]]
    return rows, labels


def _alert_behaviour(predictions, runs):
    """Replay each test run through the same confirmation rule as the popup."""
    delays, wrong, missed, false_alerts = [], 0, 0, 0
    position = 0
    for rows, labels, onset in runs:
        run_predictions = predictions[position:position + len(rows)]
        position += len(rows)
        streak, previous, first = 0, None, None
        for index, label in enumerate(run_predictions):
            streak = streak + 1 if label == previous else 1
            previous = label
            if label != "NORMAL" and streak >= CONFIRM_STEPS:
                first = (index, label)
                break
        if first and (onset is None or first[0] < onset):
            false_alerts += 1
        elif onset is not None and first is None:
            missed += 1
        elif onset is not None:
            if first[1] == labels[-1]:
                delays.append((first[0] - onset) * STEP_SECONDS)
            else:
                wrong += 1
    faulty = sum(1 for run in runs if run[2] is not None)
    return {
        "detection_delay_s": sum(delays) / len(delays) if delays else None,
        "first_alert_correct": len(delays) / faulty,
        "first_alert_wrong": wrong / faulty,
        "missed_faults": missed / faulty,
        "runs_with_false_alert": false_alerts / len(runs),
    }


def train_and_evaluate():
    """
    Train on one set of simulated runs and test on completely separate runs,
    so no run contributes rows to both.
    """
    train_runs = generate_runs(repeats=4, seed_start=1000)
    test_runs = generate_runs(repeats=2, seed_start=9000)
    train_x, train_y = _flatten(train_runs)
    test_x, test_y = _flatten(test_runs)
    classes = ["NORMAL"] + sorted(set(train_y) - {"NORMAL"})

    models = build_models()
    results = {}
    for name, model in models.items():
        model.fit(train_x, train_y)
        predictions = list(model.predict(test_x))

        precision, recall, f1, _ = precision_recall_fscore_support(
            test_y, predictions, labels=classes, average="macro",
            zero_division=0)
        per_class = precision_recall_fscore_support(
            test_y, predictions, labels=classes, zero_division=0)[1]
        normal = [p for p, t in zip(predictions, test_y) if t == "NORMAL"]

        sample = test_x[:100]
        started = time.perf_counter()
        for row in sample:
            model.predict([row])

        results[name] = {
            "macro_f1": float(f1),
            "accuracy": float(accuracy_score(test_y, predictions)),
            "balanced_accuracy": float(
                balanced_accuracy_score(test_y, predictions)),
            "precision": float(precision),
            "recall": float(recall),
            "false_alarm_rate": sum(p != "NORMAL" for p in normal) / len(normal),
            "prediction_time_ms":
                (time.perf_counter() - started) / len(sample) * 1000,
            **_alert_behaviour(predictions, test_runs),
            "recall_by_class": {
                c: float(v) for c, v in zip(classes, per_class)},
            "confusion_matrix": confusion_matrix(
                test_y, predictions, labels=classes).tolist(),
        }

    evaluation = {
        "classes": classes,
        "models": results,
        "best_model": max(results, key=lambda n: results[n]["macro_f1"]),
        "training_samples": len(train_y),
        "test_samples": len(test_y),
        "data_source": "simulated",
    }
    return models, evaluation
