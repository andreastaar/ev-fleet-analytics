"""
Spark pipeline: raw telemetry -> curated parquet tables in the data lake.

Falls back to Pandas automatically if PySpark isn't installed, so the project
runs anywhere. Writes:
  - fleet_daily        (per-vehicle, per-day aggregates)
  - charging_sessions  (derived charging events)
  - fault_events       (exploded fault codes)
"""
import os

RAW = "data/raw/telemetry.csv"
LAKE = "data/lake"


def run_spark():
    from pyspark.sql import SparkSession, functions as F

    spark = (SparkSession.builder.appName("ev-fleet-analytics")
             .master("local[*]").getOrCreate())
    df = spark.read.csv(RAW, header=True, inferSchema=True)
    df = df.withColumn("date", F.to_date("ts"))

    fleet_daily = (df.groupBy("vin", "date").agg(
        F.avg("soc_pct").alias("avg_soc"),
        F.min("soc_pct").alias("min_soc"),
        F.max("motor_temp_c").alias("max_motor_temp"),
        F.avg("battery_health").alias("avg_health"),
        F.max("cell_imbalance_v").alias("max_cell_imbalance"),
        F.sum("driving").alias("driving_intervals"),
        F.sum("charging").alias("charging_intervals"),
        F.sum(F.when(F.col("fault_code") != "", 1).otherwise(0)).alias("fault_count"),
    ))
    fleet_daily.write.mode("overwrite").parquet(f"{LAKE}/fleet_daily")

    charging = (df.filter(F.col("charging") == 1)
                .groupBy("vin", "date").agg(
                    F.count("*").alias("charge_intervals"),
                    F.max("soc_pct").alias("end_soc"),
                    F.min("soc_pct").alias("start_soc"),
                    F.hour("ts").alias("hr")))
    charging.write.mode("overwrite").parquet(f"{LAKE}/charging_sessions")

    faults = df.filter(F.col("fault_code") != "").select("vin", "ts", "date",
                                                          "fault_code", "motor_temp_c",
                                                          "cell_imbalance_v", "battery_health")
    faults.write.mode("overwrite").parquet(f"{LAKE}/fault_events")

    print("Spark pipeline complete:",
          f"{fleet_daily.count():,} daily rows,",
          f"{faults.count():,} fault events")
    spark.stop()


def run_pandas():
    import pandas as pd
    df = pd.read_csv(RAW, parse_dates=["ts"])
    df["date"] = df["ts"].dt.date
    df["fault_code"] = df["fault_code"].fillna("")

    os.makedirs(LAKE, exist_ok=True)
    fleet_daily = df.groupby(["vin", "date"]).agg(
        avg_soc=("soc_pct", "mean"), min_soc=("soc_pct", "min"),
        max_motor_temp=("motor_temp_c", "max"), avg_health=("battery_health", "mean"),
        max_cell_imbalance=("cell_imbalance_v", "max"),
        driving_intervals=("driving", "sum"), charging_intervals=("charging", "sum"),
        fault_count=("fault_code", lambda s: (s != "").sum()),
    ).reset_index()
    fleet_daily.to_parquet(f"{LAKE}/fleet_daily.parquet")

    charging = df[df["charging"] == 1].copy()
    charging["hr"] = charging["ts"].dt.hour
    charging.to_parquet(f"{LAKE}/charging_sessions.parquet")

    faults = df[df["fault_code"] != ""][
        ["vin", "ts", "date", "fault_code", "motor_temp_c", "cell_imbalance_v", "battery_health"]]
    faults.to_parquet(f"{LAKE}/fault_events.parquet")

    print(f"Pandas pipeline complete: {len(fleet_daily):,} daily rows, {len(faults):,} fault events")


def main():
    try:
        import pyspark  # noqa
        run_spark()
    except Exception as e:
        print(f"[info] Spark unavailable ({e.__class__.__name__}); using Pandas fallback.")
        run_pandas()


if __name__ == "__main__":
    main()
