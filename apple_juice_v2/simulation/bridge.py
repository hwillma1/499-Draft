
import threading
import time
from datetime import datetime, timezone

from flask import Flask, jsonify
from simulation.production_line import AppleJuiceProductionLine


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

            except Exception as error:
                last_simulation_error = str(error)
                line.stop()
                print("Simulation error:", error)

        # One simulation update per real-world second.
        shutdown_event.wait(1.0)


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

        line.start()
        last_simulation_error = None

        return jsonify({
            "success": line.state == "RUNNING",
            "message": "Start command processed",
            "state": line.state
        })


# ----------------------------------------
# Stop production
# ----------------------------------------

@app.post("/api/stop")
def stop_production():

    with simulation_lock:

        line.stop()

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
