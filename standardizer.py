import re
from pathlib import Path

from datetime import time, timedelta

import pandas as pd

from configs import (
    REQUIRED_COLUMNS,
    SUPPORTED_FILE_EXTENSIONS,
    STANDARDIZED_FILE_NAME,
    AUDIT_FILE_NAME,
    STANDARDIZATION_WARNING_FILE_NAME,
    DUPLICATE_COLUMNS,
)

COLUMN_ALIASES = {
    "swimmer_name": [
        "swimmer_name",
        "swimmer",
        "athlete",
        "athlete_name",
        "name",
    ],
    "age": [
        "age",
        "swimmer_age",
        "athlete_age",
        "age_of_swimmer",
    ],
    "team": [
        "team",
        "team_name",
        "club",
    ],
    "event": [
        "event",
        "event_name",
        "stroke",
        "race",
    ],
    "meet_date": [
        "meet_date",
        "meetdate",
        "date",
        "race_date",
        "date_of_race",
    ],
    "time_seconds": [
        "time_seconds",
        "time",
        "result",
        "seconds",
        "final_time",
        "time_final",
    ],
    "coach_name": [
        "coach_name",
        "coach",
    ],
}


def add_warning(warnings, source_file, row_number, column_name, original_value, warning_message):
    """Add one standardization warning to the warning list."""
    warnings.append(
        {
            "source_file": source_file,
            "row_number": row_number,
            "column_name": column_name,
            "original_value": original_value,
            "warning_message": warning_message,
        }
    )


def read_coach_file(filename):
    """Read one supported coach CSV or Excel file."""
    file_path = Path(filename)

    if not file_path.exists():
        print(f"Error: File not found: {filename}")
        return None

    if not file_path.is_file():
        print(f"Error: {filename} is not a file.")
        return None

    if file_path.stat().st_size == 0:
        print(f"Warning: {file_path.name} is completely empty (0 bytes).")
        return None

    try:
        if file_path.suffix.lower() == ".csv":
            df = pd.read_csv(file_path)
        elif file_path.suffix.lower() == ".xlsx":
            df = pd.read_excel(file_path)
        else:
            print(f"Unsupported file type: {file_path.suffix}")
            return None

        if df.empty:
            print(f"Warning: {file_path.name} contains headers but no data rows.")
            return None

        return df

    except Exception as error:
        print(f"Could not read {file_path.name}: {error}")
        return None


def normalize_column_name(column_name):
    """Convert a column name to the project's standard header style."""
    column_name = str(column_name).strip().lower()
    column_name = re.sub(r"[\s\-_]+", "_", column_name)
    column_name = re.sub(r"_+", "_", column_name)
    return column_name.strip("_")


def normalize_dataframe_columns(df):
    """Normalize all column names in a DataFrame."""
    df = df.copy()
    df.columns = [normalize_column_name(column) for column in df.columns]
    return df


def clean_text(value):
    """Trim text values and convert blank values to pandas NA."""
    if pd.isna(value):
        return pd.NA

    value = str(value).strip()

    if value == "" or value.lower() == "nan":
        return pd.NA

    return value

def normalize_event(value):
    """Convert equivalent event names into one canonical format."""
    value = clean_text(value)

    if pd.isna(value):
        return pd.NA

    value = str(value).strip().lower()
    value = value.replace("_", " ")
    value = re.sub(r"\s+", " ", value)

    parts = value.split(" ", 1)

    if len(parts) != 2:
        return value

    distance, stroke = parts

    stroke_aliases = {
        "free": "Free",
        "freestyle": "Free",
        "back": "Back",
        "backstroke": "Back",
        "breast": "Breast",
        "breaststroke": "Breast",
        "fly": "Fly",
        "butterfly": "Fly",
        "im": "IM",
        "medley": "IM",
        "individual medley": "IM",
    }

    canonical_stroke = stroke_aliases.get(stroke)

    if canonical_stroke is None:
        return f"{distance} {stroke.title()}"

    return f"{distance} {canonical_stroke}"

def build_column_mapping(df):
    """Map alternate coach column names to required standard columns."""
    mapping = {}
    missing = []

    for standard_col, aliases in COLUMN_ALIASES.items():
        found = False

        for alias in aliases:
            normalized_alias = normalize_column_name(alias)

            if normalized_alias in df.columns:
                mapping[normalized_alias] = standard_col
                found = True
                break

        if not found:
            missing.append(standard_col)

    return mapping, missing

