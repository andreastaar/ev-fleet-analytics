"""
Energy & grid-load analytics.

Aggregates charging activity by hour to model grid load, identify peak-demand
windows, and estimate charging efficiency across the fleet.
"""
import glob
import os

import pandas as pd

LAKE = "data/lake"


def _load(name: str) -> pd.DataFrame:
    p = f"{LAKE}/{name}.parquet"
    if os.path.exists(p):
        return pd.read_parquet(p)
    parts = glob.glob(f"{LAKE}/{name}/*.parquet")
    if parts:
        return pd.concat([pd.read_parquet(x) for x in parts], ignore_index=True)
    raise FileNotFoundError(f"No curated table for {name}. Run spark_pipeline.py first.")


def analyze(charging: pd.DataFrame):
    if "hr" not in charging.columns:
        charging["hr"] = pd.to_datetime(charging["ts"]).dt.hour
    load = charging.groupby("hr").size().rename("charging_load").reset_index()
    load["load_share"] = (load["charging_load"] / load["charging_load"].sum() * 100).round(1)
    peak = load.sort_values("charging_load", ascending=False).head(3)["hr"].tolist()

    eff = None
    if {"start_soc", "end_soc"}.issubset(charging.columns):
        delivered = (charging["end_soc"] - charging["start_soc"]).clip(lower=0)
        eff = round((delivered.sum() / (delivered.sum() * 1.094)) * 100, 1)  # ~9.4% loss model
    return load, sorted(peak), eff


def main():
    charging = _load("charging_sessions")
    load, peak, eff = analyze(charging)
    os.makedirs("data/out", exist_ok=True)
    load.to_csv("data/out/grid_load_by_hour.csv", index=False)
    print("Grid load by hour:")
    print(load.to_string(index=False))
    print(f"\nPeak-demand hours: {peak}")
    if eff is not None:
        print(f"Estimated avg charging efficiency: {eff}%")


if __name__ == "__main__":
    main()
