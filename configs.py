from pathlib import Path


# =========================
# PROJECT PATHS
# =========================

BASE_DIR = Path(__file__).resolve().parent

INPUT_FOLDER = BASE_DIR / "inputs" / "coach_files"

OUTPUT_FOLDER = BASE_DIR / "outputs"
RUNS_OUTPUT_FOLDER = OUTPUT_FOLDER / "runs"
STANDARDIZED_OUTPUT_FOLDER = OUTPUT_FOLDER / "standardized"
VALIDATION_OUTPUT_FOLDER = OUTPUT_FOLDER / "validation"
ANALYSIS_OUTPUT_FOLDER = OUTPUT_FOLDER / "analysis"
CHART_OUTPUT_FOLDER = OUTPUT_FOLDER / "charts"
LOG_OUTPUT_FOLDER = OUTPUT_FOLDER / "logs"


# =========================
# SUPPORTED FILE TYPES
# =========================

SUPPORTED_FILE_EXTENSIONS = {".csv", ".xlsx"}


# =========================
# REQUIRED COLUMNS
# =========================

REQUIRED_COLUMNS = [
    "swimmer_name",
    "age",
    "team",
    "event",
    "meet_date",
    "time_seconds",
    "coach_name",
]


# =========================
# VALIDATION LIMITS
# =========================

MIN_AGE = 5
MAX_AGE = 25

MIN_TIME_SECONDS = 0
MAX_TIME_SECONDS = 2000


# =========================
# VALID EVENTS
# =========================

# Common individual swim events. Add or remove events if your project
# later needs a different competition format.
VALID_EVENTS = {
    "25 Free",
    "50 Free",
    "100 Free",
    "200 Free",
    "500 Free",
    "1000 Free",
    "1650 Free",
    "25 Back",
    "50 Back",
    "100 Back",
    "200 Back",
    "25 Breast",
    "50 Breast",
    "100 Breast",
    "200 Breast",
    "25 Fly",
    "50 Fly",
    "100 Fly",
    "200 Fly",
    "100 IM",
    "200 IM",
    "400 IM",
}


# =========================
# DUPLICATE IDENTIFICATION
# =========================

DUPLICATE_COLUMNS = [
    "swimmer_name",
    "event",
    "meet_date",
    "time_seconds",
]


# =========================
# STANDARDIZER OUTPUT FILES
# =========================

STANDARDIZED_FILE_NAME = "standardized_swim_data.xlsx"
AUDIT_FILE_NAME = "standardized_swim_data_audit.xlsx"
STANDARDIZATION_WARNING_FILE_NAME = "standardization_warnings.xlsx"


# =========================
# VALIDATOR OUTPUT FILES
# =========================

VALID_FILE_NAME = "valid_swim_data.xlsx"
INVALID_FILE_NAME = "invalid_swim_data.xlsx"
VALIDATION_REPORT_FILE_NAME = "validation_report.xlsx"


# =========================
# ANALYZER OUTPUT FILES
# =========================

SWIMMER_SUMMARY_FILE_NAME = "swimmer_summary.xlsx"
EVENT_RANKINGS_FILE_NAME = "event_rankings.xlsx"
COACH_SUMMARY_FILE_NAME = "coach_summary.xlsx"