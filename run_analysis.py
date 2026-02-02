#!/usr/bin/env python3
"""
Run GLENS analysis: global change maps (2050, 2100) and carbon/temperature feedback.
"""
import argparse
from pathlib import Path

from glens import config as cfg
from glens.maps import run_all_maps
from glens.carbon import run_carbon_analysis


def main():
    p = argparse.ArgumentParser(description="GLENS vegetation & radiation analysis")
    p.add_argument("--maps", action="store_true", help="Generate global change maps")
    p.add_argument("--carbon", action="store_true", help="Run carbon sequestration & temperature feedback")
    p.add_argument("--data-dir", type=Path, default=None, help="Override GLENS data root")
    args = p.parse_args()
    if not args.maps and not args.carbon:
        args.maps = args.carbon = True

    data_root = args.data_dir or cfg.DATA_ROOT
    if not data_root.is_dir():
        print(f"Data root not found: {data_root}")
        print("Set glens/config.py DATA_ROOT or use --data-dir.")
        return 1

    if args.maps:
        print("Generating change maps...")
        #print("da shape:", da_change.values.shape)
        #print("lats shape:", lats.shape)
        #print("lons shape:", lons.shape)
        run_all_maps(data_root=data_root, output_dir=cfg.OUTPUT_DIR)
        print(f"Maps saved to {cfg.OUTPUT_DIR}")

    if args.carbon:
        print("Running carbon and temperature-feedback analysis...")
        result = run_carbon_analysis(data_root=data_root)
        print("\n--- Carbon (NEE-based, 2091–2100 vs 2020–2030) ---")
        for k, v in result["carbon"].items():
            print(f"  {k}: {v}")
        print("\n--- Temperature feedback (from net sequestered C) ---")
        for k, v in result["temperature_feedback"].items():
            print(f"  {k}: {v}")
        out = cfg.OUTPUT_DIR / "carbon_temperature_summary.txt"
        with open(out, "w") as f:
            f.write("Carbon (NEE-based)\n")
            for k, v in result["carbon"].items():
                f.write(f"  {k}: {v}\n")
            f.write("\nTemperature feedback\n")
            for k, v in result["temperature_feedback"].items():
                f.write(f"  {k}: {v}\n")
        print(f"\nSummary written to {out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
