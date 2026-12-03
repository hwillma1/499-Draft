
import json
import time
from uuid import uuid4
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError, HTTPError

try:
    from csv_conversion import convert
except ImportError:
    from simulation.csv_conversion import convert

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_URL = "http://127.0.0.1:5000/api/status"

# Collect one snapshot every second
COLLECTION_INTERVAL = 0.2

# Save data in the project's data directory
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_FILE = DATA_DIR / "simulation_data.jsonl"
CSV_FILE = DATA_DIR / "simulation_data.csv"


# --------------------------------------------------
# REQUEST SIMULATION DATA
# --------------------------------------------------

def get_simulation_data():
    """Retrieve current simulation status as JSON."""

    with urlopen(API_URL, timeout=5) as response:
        data = json.load(response)

    if not isinstance(data, dict):
        raise ValueError(
            "Expected a JSON object from the simulation."
        )

    return data


# --------------------------------------------------
# RECORD SIMULATION DATA
# --------------------------------------------------


def save_record(data, run_id):
    """Save an AI-labeled simulation snapshot."""

    active_faults = data.get("active_faults") or {}

    # For initial training, use one fault at a time.
    if len(active_faults) == 0:
        fault_label = "NORMAL"
        fault_severity = 0.0

    elif len(active_faults) == 1:
        fault_label, fault_severity = next(
            iter(active_faults.items())
        )

    else:
        # Multiple simultaneous faults are recorded,
        # but excluded from our initial single-label training.
        fault_label = "MULTIPLE_FAULTS"
        fault_severity = None

    record = {
        "recorded_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "run_id": run_id,

        "fault_label": fault_label,
        "fault_severity": fault_severity,

        "simulation": data
    }

    with OUTPUT_FILE.open(
        "a", encoding="utf-8"
    ) as file:
        file.write(json.dumps(record) + "\n")



# --------------------------------------------------
# CONVERT TO CSV
# --------------------------------------------------

def convert_to_csv():
    """Convert the recorded JSONL data to CSV."""

    if not OUTPUT_FILE.exists():
        print("No data file found, so there is nothing to convert.")
        return

    try:
        rows, columns = convert(OUTPUT_FILE, CSV_FILE)

        print(f"Converted to CSV: {CSV_FILE}")
        print(f"CSV rows: {rows}, columns: {columns}")

    except (OSError, ValueError) as error:
        # For example, the CSV is open in Excel, or no valid records exist.
        print(f"CSV conversion failed: {error}")


# --------------------------------------------------
# CONTINUOUS COLLECTION
# --------------------------------------------------

def main():

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    print("Apple Juice Simulation Data Logger")
    print("--------------------------------")
    print(f"Source: {API_URL}")
    print(f"Output: {OUTPUT_FILE}")
    print(f"Interval: {COLLECTION_INTERVAL} seconds")
    print("Press CTRL+C to stop recording.\n")

    records_collected = 0

    run_id = str(uuid4())
    last_simulation_time = None

    print(f"Recording Run ID: {run_id}")

    try:
        while True:

            try:

                simulation_data = get_simulation_data()

                current_simulation_time = simulation_data.get(
                    "simulation_time_s"
                )

                current_state = simulation_data.get("state")

                # Skip stopped/paused production and repeated steps.
                if (
                    current_state == "RUNNING"
                    and current_simulation_time is not None
                    and current_simulation_time != last_simulation_time
                ):
                    save_record(simulation_data, run_id)

                    last_simulation_time = current_simulation_time

                    records_collected += 1

                    print(
                        f"Recorded snapshot #{records_collected} | "
                        f"Time: {current_simulation_time}s | "
                        f"Faults: {simulation_data.get('active_faults', {})}"
                    )
                                
                print(
                    f"Recorded snapshot "
                    f"#{records_collected}"
                )

            except (
                URLError,
                HTTPError,
                TimeoutError,
                ValueError,
                OSError
            ) as error:

                print(f"Collection error: {error}")

            time.sleep(COLLECTION_INTERVAL)

    except KeyboardInterrupt:

        print("\nData collection stopped.")
        print(
            f"Snapshots collected: {records_collected}"
        )
        print(f"Saved to: {OUTPUT_FILE}")

        convert_to_csv()


if __name__ == "__main__":
    main()
