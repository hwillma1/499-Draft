
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError

# Flask simulation endpoint
API_URL = "http://127.0.0.1:5000/api/status"

# Collect one snapshot every second
SAMPLE_INTERVAL = 1.0

# Save JSON in the project's data folder
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_FILE = PROJECT_ROOT / "data" / "production_log.json"

# Measurements to collect
FIELDS = [
    "timestamp_utc",
    "simulation_time_s",
    "state",
    "line_enabled",
    "tank_level_pct",
    "tank_volume_l",
    "refill_active",
    "pump_running",
    "pump_speed_pct",
    "flow_lpm",
    "pressure_bar",
    "isolation_valve_open",
    "filling_valve_open",
    "bottle_present",
    "bottle_fill_ml",
    "bottles_completed",
    "bottles_rejected",
    "fault",
    "alarms"
]


def collect_data():
    observations = []

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    # Preserve observations from earlier runs
    if OUTPUT_FILE.exists():
        with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
            observations = json.load(file)

    print("Collecting Apple Juice Production Data")
    print(f"Output file: {OUTPUT_FILE}")
    print("Press Ctrl+C to finish and save.")

    try:
        while True:
            try:
                with urlopen(API_URL, timeout=5) as response:
                    data = json.load(response)

                if not data or "simulation_time_s" not in data:
                    print("Waiting for simulation data...")
                    time.sleep(SAMPLE_INTERVAL)
                    continue

                snapshot = {
                    field: data.get(field)
                    for field in FIELDS
                }

                # Preserve the collection timestamp separately
                snapshot["recorded_at_utc"] = (
                    datetime.now(timezone.utc).isoformat()
                )

                observations.append(snapshot)

                print(
                    f"Tank: {snapshot['tank_level_pct']}% | "
                    f"Bottles: {snapshot['bottles_completed']} | "
                    f"Refilling: {snapshot['refill_active']}"
                )

            except (URLError, TimeoutError, json.JSONDecodeError) as error:
                print(f"Unable to read simulation: {error}")

            time.sleep(SAMPLE_INTERVAL)

    except KeyboardInterrupt:
        print("\nStopping data collection...")

    finally:
        # Save all collected observations as formatted JSON
        with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
            json.dump(observations, file, indent=2)

        print(f"Saved {len(observations)} observations.")
        print(f"File: {OUTPUT_FILE}")


if __name__ == "__main__":
    collect_data()
