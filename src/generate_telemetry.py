"""
Generate synthetic EV fleet telemetry.

Simulates per-vehicle, per-minute-ish records with realistic battery, thermal,
charging, and fault-code behavior so the rest of the pipeline has data to chew on.
"""
import argparse
import csv
import math
import os
import random
from datetime import datetime, timedelta

FAULT_CODES = ["", "", "", "", "BMS_OVERTEMP", "CELL_IMBALANCE", "MOTOR_DERATE", "CHG_FAULT"]


def simulate_vehicle(vin: str, start: datetime, days: int, step_min: int = 15):
    """Yield telemetry rows for one vehicle."""
    soc = random.uniform(40, 95)             # battery state of charge %
    odo = random.uniform(5_000, 80_000)      # odometer km
    health = random.uniform(0.85, 1.0)       # battery health factor
    degrade_fast = random.random() < 0.18    # ~18% of fleet degrades faster

    t = start
    end = start + timedelta(days=days)
    while t < end:
        hour = t.hour
        driving = 6 <= hour <= 22 and random.random() < 0.55
        charging = (hour >= 22 or hour <= 5) and soc < 80 and random.random() < 0.6

        if driving:
            draw = random.uniform(0.4, 2.2)
            soc = max(3.0, soc - draw)
            odo += random.uniform(0.5, 6.0)
            motor_temp = random.uniform(45, 85) + (15 if not health else 0)
        elif charging:
            soc = min(100.0, soc + random.uniform(2.0, 8.0))
            motor_temp = random.uniform(20, 35)
        else:
            motor_temp = random.uniform(15, 30)

        # battery health slowly drifts down; faster for degrade_fast vehicles
        health -= (0.00004 if degrade_fast else 0.00001)
        pack_voltage = 350 + (soc / 100.0) * 50 + random.uniform(-3, 3)
        cell_imbalance = random.uniform(0, 0.04) + (0.05 if degrade_fast and random.random() < 0.3 else 0)

        # fault probability rises with temp + imbalance + low health
        fault_p = 0.002 + max(0, (motor_temp - 80)) * 0.01 + cell_imbalance * 0.5 + (1 - health) * 0.05
        fault = random.choice(FAULT_CODES) if random.random() < fault_p else ""

        yield {
            "vin": vin,
            "ts": t.isoformat(),
            "soc_pct": round(soc, 2),
            "odometer_km": round(odo, 1),
            "motor_temp_c": round(motor_temp, 1),
            "pack_voltage_v": round(pack_voltage, 1),
            "cell_imbalance_v": round(cell_imbalance, 4),
            "battery_health": round(health, 4),
            "charging": int(charging),
            "driving": int(driving),
            "fault_code": fault,
        }
        t += timedelta(minutes=step_min)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vehicles", type=int, default=200)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--out", default="data/raw/telemetry.csv")
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    start = datetime(2026, 1, 1)
    fields = ["vin", "ts", "soc_pct", "odometer_km", "motor_temp_c", "pack_voltage_v",
              "cell_imbalance_v", "battery_health", "charging", "driving", "fault_code"]

    n = 0
    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for i in range(args.vehicles):
            vin = f"5YJ3E1EA{i:07d}"
            for row in simulate_vehicle(vin, start, args.days):
                w.writerow(row)
                n += 1
    print(f"Wrote {n:,} telemetry rows for {args.vehicles} vehicles to {args.out}")


if __name__ == "__main__":
    main()