def convert_time_to_seconds(value):
    """
    Convert a swim time into seconds without applying validation limits.

    Supports:
    - Numeric seconds
    - Strings such as "62.45"
    - Strings such as "1:02.45"
    - datetime.time objects
    - datetime.timedelta objects
    - pandas Timedelta objects
    """
    if pd.isna(value):
        return None

    try:
        # Excel/Python time object
        if isinstance(value, time):
            return (
                value.hour * 3600
                + value.minute * 60
                + value.second
                + value.microsecond / 1_000_000
            )

        # Python or pandas timedelta object
        if isinstance(value, (timedelta, pd.Timedelta)):
            total_seconds = value.total_seconds()

            if total_seconds < 0:
                return None

            return float(total_seconds)

        # Already stored as seconds
        if isinstance(value, (int, float)):
            return float(value)

        # String input
        value = str(value).strip()

        if value == "" or value.lower() == "nan":
            return None

        # Minutes:seconds format
        if ":" in value:
            minutes, sec = value.split(":", 1)

            minutes = int(minutes)
            sec = float(sec)

            if minutes < 0 or sec < 0 or sec >= 60:
                return None

            return minutes * 60 + sec

        # Plain numeric string
        return float(value)

    except (ValueError, TypeError):
        return None

def convert_age(value):
    """Convert age to an integer without applying validation limits."""
    if pd.isna(value):
        return pd.NA

    age = pd.to_numeric(value, errors="coerce")

    if pd.isna(age):
        return pd.NA

    if float(age) % 1 != 0:
        return pd.NA

    return int(age)


def convert_date(value):
    """
    Convert a date value into a pandas datetime value.

    Raw numeric values are rejected because they can otherwise
    be interpreted as Unix-based timestamps rather than real
    coach-entered dates.
    """
    if pd.isna(value):
        return pd.NaT

    if isinstance(value, (int, float)):
        return pd.NaT

    value = str(value).strip()

    if value == "" or value.lower() == "nan":
        return pd.NaT

    return pd.to_datetime(value, errors="coerce")


def standardize_coach_file(filename):
    """Standardize one coach file and return standardized rows plus warnings."""
    source_file = Path(filename).name
    df = read_coach_file(filename)

    if df is None:
        return None, pd.DataFrame()

    df = normalize_dataframe_columns(df)
    warnings = []

    mapping, missing_columns = build_column_mapping(df)

    for column in missing_columns:
        add_warning(
            warnings,
            source_file,
            None,
            column,
            None,
            "missing required column",
        )

    df = df.rename(columns=mapping)

    columns_present = {
        column for column in df.columns if column in REQUIRED_COLUMNS
    }

    for column in REQUIRED_COLUMNS:
        if column not in df.columns:
            df[column] = pd.NA

    standardized_rows = []

    for index, row in df.iterrows():
        row_number = index + 2
        new_row = {
            "source_file": source_file,
            "row_number": row_number,
        }

        for column in ["swimmer_name", "team", "event", "coach_name"]:
            if column not in columns_present:
                value = pd.NA
            elif column == "event":
                value = normalize_event(row[column])
            else:
                value = clean_text(row[column])

            if pd.isna(value) and column in columns_present:
                add_warning(
                    warnings,
                    source_file,
                    row_number,
                    column,
                    None,
                    "missing required value",
                )

            new_row[column] = value

        if "age" in columns_present:
            original_age = row["age"]
            converted_age = convert_age(original_age)

            if pd.isna(converted_age):
                add_warning(
                    warnings,
                    source_file,
                    row_number,
                    "age",
                    original_age,
                    "missing or invalid age",
                )

            new_row["age"] = converted_age
        else:
            new_row["age"] = pd.NA

        if "meet_date" in columns_present:
            original_date = row["meet_date"]
            converted_date = convert_date(original_date)

            if pd.isna(converted_date):
                add_warning(
                    warnings,
                    source_file,
                    row_number,
                    "meet_date",
                    original_date,
                    "missing or invalid date",
                )

            new_row["meet_date"] = (
                converted_date.strftime("%Y-%m-%d")
                if not pd.isna(converted_date)
                else pd.NA
            )
        else:
            new_row["meet_date"] = pd.NA

        if "time_seconds" in columns_present:
            original_time = row["time_seconds"]
            converted_time = convert_time_to_seconds(original_time)

            if converted_time is None:
                add_warning(
                    warnings,
                    source_file,
                    row_number,
                    "time_seconds",
                    original_time,
                    "missing or invalid time",
                )

            new_row["time_seconds"] = converted_time
        else:
            new_row["time_seconds"] = None

        standardized_rows.append(new_row)

    standardized_df = pd.DataFrame(standardized_rows)

    if not standardized_df.empty:
        standardized_df = standardized_df[
            REQUIRED_COLUMNS + ["source_file", "row_number"]
        ]

    warnings_df = pd.DataFrame(
        warnings,
        columns=[
            "source_file",
            "row_number",
            "column_name",
            "original_value",
            "warning_message",
        ],
    )

    return standardized_df, warnings_df


