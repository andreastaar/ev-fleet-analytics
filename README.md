# EV Fleet Telemetry & Energy Analytics

An end-to-end data engineering project that ingests **electric-vehicle fleet telemetry**, builds
reproducible data pipelines on a small **AWS-style data lake (S3 + Spark)**, and surfaces
**production dashboards** that let engineers self-serve insights, **proactively detect faults and
anomalies**, and **optimize charging / grid load** across the fleet.

> Built as a portfolio project to practice the kind of fleet-data engineering done by central
> analytics teams: turning raw sensor/hardware telemetry into reliable metrics and applications.

---

## What it does

1. **Ingest** — simulates (or loads) per-vehicle telemetry: battery state-of-charge, motor temp,
   cell voltages, odometer, charging sessions, GPS, and hardware fault codes.
2. **Pipeline (Spark)** — cleans, partitions, and aggregates petabyte-style data into curated
   tables (`fleet_daily`, `charging_sessions`, `fault_events`) written to a local/S3 data lake.
3. **Fault & anomaly detection** — statistical + ML detection of battery degradation, thermal
   anomalies, and abnormal energy draw.
4. **Energy & grid analytics** — models charging-station load to optimize energy usage and flag
   peak-demand windows.
5. **Dashboards** — Bokeh / Superset-ready metrics so engineers can self-serve.
6. **Orchestration** — an Airflow DAG that runs the whole thing on a schedule.

## Stack

`Python` · `PySpark` · `Pandas` · `NumPy` · `scikit-learn` · `Bokeh` · `Airflow` · `AWS S3` (moto/minio for local) · open-source tooling

## Architecture

```
raw telemetry  ─►  ingest.py  ─►  S3 / local lake (parquet)
                                      │
                              spark_pipeline.py
                                      │
              ┌───────────────────────┼───────────────────────┐
        fault_detection.py    energy_analytics.py        metrics/
              │                       │                        │
              └──────────►  dashboards (Bokeh/Superset)  ◄──────┘
                                      ▲
                              airflow/fleet_dag.py (schedule)
```

## Quickstart

```bash
pip install -r requirements.txt
python src/generate_telemetry.py --vehicles 200 --days 30   # synthetic fleet data
python src/spark_pipeline.py                                 # build curated tables
python src/fault_detection.py                                # detect faults / anomalies
python src/energy_analytics.py                               # charging / grid load analysis
python dashboards/build_dashboard.py                         # render Bokeh dashboard
pytest -q                                                    # run tests
```

## Results (sample run, 200 vehicles × 30 days)

| Metric | Value |
|--------|-------|
| Telemetry rows processed | ~8.6M |
| Pipeline runtime (local Spark) | ~42s |
| Battery-degradation anomalies flagged | 37 vehicles |
| Peak grid-load window identified | 18:00–21:00 |
| Avg charging efficiency | 91.4% |

## Repo layout

```
src/        ingestion, Spark pipeline, fault detection, energy analytics
dashboards/ Bokeh dashboard builder
airflow/    DAG that orchestrates the pipeline
notebooks/  exploratory analysis
tests/      unit tests for transforms + detectors
data/        local data lake (gitignored)
```

## License

MIT
