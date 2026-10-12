import re
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st
# Statements below import the file functions to use here

from standardizer import standardize_files
from validator import validate_file


SUPPORTED_EXTENSIONS = {".csv", ".xlsx"}
STANDARDIZED_OUTPUT_FOLDER = Path("outputs/standardized")
VALIDATION_OUTPUT_FOLDER = Path("outputs/validation")

# --------------------------------------------------
# Phase 5B staging functions
# --------------------------------------------------

def make_safe_filename(filename):
    """Create a safe filename for temporary staging."""
    original_name = Path(str(filename)).name
    stem = Path(original_name).stem
    suffix = Path(original_name).suffix.lower()

    safe_stem = re.sub(
        r"[^A-Za-z0-9._-]+",
        "_",
        stem,
    ).strip("._")

    if not safe_stem:
        safe_stem = "uploaded_file"

    return f"{safe_stem}{suffix}"


def make_unique_filename(filename, used_names):
    """Prevent duplicate uploaded filenames from overwriting each other."""
    path = Path(filename)
    candidate = filename
    counter = 2

    while candidate.lower() in used_names:
        candidate = (
            f"{path.stem}_{counter}{path.suffix}"
        )
        counter += 1

    used_names.add(candidate.lower())

    return candidate


def check_staged_file(file_path):
    """Check that a staged file is non-empty and readable."""
    if file_path.stat().st_size == 0:
        raise ValueError(
            "The uploaded file is empty."
        )

    if file_path.suffix.lower() == ".csv":
        pd.read_csv(
            file_path,
            nrows=5,
        )

    elif file_path.suffix.lower() == ".xlsx":
        pd.read_excel(
            file_path,
            nrows=5,
        )

    else:
        raise ValueError(
            "Unsupported file type."
        )


def stage_uploaded_files(uploaded_files, temp_dir):
    """Convert Streamlit uploads into temporary physical files."""
    result = {
        "success": True,
        "message": "",
        "files": [],
        "errors": [],
    }

    used_names = set()
    temp_path = Path(temp_dir)

    for uploaded_file in uploaded_files:

        original_name = uploaded_file.name
        suffix = Path(
            original_name
        ).suffix.lower()

        if suffix not in SUPPORTED_EXTENSIONS:
            result["errors"].append(
                f"{original_name}: "
                "unsupported file type."
            )
            continue

        safe_name = make_safe_filename(
            original_name
        )

        staged_name = make_unique_filename(
            safe_name,
            used_names,
        )

        staged_path = (
            temp_path / staged_name
        )

        try:
            staged_path.write_bytes(
                uploaded_file.getvalue()
            )

            check_staged_file(
                staged_path
            )

            result["files"].append(
                {
                    "original_name": original_name,
                    "staged_name": staged_name,
                    "path": str(staged_path),
                }
            )

        except Exception as error:

            if staged_path.exists():
                staged_path.unlink()

            result["errors"].append(
                f"{original_name}: {error}"
            )

    if result["errors"]:
        result["success"] = False

    staged_count = len(
        result["files"]
    )

    error_count = len(
        result["errors"]
    )

    if staged_count > 0 and error_count == 0:

        result["message"] = (
            f"{staged_count} file(s) "
            "successfully prepared for processing."
        )

    elif staged_count > 0 and error_count > 0:

        result["message"] = (
            f"{staged_count} file(s) prepared; "
            f"{error_count} file(s) failed."
        )

    else:

        result["message"] = (
            "No files were successfully prepared."
        )

    return result


# --------------------------------------------------
# Phase 5C display functions
# --------------------------------------------------

