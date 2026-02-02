"""
Net change in sequestered carbon from NEE and contribution to temperature feedback.
"""
from pathlib import Path
import numpy as np
import xarray as xr
from . import config as cfg
from .load import load_ensemble_mean_periods


def net_sequestered_change_2100(data_root: Path) -> dict:
    data_root = Path(data_root or cfg.DATA_ROOT)
    periods = load_ensemble_mean_periods(data_root, "NEE")
    base_nee = periods["baseline"]["NEE"].mean(dim="time")
    nee_2100 = periods["period_2100"]["NEE"].mean(dim="time")
    diff_nee = base_nee - nee_2100
    sec_yr = 365.25 * 86400
    R = 6.371e6
    if "lat" in diff_nee.coords and "lon" in diff_nee.coords:
        lat = np.deg2rad(diff_nee["lat"])
        dlat, dlon = np.deg2rad(0.9), np.deg2rad(1.25)
        if lat.ndim == 1:
            area = R * R * np.cos(lat) * dlat * dlon
            area = xr.DataArray(area, dims=["lat"], coords={"lat": diff_nee["lat"]})
            area = area * xr.ones_like(diff_nee["lon"])
        else:
            area = R * R * np.cos(lat) * dlat * dlon
            area = xr.DataArray(area, dims=diff_nee.dims, coords=diff_nee.coords)
    else:
        area = 1.0
    flux_gtc_per_yr = (diff_nee * area * sec_yr).sum(skipna=True) * 1e-15
    net_change_gtc_decade = float(flux_gtc_per_yr.values) * 10
    return {
        "mean_nee_baseline_gCm2s": float(periods["baseline"]["NEE"].mean().values),
        "mean_nee_2100_gCm2s": float(periods["period_2100"]["NEE"].mean().values),
        "flux_diff_gtc_per_yr": float(flux_gtc_per_yr.values),
        "net_change_sequestered_gtc_2091_2100": net_change_gtc_decade,
    }


def carbon_to_temperature_feedback(delta_gtc: float) -> dict:
    delta_ppm = -delta_gtc / cfg.GTC_PER_PPM_CO2
    C0 = 400.0
    rf_wm2 = 5.35 * (delta_ppm / C0)
    dT = cfg.ECS_DEGC * (rf_wm2 / cfg.RF_PER_DOUBLING_W_M2)
    return {
        "delta_gtc": delta_gtc,
        "equivalent_delta_CO2_ppm": delta_ppm,
        "radiative_forcing_W_per_m2": rf_wm2,
        "equivalent_temperature_change_degC": dT,
    }


def run_carbon_analysis(data_root: Path = None) -> dict:
    data_root = data_root or cfg.DATA_ROOT
    carbon = net_sequestered_change_2100(data_root)
    delta_gtc = carbon["net_change_sequestered_gtc_2091_2100"]
    feedback = carbon_to_temperature_feedback(delta_gtc)
    return {"carbon": carbon, "temperature_feedback": feedback}
