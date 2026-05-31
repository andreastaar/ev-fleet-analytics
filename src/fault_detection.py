"""
Fault & anomaly detection over curated fleet data.

Combines simple statistical rules (thermal, cell-imbalance, degradation) with an
IsolationForest anomaly model to proactively flag at-risk vehicles.
"""
import glob
import os

import numpy as np
import pandas as pd

LAKE = "data/lake"


def _load(name: str) -> pd.DataFrame:
    p_parquet = f"{LAKE}/{name}.parquet"
    if os.path.exists(p_parquet):
        return pd.read_parquet(p_parquet)
    parts = glob.glob(f"{LAKE}/{name}/*.parquet")
    if parts:
        return pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
    raise FileNotFoundError(f"No curated table for {name}. Run spark_pipeline.py first.")


def detect(daily: pd.DataFrame) -> pd.DataFrame:
    veh = daily.groupby("vin").agg(
        avg_health=("avg_health", "mean"),
        max_motor_temp=("max_motor_temp", "max"),
        max_cell_imbalance=("max_cell_imbalance", "max"),
        total_faults=("fault_count", "sum"),
    ).reset_index()

    # Rule-based flags
    veh["flag_degradation"] = veh["avg_health"] < 0.90
    veh["flag_thermal"] = veh["max_motor_temp"] > 95
    veh["flag_imbalance"] = veh["max_cell_imbalance"] > 0.06

    # ML anomaly score
    try:
        from sklearn.ensemble import IsolationForest
        feats = veh[["avg_health", "max_motor_temp", "max_cell_imbalance", "total_faults"]].fillna(0)
        model = IsolationForest(contamination=0.1, random_state=42)
        veh["anomaly"] = model.fit_predict(feats) == -1
    except Exception:
        z = (veh["total_faults"] - veh["total_faults"].mean()) / (veh["total_faults"].std() + 1e-9)
        veh["anomaly"] = z > 2

    veh["at_risk"] = veh[["flag_degradation", "flag_thermal", "flag_imbalance", "anomaly"]].any(axis=1)
    return veh


def main():
    daily = _load("fleet_daily")
    veh = detect(daily)
    at_risk = veh[veh["at_risk"]]
    os.makedirs("data/out", exist_ok=True)
    veh.to_csv("data/out/vehicle_risk.csv", index=False)
    print(f"Scored {len(veh)} vehicles | {len(at_risk)} flagged at-risk")
    print(at_risk.sort_values("total_faults", ascending=False).head(10).to_string(index=False))


if __name__ == "__main__":
    main()