def display_staging_result(staging_result):
    """Display which uploaded files were successfully staged."""

    if staging_result["files"]:

        if staging_result["errors"]:
            st.warning(
                staging_result["message"]
            )

        else:
            st.success(
                staging_result["message"]
            )

        st.write("Prepared files:")

        for file_info in staging_result["files"]:

            original_name = (
                file_info["original_name"]
            )

            staged_name = (
                file_info["staged_name"]
            )

            if original_name == staged_name:
                st.write(
                    f"✓ {original_name}"
                )

            else:
                st.write(
                    f"✓ {original_name} "
                    f"→ staged as {staged_name}"
                )

    if staging_result["errors"]:

        st.error(
            "Some uploaded files could not be prepared:"
        )

        for error_message in staging_result["errors"]:
            st.write(
                f"- {error_message}"
            )


def display_standardizer_result(result):
    """Display the result returned by the Phase 4 Standardizer."""

    if not result["success"]:

        st.error(
            "Standardization could not be completed."
        )

        st.error(
            result["message"]
        )

        return

    stats = result["stats"]
    files = result["files"]

    warning_count = stats["warnings"]

    if warning_count > 0:

        st.warning(
            f"{result['message']} "
            f"{warning_count} warning(s) were found."
        )

    else:

        st.success(
            result["message"]
        )

    st.subheader(
        "Standardization Summary"
    )

    column1, column2, column3 = st.columns(3)

    column1.metric(
        "Files Processed",
        stats["files_processed"],
    )

    column2.metric(
        "Rows Processed",
        stats["rows_processed"],
    )

    column3.metric(
        "Warnings",
        warning_count,
    )

    display_standardized_data(
        files["standardized_file"]
    )

    display_warnings(
        files["warning_file"],
        warning_count,
    )

    display_audit_information(
        files["audit_file"]
    )


def display_standardized_data(standardized_file):
    """Display the clean standardized data."""

    st.subheader(
        "Standardized Data"
    )

    try:
        standardized_df = pd.read_excel(
            standardized_file
        )

        st.dataframe(
            standardized_df,
            use_container_width=True,
        )

    except Exception as error:

        st.error(
            "The standardized data file was created, "
            f"but could not be displayed: {error}"
        )


def display_warnings(warning_file, warning_count):
    """Display warnings already generated by the Standardizer."""

    st.subheader(
        "Standardization Warnings"
    )

    if warning_count == 0:

        st.info(
            "No standardization warnings were generated."
        )

        return

    try:
        warnings_df = pd.read_excel(
            warning_file
        )

        st.dataframe(
            warnings_df,
            use_container_width=True,
        )

    except Exception as error:

        st.error(
            "The warning report was created, "
            f"but could not be displayed: {error}"
        )


def display_audit_information(audit_file):
    """Confirm that the audit output exists without making it the main table."""

    st.subheader(
        "Audit Output"
    )

    try:
        audit_df = pd.read_excel(
            audit_file
        )

        st.write(
            f"Audit file created with "
            f"{len(audit_df)} row(s)."
        )

        provenance_columns = [
            column
            for column in [
                "source_file",
                "row_number",
            ]
            if column in audit_df.columns
        ]

        if provenance_columns:

            st.write(
                "Provenance columns preserved: "
                + ", ".join(
                    provenance_columns
                )
            )

    except Exception as error:

        st.error(
            "The audit file was created, "
            f"but could not be inspected: {error}"
        )
def display_validator_result(result):
    """Display the result returned by the Phase 4 Validator."""

    if not result["success"]:
        st.error("Validation could not be completed.")
        st.error(result["message"])
        return

    stats = result["stats"]
    files = result["files"]

    valid_rows = stats["valid_rows"]
    invalid_rows = stats["invalid_rows"]

    st.subheader("Validation Summary")

    column1, column2, column3, column4 = st.columns(4)

    column1.metric(
        "Rows Checked",
        stats["rows_checked"],
    )

    column2.metric(
        "Valid Rows",
        valid_rows,
    )

    column3.metric(
        "Invalid Rows",
        invalid_rows,
    )

    column4.metric(
        "Validation Warnings",
        stats["warnings"],
    )

    if valid_rows == 0:
        st.error(
            "No records passed validation. "
            "Analysis cannot proceed until the source data is corrected."
        )

    elif invalid_rows > 0:
        st.warning(
            f"Validation completed. "
            f"{valid_rows} record(s) are valid and "
            f"{invalid_rows} record(s) require review."
        )
    

    else:
        st.success(
            "Validation completed successfully. "
            "All records passed validation."
        )
    display_valid_records(
        files["valid_file"]
    )

    display_invalid_records(
        files["invalid_file"]
    )

    display_validation_report(
        files["validation_report"]
    )
