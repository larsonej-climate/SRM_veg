"""
Plot global maps of change (2050 and 2100 vs baseline) for GLENS variables.
"""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

try:
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    HAS_CARTOPY = True
except ImportError:
    HAS_CARTOPY = False

from . import config as cfg
from .load import get_lat_lon


def _get_plot_coords(da):
    ds = da.to_dataset(name=da.name)
    a, b = get_lat_lon(ds)

    if a is None or b is None:
        return None, None

    a = np.asarray(a)
    b = np.asarray(b)

    # Identify which is lat vs lon by value range
    if np.nanmax(np.abs(a)) <= 90 and np.nanmax(np.abs(b)) > 90:
        lat, lon = a, b
    elif np.nanmax(np.abs(b)) <= 90 and np.nanmax(np.abs(a)) > 90:
        lat, lon = b, a
    else:
        raise ValueError("Could not unambiguously identify lat/lon")

    # Build grids
    if lat.ndim == 1 and lon.ndim == 1:
        lon2d, lat2d = np.meshgrid(lon, lat)
    else:
        lon2d, lat2d = lon, lat

    return lon2d, lat2d


def _infer_cmap_limits(da, symmetric=True):
    valid = np.ma.masked_invalid(da.values).compressed()
    if valid.size == 0:
        return 0.0, 0.0
    if symmetric:
        lim = np.nanmax(np.abs(valid))
        return -lim, lim
    return np.nanpercentile(valid, 2), np.nanpercentile(valid, 98)


def plot_change_map(da_change, title, out_path, units="", symmetric_cmap=True):
    fig = plt.figure(figsize=(12, 6))
    if HAS_CARTOPY:
        ax = fig.add_subplot(1, 1, 1, projection=ccrs.Robinson(central_longitude=0))
        ax.add_feature(cfeature.LAND, facecolor="lightgray", zorder=0)
        ax.add_feature(cfeature.COASTLINE, zorder=1)
        ax.set_global()
    else:
        ax = fig.add_subplot(1, 1, 1)

    lons, lats = _get_plot_coords(da_change)
    if lons is None:
        ax.text(0.5, 0.5, "No lat/lon in data", ha="center", va="center")
        fig.suptitle(title)
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return

    vmin, vmax = _infer_cmap_limits(da_change, symmetric=symmetric_cmap)
    if symmetric_cmap:
        cmap, norm = "RdBu_r", mcolors.TwoSlopeNorm(vmin=vmin, vcenter=0, vmax=vmax)
    else:
        cmap, norm = "viridis", mcolors.Normalize(vmin=vmin, vmax=vmax)

    print("da shape:", da_change.values.shape)
    print("lats shape:", lats.shape)
    print("lons shape:", lons.shape)

    Z = da_change.values.T
    if Z.shape == (lons.shape[1], lons.shape[0]):
        Z = Z.T

    if HAS_CARTOPY:
        plot = ax.pcolormesh(
            lons, lats, Z,
            transform=ccrs.PlateCarree(),
            cmap=cmap, norm=norm,
            shading="auto",
        )
    else:
        plot = ax.pcolormesh(lons, lats, Z, cmap=cmap, norm=norm, shading="auto")
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")

    fig.colorbar(plot, ax=ax, shrink=0.7).set_label(units or getattr(da_change, "units", ""))
    ax.set_title(title)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def run_all_maps(data_root=None, output_dir=None):
    data_root = data_root or cfg.DATA_ROOT
    output_dir = Path(output_dir or cfg.OUTPUT_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)

    units_hint = {
        "FSDSND": "W/m²", "FSDSNI": "W/m²", "FSDSVD": "W/m²", "FSDSVI": "W/m²",
        "SABV": "", "LAISUN": "", "LAISHA": "", "NEE": "gC/m²/s", "NPP": "gC/m²/s", "GPP": "gC/m²/s",
    }

    from .load import change_maps as load_change_maps
    for var in cfg.ALL_MAP_VARS:
        try:
            change_2050, change_2100 = load_change_maps(data_root, var)
        except Exception as e:
            print(f"Skip {var}: {e}")
            continue
        units = units_hint.get(var, "")
        plot_change_map(change_2050, f"{var} change (2041–2050 vs 2020–2030)", output_dir / f"{var}_change_2050.png", units)
        plot_change_map(change_2100, f"{var} change (2091–2100 vs 2020–2030)", output_dir / f"{var}_change_2100.png", units)
        print(f"Saved maps for {var}")
