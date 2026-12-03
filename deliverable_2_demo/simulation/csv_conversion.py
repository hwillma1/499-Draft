"""
Convert the data logger's JSON Lines output into a CSV file.

Input : data/simulation_data.jsonl  (one JSON record per line, written by data_logger.py)
Output: data/simulation_data.csv    (one row per snapshot, nested values flattened into columns)

Each logged record looks like:
    {"recorded_at_utc": "...", "simulation": {"state": "RUNNING", "press": {...}, ...}}

Nested objects become one column per value, named by joining the keys, e.g.
    simulation -> press -> total_pomace_kg   becomes   press_total_pomace_kg

Usage (from the project folder):
    python simulation/csv_conversion.py
    python simulation/csv_conversion.py --input data/other.jsonl --output data/other.csv
"""

import argparse
import csv
import json
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_INPUT = PROJECT_DIR / "data" / "simulation_data.jsonl"
DEFAULT_OUTPUT = PROJECT_DIR / "data" / "simulation_data.csv"

# Joins nested keys into one column name.
SEPARATOR = "_"

# Joins list values into one cell, e.g. ["LOW_TANK_LEVEL", "X"] -> "LOW_TANK_LEVEL;X"
LIST_JOINER = ";"


# ----------------------------------------
# Flatten one record
# ----------------------------------------

def add_column(flat, name, value):
    """Add a column, refusing to silently overwrite an existing one."""

    if name in flat:
        raise ValueError(
            f"Column name collision: '{name}' is produced by more than "
            f"one field. Change SEPARATOR to avoid this."
        )

    flat[name] = value


def flatten(data, prefix=""):
    """Turn a nested dict into a flat {column_name: value} dict."""

    flat = {}

    for key, value in data.items():
        name = f"{prefix}{SEPARATOR}{key}" if prefix else str(key)

        if isinstance(value, dict):
            for inner_name, inner_value in flatten(value, name).items():
                add_column(flat, inner_name, inner_value)

        elif isinstance(value, list):
            add_column(flat, name, LIST_JOINER.join(
                json.dumps(item) if isinstance(item, (dict, list)) else str(item)
                for item in value
            ))

        else:
            add_column(flat, name, value)

    return flat


def record_to_row(record):
    """Convert one logged record into a flat CSV row."""

    # Preserve recording metadata and AI labels
    row = {
        "recorded_at_utc": record.get("recorded_at_utc"),
        "run_id": record.get("run_id"),
        "fault_label": record.get("fault_label"),
        "fault_severity": record.get("fault_severity")
    }

    # Flatten the equipment and simulation measurements
    simulation = record.get("simulation")

    if isinstance(simulation, dict):
        for name, value in flatten(simulation).items():
            add_column(row, name, value)

    return row



# ----------------------------------------
# Read the JSONL file
# ----------------------------------------

def iter_rows(path, report=False):
    """
    Yield one flat row per valid line.

    Lines that are blank or are not a complete JSON object (for example a
    final line cut off when the logger was stopped mid-write) are skipped.
    """

    with path.open("r", encoding="utf-8") as file:

        for line_number, line in enumerate(file, start=1):

            line = line.strip()

            if not line:
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                record = None

            if not isinstance(record, dict):
                if report:
                    print(f"Skipping line {line_number}: not a valid JSON record")
                continue

            yield record_to_row(record)


# ----------------------------------------
# Convert
# ----------------------------------------

def convert(input_path=DEFAULT_INPUT, output_path=DEFAULT_OUTPUT):
    """Convert a JSONL file to CSV. Returns (rows_written, column_count)."""

    input_path = Path(input_path)
    output_path = Path(output_path)

    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    # Pass 1: collect every column name, in the order first seen.
    # (Later records may add fields, so the header comes from all rows.)
    columns = {}

    for row in iter_rows(input_path):
        for name in row:
            columns.setdefault(name)

    if not columns:
        raise ValueError(f"No valid records found in {input_path}")

    # Pass 2: write the rows. Missing values are left blank.
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows_written = 0

    with output_path.open("w", encoding="utf-8", newline="") as file:

        writer = csv.DictWriter(file, fieldnames=list(columns), restval="")
        writer.writeheader()

        for row in iter_rows(input_path, report=True):
            writer.writerow(row)
            rows_written += 1

    return rows_written, len(columns)


def main():

    parser = argparse.ArgumentParser(
        description="Convert simulation JSONL data to CSV."
    )
    parser.add_argument("--input", default=DEFAULT_INPUT, help="JSONL file to read")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="CSV file to write")
    args = parser.parse_args()

    rows, columns = convert(args.input, args.output)

    print(f"Read:  {args.input}")
    print(f"Wrote: {args.output}")
    print(f"{rows} rows, {columns} columns")


if __name__ == "__main__":
    main()
