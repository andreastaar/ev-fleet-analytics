"""Unit tests for transforms and detectors."""
import pandas as pd

from src.fault_detection import detect
from src.energy_analytics import analyze


def _fake_daily():
    return pd.DataFrame({
        "vin": ["A", "A", "B", "B"],
        "date": ["2026-01-01", "2026-01-02", "2026-01-01", "2026-01-02"],
        "avg_health": [0.99, 0.98, 0.80, 0.78],   # B is degrading
        "max_motor_temp": [70, 72, 99, 101],       # B is hot
        "max_cell_imbalance": [0.01, 0.02, 0.08, 0.09],
        "fault_count": [0, 1, 5, 7],
    })


def test_detect_flags_degrading_vehicle():
    veh = detect(_fake_daily())
    b = veh[veh["vin"] == "B"].iloc[0]
    assert b["at_risk"], "vehicle B should be flagged at-risk"
    a = veh[veh["vin"] == "A"].iloc[0]
    assert not a["flag_thermal"], "healthy vehicle A should not be thermal-flagged"


def test_energy_peaks():
    charging = pd.DataFrame({
        "vin": ["A"] * 6,
        "hr": [23, 23, 23, 2, 2, 14],
        "start_soc": [40, 50, 60, 30, 45, 55],
        "end_soc": [60, 70, 80, 50, 65, 75],
    })
    load, peak, eff = analyze(charging)
    assert 23 in peak, "hour 23 should be a peak-demand window"
    assert 0 < eff <= 100
