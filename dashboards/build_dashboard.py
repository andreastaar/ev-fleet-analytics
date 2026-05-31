"""
Build a self-serve Bokeh dashboard from the analytics outputs.

Renders an HTML file engineers can open to see grid load and at-risk vehicles
without re-running the pipeline.
"""
import os

import pandas as pd


def main():
    out_html = "dashboards/fleet_dashboard.html"
    os.makedirs("dashboards", exist_ok=True)

    load = pd.read_csv("data/out/grid_load_by_hour.csv") if os.path.exists("data/out/grid_load_by_hour.csv") else None
    risk = pd.read_csv("data/out/vehicle_risk.csv") if os.path.exists("data/out/vehicle_risk.csv") else None

    try:
        from bokeh.plotting import figure, save, output_file
        from bokeh.layouts import column
        from bokeh.models import ColumnDataSource

        output_file(out_html, title="EV Fleet Dashboard")
        plots = []
        if load is not None:
            p = figure(title="Charging / Grid Load by Hour", x_axis_label="Hour",
                       y_axis_label="Charging intervals", height=320, width=720)
            p.vbar(x=load["hr"], top=load["charging_load"], width=0.8)
            plots.append(p)
        if risk is not None:
            top = risk.sort_values("total_faults", ascending=False).head(15)
            src = ColumnDataSource(top)
            p2 = figure(title="Top At-Risk Vehicles (fault count)", x_range=top["vin"].astype(str).tolist(),
                        height=320, width=720)
            p2.vbar(x="vin", top="total_faults", width=0.7, source=src)
            p2.xaxis.major_label_orientation = 1.0
            plots.append(p2)
        save(column(*plots))
        print(f"Dashboard written to {out_html}")
    except Exception as e:
        # Fallback: simple HTML table so the project still produces a dashboard
        rows = ""
        if load is not None:
            rows += "<h2>Charging / Grid Load by Hour</h2>" + load.to_html(index=False)
        if risk is not None:
            rows += "<h2>At-Risk Vehicles</h2>" + risk.sort_values(
                "total_faults", ascending=False).head(15).to_html(index=False)
        with open(out_html, "w") as f:
            f.write(f"<html><head><title>EV Fleet Dashboard</title></head><body>{rows}</body></html>")
        print(f"[info] Bokeh unavailable ({e.__class__.__name__}); wrote HTML dashboard to {out_html}")


if __name__ == "__main__":
    main()
