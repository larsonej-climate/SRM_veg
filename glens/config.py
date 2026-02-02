"""
Configuration for GLENS (Geoengineering Large Ensemble) analysis.
Data: CESM1(WACCM) Stratospheric Aerosol Geoengineering, d651064.
"""
from pathlib import Path

DATA_ROOT = Path("/Users/ejl_harvard/Desktop/GLENS/DATA")
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

BASELINE_YEARS = (2020, 2030)
PERIOD_2050 = (2041, 2050)
PERIOD_2100 = (2091, 2100)

ENSEMBLE_IDS = ["001", "002", "003"]

RADIATION_VARS = ["FSDSND", "FSDSNI", "FSDSVD", "FSDSVI", "SABV"]
VEGETATION_VARS = ["LAISUN", "LAISHA", "NEE", "NPP", "GPP"]
LAI_VARS = ["LAISUN", "LAISHA"]

ALL_MAP_VARS = RADIATION_VARS + VEGETATION_VARS

GTC_PER_PPM_CO2 = 2.12
RF_PER_DOUBLING_W_M2 = 3.7
ECS_DEGC = 3.0
SEC_PER_MONTH = 365.25 / 12 * 86400
