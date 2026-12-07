"""Calibrate the DHT11 and thermistor against the reference thermometer.

Run from the project folder:  python -m analysis.calibrate
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")          # save plots to files without opening windows
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analysis.thermistor import adc_to_celsius

DATA = Path("data")
OUT = Path("docs")
REF_SPEC_C = 0.3               # reference thermometer accuracy (manufacturer spec)
FIT_POINTS = [1, 3, 4]         # points used to fit; the rest are check points
LIMITS_C = {"DHT11": 1.0, "Thermistor": 0.5}   # acceptance criteria (test plan)

BEFORE_COLOR = "#f47230"       # orange
AFTER_COLOR = "#257de0"        # blue


def load_window(csv_path, start, end):
    """Sensor readings between start and end (inclusive), as °C columns."""
    d = pd.read_csv(csv_path, parse_dates=["timestamp"])
    w = d[(d["timestamp"] >= start) & (d["timestamp"] <= end)].copy()
    w["thermistor_c"] = adc_to_celsius(w["thermistor_adc"])
    return w


def summarize(ref_row):
    """Mean, noise and uncertainty for one test point."""
    start = pd.Timestamp(ref_row["start_time"])
    end = pd.Timestamp(ref_row["end_time"])
    w = load_window(DATA / ref_row["file"], start, end)

    ref = (ref_row["ref_start_c"] + ref_row["ref_end_c"]) / 2
    drift = abs(ref_row["ref_end_c"] - ref_row["ref_start_c"])
    # Reference uncertainty: spec and drift during the window, added in quadrature.
    u_ref = np.sqrt(REF_SPEC_C**2 + (drift / 2) ** 2)

    rows = []
    for name, col in [("DHT11", "dht_temp_c"), ("Thermistor", "thermistor_c")]:
        x = w[col].dropna()            # drop failed DHT11 reads (nan)
        rows.append({
            "point": int(ref_row["point"]),
            "sensor": name,
            "ref_c": ref,
            "u_ref_c": u_ref,
            "n": len(x),
            "mean_c": x.mean(),
            "noise_sd_c": x.std(ddof=1),
            "u_mean_c": x.std(ddof=1) / np.sqrt(len(x)),   # standard error of the mean
            "used_in_fit": int(ref_row["point"]) in FIT_POINTS,
        })
    return rows


def fit_and_score(df):
    """Fit reference = slope * sensor + intercept, then compute errors."""
    results, fits = [], {}
    for name, g in df.groupby("sensor"):
        fit = g[g["used_in_fit"]]
        slope, intercept = np.polyfit(fit["mean_c"], fit["ref_c"], 1)
        fits[name] = (slope, intercept)
        g = g.copy()
        g["corrected_c"] = slope * g["mean_c"] + intercept
        g["error_before_c"] = g["mean_c"] - g["ref_c"]
        g["error_after_c"] = g["corrected_c"] - g["ref_c"]
        g["u_error_c"] = np.sqrt(g["u_ref_c"] ** 2 + g["u_mean_c"] ** 2)
        results.append(g)
    return pd.concat(results).sort_values(["sensor", "ref_c"]), fits


def plot_errors(res):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, (name, g) in zip(axes, res.groupby("sensor")):
        lim = LIMITS_C[name]
        ax.axhspan(-lim, lim, color="0.92", zorder=0, label=f"Pass band (±{lim} °C)")
        ax.axhline(0, color="0.6", lw=1)
        ax.errorbar(g["ref_c"], g["error_before_c"], yerr=g["u_error_c"], fmt="o--",
                    color=BEFORE_COLOR, lw=2, ms=8, capsize=3, label="Before calibration")
        ax.errorbar(g["ref_c"], g["error_after_c"], yerr=g["u_error_c"], fmt="s-",
                    color=AFTER_COLOR, lw=2, ms=8, capsize=3, label="After calibration")
        for _, r in g[~g["used_in_fit"]].iterrows():
            ax.annotate("check point", (r["ref_c"], r["error_after_c"]),
                        xytext=(6, -14), textcoords="offset points", fontsize=8, color="0.35")
        ax.set_title(name)
        ax.set_xlabel("Reference temperature (°C)")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="0.9")
    axes[0].set_ylabel("Sensor − reference (°C)")
    axes[1].legend(frameon=False, fontsize=8, loc="upper right")
    fig.suptitle("Temperature error before and after linear calibration")
    fig.tight_layout()
    fig.savefig(OUT / "figures" / "errors_before_after.png", dpi=150)


def plot_raw_vs_reference(res, fits):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    lo, hi = res["ref_c"].min() - 3, res["ref_c"].max() + 3
    for ax, (name, g) in zip(axes, res.groupby("sensor")):
        ax.plot([lo, hi], [lo, hi], color="0.6", lw=1, label="Perfect agreement")
        ax.plot(g["ref_c"], g["mean_c"], "o", color=BEFORE_COLOR, ms=8, label="Raw sensor")
        ax.plot(g["ref_c"], g["corrected_c"], "s", color=AFTER_COLOR, ms=8,
                mfc="none", mew=2, label="Calibrated sensor")
        slope, intercept = fits[name]
        ax.set_title(f"{name}  (correction: {slope:.3f}·x {intercept:+.2f})")
        ax.set_xlabel("Reference temperature (°C)")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Sensor reading (°C)")
    axes[1].legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "figures" / "raw_vs_reference.png", dpi=150)


def main():
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    refs = pd.read_csv(DATA / "reference_readings.csv")
    df = pd.DataFrame([row for _, r in refs.iterrows() for row in summarize(r)])
    res, fits = fit_and_score(df)

    cols = ["sensor", "point", "used_in_fit", "ref_c", "mean_c", "noise_sd_c", "n",
            "error_before_c", "error_after_c", "u_error_c"]
    res[cols].round(2).to_csv(OUT / "results_table.csv", index=False)
    print(res[cols].round(2).to_string(index=False))

    print()
    for name, g in res.groupby("sensor"):
        slope, intercept = fits[name]
        rms_b = np.sqrt((g["error_before_c"] ** 2).mean())
        rms_a = np.sqrt((g["error_after_c"] ** 2).mean())
        worst = g["error_after_c"].abs().max()
        verdict = "PASS" if worst <= LIMITS_C[name] else "FAIL"
        print(f"{name}: corrected = {slope:.4f} * reading {intercept:+.3f}")
        print(f"  RMS error before {rms_b:.2f} °C -> after {rms_a:.2f} °C")
        print(f"  worst |error| after {worst:.2f} °C vs limit {LIMITS_C[name]} °C: {verdict}")

    plot_errors(res)
    plot_raw_vs_reference(res, fits)
    print("\nSaved docs/results_table.csv and plots in docs/figures/")


if __name__ == "__main__":
    main()