def find_duplicate_records(df):
    """Find records with the same swimmer, event, date, and time."""
    valid_keys_mask = (
        df["swimmer_name"].notna()
        & (df["swimmer_name"] != "")
        & df["event"].notna()
        & (df["event"] != "")
        & df["meet_date"].notna()
        & (df["meet_date"] != "")
        & df["time_seconds"].notna()
    )

    valid_df = df[valid_keys_mask]

    duplicate_mask = valid_df.duplicated(
    subset=DUPLICATE_COLUMNS,
    keep="first",
)

    return valid_df.loc[duplicate_mask].copy()


def create_duplicate_warnings(duplicates):
    """Create warning rows for duplicate swim records."""
    warnings = []

    if duplicates.empty:
        return pd.DataFrame(
            columns=[
                "source_file",
                "row_number",
                "column_name",
                "original_value",
                "warning_message",
            ]
        )

    for _, row in duplicates.iterrows():
        warnings.append(
            {
                "source_file": row["source_file"],
                "row_number": row["row_number"],
                "column_name": "all_keys",
                "original_value": (
                    f"Swimmer: {row['swimmer_name']}, "
                    f"Event: {row['event']}, "
                    f"Date: {row['meet_date']}, "
                    f"Time: {row['time_seconds']}"
                ),
                "warning_message": "duplicate record",
            }
        )

    return pd.DataFrame(warnings)


def validate_input_folder(folder):
    """Check that the input folder exists and contains supported files."""
    folder = Path(folder)

    if not folder.exists():
        print(f"Input folder does not exist: {folder}")
        return False

    if not folder.is_dir():
        print(f"Path is not a directory: {folder}")
        return False

    supported_files = [
        file
        for file in folder.iterdir()
        if file.suffix.lower() in SUPPORTED_FILE_EXTENSIONS
    ]

    if not supported_files:
        print("No supported CSV or Excel files found.")
        return False

    return True


def process_coach_folder(input_folder):
    """Standardize every supported coach file in one folder."""
    folder = Path(input_folder)

    if not validate_input_folder(folder):
        return None, pd.DataFrame()

    all_data = []
    warning_frames = []

    supported_files = sorted(
        [
            file
            for file in folder.iterdir()
            if file.suffix.lower() in SUPPORTED_FILE_EXTENSIONS
        ]
    )

    for file in supported_files:
        print(f"Processing {file.name}")

        standardized_df, warnings_df = standardize_coach_file(file)

        if standardized_df is not None and not standardized_df.empty:
            all_data.append(standardized_df)

        if not warnings_df.empty:
            warning_frames.append(warnings_df)

    if not all_data:
        return None, pd.DataFrame()

    combined = pd.concat(all_data, ignore_index=True)

    duplicate_rows = find_duplicate_records(combined)
    duplicate_warnings = create_duplicate_warnings(duplicate_rows)

    if not duplicate_warnings.empty:
        warning_frames.append(duplicate_warnings)

    if warning_frames:
        warnings_df = pd.concat(warning_frames, ignore_index=True)
    else:
        warnings_df = pd.DataFrame(
            columns=[
                "source_file",
                "row_number",
                "column_name",
                "original_value",
                "warning_message",
            ]
        )

    return combined, warnings_df


def standardize_files(input_folder, output_folder):
    """
    Standardize all supported coach files in a folder.

    Creates the standardized data file, audit file, and warning report,
    then returns their paths and processing statistics.
    """
    input_folder = Path(input_folder)
    output_folder = Path(output_folder)

    try:
        output_folder.mkdir(parents=True, exist_ok=True)

        standardized_df, warnings_df = process_coach_folder(input_folder)

        if standardized_df is None or standardized_df.empty:
            return {
                "success": False,
                "message": "No coach data could be standardized.",
                "files": {},
                "stats": {},
            }

        final_output = standardized_df.drop(
            columns=["source_file", "row_number"],
            errors="ignore",
        )

        standardized_file = output_folder / STANDARDIZED_FILE_NAME
        audit_file = output_folder / AUDIT_FILE_NAME
        warning_file = output_folder / STANDARDIZATION_WARNING_FILE_NAME

        final_output.to_excel(standardized_file, index=False)
        standardized_df.to_excel(audit_file, index=False)
        warnings_df.to_excel(warning_file, index=False)

        return {
            "success": True,
            "message": "Standardization completed successfully.",
            "files": {
                "standardized_file": standardized_file,
                "audit_file": audit_file,
                "warning_file": warning_file,
            },
            "stats": {
                "files_processed": int(
                    standardized_df["source_file"].nunique()
                ),
                "rows_processed": len(standardized_df),
                "warnings": len(warnings_df),
            },
        }

    except PermissionError:
        return {
            "success": False,
            "message": (
                "Standardization output could not be saved. "
                "One of the output files may be open in Excel."
            ),
            "files": {},
            "stats": {},
        }

    except Exception as error:
        return {
            "success": False,
            "message": f"Unexpected standardization error: {error}",
            "files": {},
            "stats": {},
        }