from pathlib import Path

import pandas as pd

from configs import (
    REQUIRED_COLUMNS,
    MIN_AGE,
    MAX_AGE,
    MIN_TIME_SECONDS,
    MAX_TIME_SECONDS,
    VALID_EVENTS,
    DUPLICATE_COLUMNS,
    VALID_FILE_NAME,
    INVALID_FILE_NAME,
    VALIDATION_REPORT_FILE_NAME,
)


def read_validation_input(input_file):
    """Read the audit-standardized Excel file used as Validator input."""
    input_file = Path(input_file)

    if not input_file.exists():
        return None, f"Validation input file was not found: {input_file}"

    if not input_file.is_file():
        return None, f"Validator input is not a file: {input_file}"

    if input_file.stat().st_size == 0:
        return None, "The validation input file is empty (0 bytes)."

    try:
        df = pd.read_excel(input_file)
    except Exception as error:
        return None, f"Could not read validation input file: {error}"

    if df.empty:
        return None, "The validation input file contains no data rows."

    return df, None


def check_required_columns(df):
    """Return a list of required data columns missing from the DataFrame."""
    return [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]


def is_blank(value):
    """Return True when a required value is missing or blank."""
    if pd.isna(value):
        return True

    if isinstance(value, str):
        return value.strip() == ""

    return False


def validate_age(value):
    """Return an age validation error message, or None when valid."""
    if is_blank(value):
        return "age is missing"

    numeric_age = pd.to_numeric(value, errors="coerce")

    if pd.isna(numeric_age):
        return "age must be numeric"

    if float(numeric_age) % 1 != 0:
        return "age must be a whole number"

    age = int(numeric_age)

    if age < MIN_AGE or age > MAX_AGE:
        return f"age must be between {MIN_AGE} and {MAX_AGE}"

    return None


def validate_event(value):
    """Return an event validation error message, or None when valid."""
    if is_blank(value):
        return "event is missing"

    event = str(value).strip()

    if VALID_EVENTS and event not in VALID_EVENTS:
        return f"event is not recognized: {event}"

    return None


def validate_meet_date(value):
    """Return a meet-date validation error message, or None when valid."""
    if is_blank(value):
        return "meet_date is missing"

    converted_date = pd.to_datetime(value, errors="coerce")

    if pd.isna(converted_date):
        return "meet_date is invalid"

    return None


def validate_time(value):
    """Return a swim-time validation error message, or None when valid."""
    if is_blank(value):
        return "time_seconds is missing"

    numeric_time = pd.to_numeric(value, errors="coerce")

    if pd.isna(numeric_time):
        return "time_seconds must be numeric"

    time_seconds = float(numeric_time)

    if time_seconds <= MIN_TIME_SECONDS or time_seconds >= MAX_TIME_SECONDS:
        return (
            f"time_seconds must be greater than {MIN_TIME_SECONDS} "
            f"and less than {MAX_TIME_SECONDS}"
        )

    return None


def validate_required_text_fields(row):
    """Validate required text fields that do not have specialized rules."""
    errors = []

    for column in ["swimmer_name", "team", "coach_name"]:
        if is_blank(row[column]):
            errors.append(f"{column} is missing")

    return errors


def validate_row(row):
    """Return a list of validation errors for one standardized swim row."""
    errors = []

    errors.extend(validate_required_text_fields(row))

    age_error = validate_age(row["age"])
    if age_error:
        errors.append(age_error)

    event_error = validate_event(row["event"])
    if event_error:
        errors.append(event_error)

    date_error = validate_meet_date(row["meet_date"])
    if date_error:
        errors.append(date_error)

    time_error = validate_time(row["time_seconds"])
    if time_error:
        errors.append(time_error)

    return errors


def find_duplicate_indices(df):
    """Return indices of duplicate records using project duplicate keys."""
    usable_mask = pd.Series(True, index=df.index)

    for column in DUPLICATE_COLUMNS:
        usable_mask &= df[column].notna()

        if df[column].dtype == "object":
            usable_mask &= df[column].astype(str).str.strip().ne("")

    usable_df = df.loc[usable_mask]

    duplicate_mask = usable_df.duplicated(
        subset=DUPLICATE_COLUMNS,
        keep="first",
    )

    return set(usable_df.loc[duplicate_mask].index)


