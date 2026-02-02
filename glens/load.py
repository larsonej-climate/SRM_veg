"""
Load GLENS land monthly netCDF by variable and time period; compute ensemble means.
"""
from pathlib import Path
import xarray as xr
import numpy as np
from . import config as cfg


def _year_range_to_file_suffix(y0: int, y1: int) -> str:
    return f"{y0}01-{y1}12"


def _decade_chunks(year0: int, year1: int):
    y = (year0 // 10) * 10
    while y <= year1:
        yield y, y + 9
        y += 10


def _find_files(data_root: Path, var: str, year0: int, year1: int):
    candidates = []
    subdir = data_root / var
    for y0, y1 in _decade_chunks(year0, year1):
        suffix = _year_range_to_file_suffix(y0, y1)
        if subdir.is_dir():
            for p in subdir.glob(f"*{var}*{suffix}*.nc"):
                candidates.append(p)
        for p in data_root.glob(f"*{var}*{suffix}*.nc"):
            candidates.append(p)
    return sorted(set(candidates))


def load_period(data_root: Path, var: str, year0: int, year1: int) -> xr.Dataset:
    files = _find_files(data_root, var, year0, year1)
    if not files:
        raise FileNotFoundError(f"No files for {var} over {year0}-{year1} in {data_root}")
    by_member = {}
    for f in files:
        parts = f.stem.split(".")
        ens = "001"
        for i, p in enumerate(parts):
            if p == "eq" and i + 1 < len(parts):
                ens = parts[i + 1]
                break
        by_member.setdefault(ens, []).append(f)
    members = []
    for ens, flist in sorted(by_member.items()):
        chunks = []
        for f in sorted(flist):
            ds = xr.open_dataset(f)
            if var in ds:
                da = ds[var]
            else:
                data_vars = [v for v in ds.data_vars if "time" in ds[v].dims]
                if not data_vars:
                    ds.close()
                    continue
                da = ds[data_vars[0]]
            chunks.append(da)
            ds.close()
        if chunks:
            members.append(xr.concat(chunks, dim="time"))
    if not members:
        raise ValueError(f"No data loaded for {var} {year0}-{year1}")
    combined = xr.concat(members, dim="member")
    if "time" in combined.coords:
        combined = combined.sel(
            time=(combined.time.dt.year >= year0) & (combined.time.dt.year <= year1)
        )
    out = combined.mean(dim="member")
    out.name = var
    return out.to_dataset()


def get_lat_lon(ds: xr.Dataset):
    if "lat" in ds and "lon" in ds:
        lat, lon = ds["lat"], ds["lon"]
        if lat.ndim == 1 and lon.ndim == 1:
            return np.meshgrid(lon.values, lat.values)
        return lat.values, lon.values
    return None, None


def load_ensemble_mean_periods(data_root: Path, var: str):
    baseline = load_period(data_root, var, cfg.BASELINE_YEARS[0], cfg.BASELINE_YEARS[1])
    p2050 = load_period(data_root, var, cfg.PERIOD_2050[0], cfg.PERIOD_2050[1])
    p2100 = load_period(data_root, var, cfg.PERIOD_2100[0], cfg.PERIOD_2100[1])
    return {"baseline": baseline, "period_2050": p2050, "period_2100": p2100}


def change_maps(data_root: Path, var: str):
    periods = load_ensemble_mean_periods(data_root, var)
    base = periods["baseline"][var].mean(dim="time")
    p50 = periods["period_2050"][var].mean(dim="time")
    p100 = periods["period_2100"][var].mean(dim="time")
    return (p50 - base), (p100 - base)
