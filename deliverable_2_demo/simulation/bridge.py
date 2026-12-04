
import threading
import time
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from simulation.production_line import AppleJuiceProductionLine
from simulation.ml_models import train_and_evaluate
from simulation.monitor import DEFINITIONS, FaultMonitor
from simulation.sensors import prime


# ----------------------------------------
# Flask application
# ----------------------------------------

app = Flask(__name__)

# Use the existing Version 2 simulation.
line = AppleJuiceProductionLine()

# Prevent simultaneous access to simulation data.
simulation_lock = threading.RLock()

# Background worker control.
shutdown_event = threading.Event()

# Track simulation errors for debugging.
last_simulation_error = None

# Trained at startup from simulated runs (takes a little while)
print("Training fault detection models...")
models, evaluation = train_and_evaluate()
evaluation["definitions"] = DEFINITIONS
monitor = FaultMonitor(line, models, evaluation)
primed = False

# ----------------------------------------
# Background simulation loop
# ----------------------------------------

def run_simulation():
    global last_simulation_error

    while not shutdown_event.is_set():

        with simulation_lock:
            try:
                if line.state == "RUNNING":
                    line.update()
                    monitor.step()

            except Exception as error:
                last_simulation_error = str(error)
                line.stop()
                print("Simulation error:", error)

        # One simulation update per real-world second.
        shutdown_event.wait(0.2)


# ----------------------------------------
# Status endpoint
# ----------------------------------------

@app.get("/api/status")
def get_status():

    with simulation_lock:

        status = line.get_status()

        # Include connection metadata.
        status["api_timestamp_utc"] = (
            datetime.now(timezone.utc).isoformat()
        )

        status["simulation_error"] = (
            last_simulation_error
        )

        return jsonify(status)


# ----------------------------------------
# Start production
# ----------------------------------------

@app.post("/api/start")
def start_production():

    global last_simulation_error

    with simulation_lock:

        if line.state == "RUNNING":
            return jsonify({
                "success": True,
                "message": "Production already running",
                "state": line.state
            })

        global primed
        if not primed:
            prime(line)
            primed = True
        else:
            line.start()
        monitor.reset()
        last_simulation_error = None

        return jsonify({
            "success": line.state == "RUNNING",
            "message": "Start command processed",
            "state": line.state
        })

# ----------------------------------------
# Inject Equipment Fault
# ----------------------------------------

@app.post("/api/fault/inject")
def inject_equipment_fault():

    data = request.get_json(silent=True) or {}

    fault_code = data.get("fault_code")
    severity = data.get("severity", 0.50)

    # Validate fault code
    if not isinstance(fault_code, str):
        return jsonify({
            "success": False,
            "error": "fault_code must be a string"
        }), 400

    # Validate severity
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
        return jsonify({
            "success": False,
            "error": (
                "Severity must be one of: "
                "0.00, 0.10, 0.25, 0.50, 0.75, 1.00"
            )
        }), 400

    # Inject fault into the running simulation
    try:
        with simulation_lock:
            line.inject_fault(
                fault_code=fault_code,
                severity=severity
            )

        return jsonify({
            "success": True,
            "message": "Fault injected successfully",
            "fault_code": fault_code,
            "severity": severity
        })

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400


# ----------------------------------------
# Clear Equipment Fault
# ----------------------------------------

@app.post("/api/fault/clear")
def clear_equipment_fault():

    data = request.get_json(silent=True) or {}

    fault_code = data.get("fault_code")

    if not isinstance(fault_code, str):
        return jsonify({
            "success": False,
            "error": "fault_code must be a string"
        }), 400

    with simulation_lock:
        cleared = line.clear_fault(fault_code)

    return jsonify({
        "success": cleared,
        "message": (
            "Fault cleared successfully"
            if cleared
            else "Fault was not active"
        ),
        "fault_code": fault_code
    })



# ----------------------------------------
# Stop production
# ----------------------------------------

@app.post("/api/stop")
def stop_production():

    with simulation_lock:

        line.stop()
        monitor.stop()

        return jsonify({
            "success": line.state == "STOPPED",
            "message": "Stop command processed",
            "state": line.state
        })


# ----------------------------------------
# Health check
# ----------------------------------------

@app.get("/api/health")
def health_check():

    return jsonify({
        "service": "Apple Juice Production V2",
        "status": "online",
        "version": "2"
    })


# ----------------------------------------
# Fault monitoring and model endpoints
# ----------------------------------------

@app.get("/api/monitor")
def get_monitor():
    with simulation_lock:
        return jsonify(monitor.status())


@app.get("/api/ai/evaluation")
def get_ai_evaluation():
    return jsonify(evaluation)


@app.post("/api/monitor/accept")
def accept_fix():
    with simulation_lock:
        return jsonify({"success": monitor.accept()})


@app.post("/api/monitor/dismiss")
def dismiss_alert():
    with simulation_lock:
        return jsonify({"success": monitor.dismiss()})


@app.post("/api/monitor/settings")
def monitor_settings():
    data = request.get_json(silent=True) or {}
    try:
        with simulation_lock:
            monitor.settings(
                model=data.get("model"),
                random_faults=data.get("random_faults"),
                interval_s=data.get("interval_s"),
                best_metric=data.get("best_metric"),
            )
    except (ValueError, TypeError) as error:
        return jsonify({"success": False, "error": str(error)}), 400
    return jsonify({"success": True})


# ----------------------------------------
# Start Flask and simulation worker
# ----------------------------------------

if __name__ == "__main__":

    worker = threading.Thread(
        target=run_simulation,
        daemon=True
    )

    worker.start()

    print("Apple Juice V2 Simulation Bridge Started")
    print("API: http://127.0.0.1:5000/api/status")

    try:
        app.run(
            host="127.0.0.1",
            port=5000,
            debug=False,
            use_reloader=False,
            threaded=True
        )
    finally:
        shutdown_event.set()