def build_validation_results(df):
    """
    Validate every row and return valid data, invalid data, and report data.

    If source_file and row_number are present from the audit file, they are
    preserved so the user can trace invalid rows back to the original coach
    file.
    """
    duplicate_indices = find_duplicate_indices(df)

    valid_indices = []
    invalid_indices = []
    report_rows = []
    errors_by_index = {}

    has_source_file = "source_file" in df.columns
    has_row_number = "row_number" in df.columns

    for index, row in df.iterrows():
        row_errors = validate_row(row)

        if index in duplicate_indices:
            row_errors.append(
                "duplicate record: same swimmer, event, meet_date, and time_seconds"
            )

        if row_errors:
            invalid_indices.append(index)
            errors_by_index[index] = row_errors

            source_file = row.get("source_file") if has_source_file else pd.NA
            original_row = row.get("row_number") if has_row_number else index + 2

            for error_message in row_errors:
                report_rows.append(
                    {
                        "source_file": source_file,
                        "row_number": original_row,
                        "swimmer_name": row.get("swimmer_name"),
                        "event": row.get("event"),
                        "validation_message": error_message,
                    }
                )
        else:
            valid_indices.append(index)

    valid_df = df.loc[valid_indices].copy()
    invalid_df = df.loc[invalid_indices].copy()

    if not invalid_df.empty:
        invalid_df["validation_errors"] = [
            "; ".join(errors_by_index[index])
            for index in invalid_df.index
        ]

    report_df = pd.DataFrame(
        report_rows,
        columns=[
            "source_file",
            "row_number",
            "swimmer_name",
            "event",
            "validation_message",
        ],
    )

    valid_df = valid_df.reset_index(drop=True)
    invalid_df = invalid_df.reset_index(drop=True)
    report_df = report_df.reset_index(drop=True)

    return valid_df, invalid_df, report_df


def validate_file(input_file, output_folder):
    """
    Validate standardized swim records.

    The preferred input is the standardizer audit file because it includes
    source_file and original row_number provenance. Separates valid and invalid
    records, creates a validation report, and returns output paths plus stats.
    """
    input_file = Path(input_file)
    output_folder = Path(output_folder)

    try:
        df, read_error = read_validation_input(input_file)

        if read_error:
            return {
                "success": False,
                "message": read_error,
                "files": {},
                "stats": {},
            }

        missing_columns = check_required_columns(df)

        if missing_columns:
            return {
                "success": False,
                "message": (
                    "Validation failed because required columns are missing: "
                    + ", ".join(missing_columns)
                ),
                "files": {},
                "stats": {},
            }

        valid_df, invalid_df, report_df = build_validation_results(df)

        output_folder.mkdir(parents=True, exist_ok=True)

        valid_file = output_folder / VALID_FILE_NAME
        invalid_file = output_folder / INVALID_FILE_NAME
        validation_report = output_folder / VALIDATION_REPORT_FILE_NAME

        valid_df.to_excel(valid_file, index=False)
        invalid_df.to_excel(invalid_file, index=False)
        report_df.to_excel(validation_report, index=False)

        return {
            "success": True,
            "message": "Validation completed successfully.",
            "files": {
                "valid_file": valid_file,
                "invalid_file": invalid_file,
                "validation_report": validation_report,
            },
            "stats": {
                "rows_checked": len(df),
                "valid_rows": len(valid_df),
                "invalid_rows": len(invalid_df),
                "warnings": len(report_df),
            },
        }

    except PermissionError:
        return {
            "success": False,
            "message": (
                "Validation output could not be saved. "
                "One of the output files may be open in Excel."
            ),
            "files": {},
            "stats": {},
        }

    except Exception as error:
        return {
            "success": False,
            "message": f"Unexpected validation error: {error}",
            "files": {},
            "stats": {},
        }