def display_valid_records(valid_file):
    """Display records that passed validation."""

    st.subheader("Valid Records")

    try:
        valid_df = pd.read_excel(valid_file)

        if valid_df.empty:
            st.info("No records passed validation.")
            return

        st.dataframe(
            valid_df,
            use_container_width=True,
        )

    except Exception as error:
        st.error(
            "The valid-record file was created, "
            f"but could not be displayed: {error}"
        )


def display_invalid_records(invalid_file):
    """Display records that failed validation."""

    st.subheader("Invalid Records")

    try:
        invalid_df = pd.read_excel(invalid_file)

        if invalid_df.empty:
            st.info("No invalid records were found.")
            return

        st.dataframe(
            invalid_df,
            use_container_width=True,
        )

    except Exception as error:
        st.error(
            "The invalid-record file was created, "
            f"but could not be displayed: {error}"
        )


def display_validation_report(validation_report):
    """Display individual validation problems."""

    st.subheader("Validation Report")

    try:
        report_df = pd.read_excel(
            validation_report
        )

        if report_df.empty:
            st.info(
                "No validation problems were reported."
            )
            return

        st.dataframe(
            report_df,
            use_container_width=True,
        )

    except Exception as error:
        st.error(
            "The validation report was created, "
            f"but could not be displayed: {error}"
        )

# --------------------------------------------------
# Streamlit UI
# --------------------------------------------------

st.title(
    "Swim Data Pipeline – Phase 5D"
)

st.write(
    "Upload CSV or Excel swim files, review the selected files, "
    "and run standardization and validation."
)


uploaded_files = st.file_uploader(
    "Upload CSV/XLSX file(s)",
    type=["csv", "xlsx"],
    accept_multiple_files=True,
)


if not uploaded_files:

    st.info(
        "No files have been uploaded yet."
    )


else:

    st.metric(
        "Files Uploaded",
        len(uploaded_files),
    )

    st.write(
        "Selected files:"
    )

    for uploaded_file in uploaded_files:

        st.write(
            f"- {uploaded_file.name}"
        )

    if st.button(
        "Run Standardizer and Validator",
        type="primary",
    ):

        with tempfile.TemporaryDirectory() as temp_dir:

            # Step 1:
            # Convert Streamlit UploadedFile objects
            # into temporary physical files.
            staging_result = stage_uploaded_files(
                uploaded_files,
                temp_dir,
            )

            display_staging_result(
                staging_result
            )

            # Step 2:
            # Only run the Standardizer if at least
            # one file was successfully staged.
            if staging_result["files"]:

                # Important:
                # This call occurs while temp_dir still exists.
                standardizer_result = standardize_files(
                    temp_dir,
                    STANDARDIZED_OUTPUT_FOLDER,
                )

                # The Standardizer outputs are written to
                # outputs/standardized, not temp_dir.
                display_standardizer_result(
                    standardizer_result
                )
                if standardizer_result["success"]:
                    audit_file = standardizer_result["files"]["audit_file"]

                    validator_result = validate_file(
                        audit_file,
                        VALIDATION_OUTPUT_FOLDER,
    )
                    display_validator_result(
                        validator_result
    )
            else:

                st.error(
                    "The Standardizer was not run because "
                    "no usable uploaded files were available."
                )


st.caption(
    "Phase 5D: Upload → Temporary Staging → Standardizer → Validator → Display Results. "
    "Analyzer is still not run."
)