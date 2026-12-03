import threading
import time 

from flask import Flask, jsonify, request
from Big_script import AppleJuiceLine

app = Flask(__name__)

# Use the simulation that is already built 
line = AppleJuiceLine(seed=42)

#line starts in a stopped state
line.command("stop")

#Protect the shared simulation data from concurrent requests
lock = threading.Lock()

#Stor the most recent measurements 
latest_data = None

def simulation_loop():
    global latest_data

    while True:
        with lock:
            # Advance the physical simulation by one stop at a time
            latest_data = line.step()

        #match the real-time interval
        time.sleep(line.cfg.tick_seconds)

@app.get("/api/status")
def get_status():
    with lock:
        data = dict(latest_data or {})
        data["line_enabled"] = line.line_enabled

    return jsonify(data)

# Start the production
@app.post("/api/start")
def start_line():
    with lock: 
        line.command("start")

    return jsonify({
        "success": True,
        "message": "Start command accepted"
    })

@app.post("/api/stop")
def stop_line():
    with lock:
        line.command("stop")

    return jsonify({
        "success": True,
        "message": "Stop command accepted"
    })

if __name__ == "__main__":

    thread = threading.Thread(
        target=simulation_loop,
        daemon=True
    )
    thread.start()

    print("Apple Juice Simulation Server Started")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )
    