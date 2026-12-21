import re
import tempfile
from pathlib import Path

from io import BytesIO

import hashlib

from uuid import uuid4

import pandas as pd
import streamlit as st
# Statements below import the file functions to use here

from standardizer import standardize_files
from validator import validate_file
from analyzer import analyze_results, create_swimmer_progress_chart
from report_utils import get_report_bytes
from configs import (
    SUPPORTED_FILE_EXTENSIONS,
    RUNS_OUTPUT_FOLDER,
)


# --------------------------------------------------
# Phase 5B staging functions
# --------------------------------------------------

def make_safe_filename(filename):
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
    """Check whether a staged upload is nonempty and readable."""

    if file_path.stat().st_size == 0:
        raise ValueError("The uploaded file is empty.")

    try:
        if file_path.suffix.lower() == ".csv":
            pd.read_csv(file_path, nrows=5)

        elif file_path.suffix.lower() == ".xlsx":
            pd.read_excel(file_path, nrows=5)

        else:
            raise ValueError("Unsupported file type.")

    except Exception as error:
        raise ValueError(
            "The uploaded file could not be read. "
            "Check that it is a valid CSV or Excel file."
        ) from error

def stage_uploaded_files(uploaded_files, temp_dir):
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

        if suffix not in SUPPORTED_FILE_EXTENSIONS:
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


def clear_pipeline_state():
    """Remove results and report paths from the previous run."""
    keys = [
        "valid_records",
        "swimmer_summary",
        "event_rankings",
        "coach_summary",
        "report_files",
        "run_folder",
    ]

    for key in keys:
        st.session_state.pop(key, None)
        
# --------------------------------------------------
# Streamlit UI
# --------------------------------------------------

st.title("Swim Data Pipeline")

st.write(
    "Upload CSV or Excel swim files, review the selected files, "
    "and run standardization, validation, and analysis. "
    "Explore swimmer performance in the interactive dashboard."
)


uploaded_files = st.file_uploader(
    "Upload CSV/XLSX file(s)",
    type=["csv", "xlsx"],
    accept_multiple_files=True,
)

uploaded_signature = tuple(
    (
        file.name,
        hashlib.sha256(file.getvalue()).hexdigest()
    )
    for file in (uploaded_files or [])
)

if st.session_state.get("uploaded_signature") != uploaded_signature:
    st.session_state["uploaded_signature"] = uploaded_signature
    clear_pipeline_state()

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
        "Run Standardizer, Validator, and Analyzer",
        type = "primary",
    ):
        clear_pipeline_state()
        st.session_state["report_files"] = {}
        run_folder = RUNS_OUTPUT_FOLDER / uuid4().hex
        st.session_state["run_folder"] = str(run_folder.resolve())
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
                    run_folder / "standardized",
                    )

                # Standardizer reports are saved in the current
                # run directory, outside temporary upload storage.
                display_standardizer_result(
                    standardizer_result
                )
                if standardizer_result["success"]:
                    st.session_state["report_files"]["standardizer"] = {
                    "standardized_file": standardizer_result["files"]["standardized_file"],
                    "warning_file": standardizer_result["files"]["warning_file"],
                    "audit_file": standardizer_result["files"]["audit_file"],
                    }
                    audit_file = standardizer_result["files"]["audit_file"]

                    validator_result = validate_file(
                        audit_file,
                        run_folder / "validation",
                    )
                    display_validator_result(
                        validator_result
                    )
                    if validator_result["success"]:
                        st.session_state["report_files"]["validator"] = {
                            "valid_file": validator_result["files"]["valid_file"],
                            "invalid_file": validator_result["files"]["invalid_file"],
                            "validation_report": validator_result["files"]["validation_report"],
                        }       
                    if (
                        validator_result["success"]
                        and validator_result["stats"]["valid_rows"] > 0
                    ):
                        valid_file = validator_result["files"]["valid_file"]

                        analyzer_result = analyze_results(
                            valid_file,
                            run_folder / "analysis",
                            run_folder / "charts",
                        )

                        if analyzer_result["success"]:
                            st.session_state["report_files"]["analyzer"] = dict(
                                analyzer_result["files"]
                            )
                            st.success(analyzer_result["message"])
                            st.write(
                                "Analyzer Statistics:",
                                analyzer_result["stats"],
                            )

                            try:
                                st.session_state["swimmer_summary"] = pd.read_excel(
                                    analyzer_result["files"]["swimmer_summary"]
                                )
                            except Exception:
                                st.error("Swimmer Summary could not be loaded.")

                            try:
                                st.session_state["valid_records"] = pd.read_excel(
                                    valid_file
                                )
                            except Exception:
                                st.error("Valid records could not be loaded.")

                            try:
                                st.session_state["event_rankings"] = pd.read_excel(
                                    analyzer_result["files"]["event_rankings"]
                                )
                            except Exception:
                                st.error("Event Rankings could not be loaded.")

                            try:
                                st.session_state["coach_summary"] = pd.read_excel(
                                    analyzer_result["files"]["coach_summary"],
                                    sheet_name=None,
                                )
                            except Exception:
                                st.error("Coach Summary could not be loaded.")
                        else:   
                            st.error(analyzer_result["message"])
                    
            else:

                st.error(
                    "The Standardizer was not run because "
                    "no usable uploaded files were available."
                )
            

if "swimmer_summary" in st.session_state:
    st.subheader("Swimmer Performance Dashboard")

    summary_df = st.session_state["swimmer_summary"]

    selected_swimmer = st.selectbox(
        "Select Swimmer",
        sorted(summary_df["swimmer_name"].unique()),
    )

    swimmer_df = summary_df[
        summary_df["swimmer_name"] == selected_swimmer
    ]

    selected_event = st.selectbox(
        "Select Event",
        sorted(swimmer_df["event"].unique()),
    )

    selected_data = swimmer_df[
        swimmer_df["event"] == selected_event
    ]

    st.dataframe(
        selected_data,
        use_container_width=True,
    )

    

    if not selected_data.empty:
        record = selected_data.iloc[0]

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("First Time", f"{record['first_time']:.2f} s")
        col2.metric("Latest Time", f"{record['latest_time']:.2f} s")
        col3.metric("Best Time", f"{record['best_time']:.2f} s")
        col4.metric("Worst Time", f"{record['worst_time']:.2f} s")

        col5, col6, col7 = st.columns(3)

        col5.metric("Average Time", f"{record['average_time']:.2f} s")
        col6.metric("Total Swims", int(record["swim_count"]))
        col7.metric(
            "Improvement",
            f"{record['improvement_to_latest']:+.2f} s",
        )

        st.caption(
            "Positive improvement means faster; "
            "negative improvement means slower."
        )
        st.subheader("Swimmer Progress Over Time")

        if "valid_records" in st.session_state:
            swims_df = st.session_state["valid_records"]

            filtered_swims = swims_df[
                (swims_df["swimmer_name"] == selected_swimmer)
                & (swims_df["event"] == selected_event)
            ].copy()

            if filtered_swims.empty:
                st.info("No valid swims found for this selection.")

            else:
                filtered_swims["meet_date"] = pd.to_datetime(
                    filtered_swims["meet_date"]
                )

                chart_buffer = BytesIO()

                create_swimmer_progress_chart(
                    filtered_swims,
                    chart_buffer,
                )

                st.image(chart_buffer.getvalue())

                st.caption(
                    "Lower swim times are faster. "
                    "Faster performances appear higher on this chart."
                )

                if len(filtered_swims) == 1:
                    st.info(
                        "Only one recorded swim is available. "
                        "A performance trend cannot yet be determined."
                    )
if "event_rankings" in st.session_state:
    st.subheader("Event Rankings")

    rankings_df = st.session_state["event_rankings"]

    required_columns = {"event", "swimmer_name", "best_time", "rank"}

    if not required_columns.issubset(rankings_df.columns):
        st.error("Event Rankings report is missing required columns.")

    elif rankings_df.empty:
        st.info("No event rankings are available.")

    else:
        events = sorted(rankings_df["event"].dropna().unique())

        if len(events) == 0:
            st.info("No events are available.")

        else:
            selected_ranking_event = st.selectbox(
                "Select Ranking Event",
                events,
            )

            event_rows = rankings_df[
                rankings_df["event"] == selected_ranking_event
            ][["rank", "swimmer_name", "best_time"]]

            st.dataframe(
                event_rows,
                use_container_width=True,
                hide_index=True,
            )
if "coach_summary" in st.session_state:
    st.subheader("Coach Summary")

    overview_df = st.session_state["coach_summary"].get("Overview")

    required_columns = {
        "unique_swimmers",
        "unique_events",
        "total_valid_swims",
        "swimmer_event_combinations",
    }

    if overview_df is None:
        st.error("Overview worksheet is missing.")

    elif overview_df.empty:
        st.warning("Overview worksheet contains no data.")

    elif not required_columns.issubset(overview_df.columns):
        missing = required_columns - set(overview_df.columns)
        st.error(f"Overview is missing columns: {sorted(missing)}")

    else:
        overview = overview_df.iloc[0]

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Swimmers", int(overview["unique_swimmers"]))
        col2.metric("Events", int(overview["unique_events"]))
        col3.metric("Valid Swims", int(overview["total_valid_swims"]))
        col4.metric(
            "Swimmer-Event Pairs",
            int(overview["swimmer_event_combinations"]),
        )
    st.subheader("Event Champions")

    champions_df = st.session_state["coach_summary"].get("Event Champions")

    required_champion_columns = {
        "event",
        "swimmer_name",
        "best_time",
    }

    if champions_df is None:
        st.error("Event Champions worksheet is missing.")

    elif champions_df.empty:
        st.warning("Event Champions worksheet contains no data.")

    elif not required_champion_columns.issubset(champions_df.columns):
        missing = required_champion_columns - set(champions_df.columns)
        st.error(f"Event Champions is missing columns: {sorted(missing)}")

    else:
        st.dataframe(
            champions_df[["event", "swimmer_name", "best_time"]],
            use_container_width=True,
            hide_index=True,
        )

    st.subheader("Top Improved")

    improved_df = st.session_state["coach_summary"].get("Top Improved")

    required_improved_columns = {
        "swimmer_name",
        "event",
        "swim_count",
        "improvement_to_latest",
        "improvement_percentage",
    }

    if improved_df is None:
        st.error("Top Improved worksheet is missing.")

    elif improved_df.empty:
        st.warning("Top Improved worksheet contains no data.")

    elif not required_improved_columns.issubset(improved_df.columns):
        missing = required_improved_columns - set(improved_df.columns)
        st.error(f"Top Improved is missing columns: {sorted(missing)}")

    else:
        st.dataframe(
            improved_df[
                [
                    "swimmer_name",
                    "event",
                    "swim_count",
                    "improvement_to_latest",
                    "improvement_percentage",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )
# Phase 5G — Downloadable Reports

REPORT_LABELS = {
    "standardizer": {
        "standardized_file": "Standardized Data",
        "warning_file": "Standardization Warnings",
        "audit_file": "Audit Report",
    },
    "validator": {
        "valid_file": "Valid Records",
        "invalid_file": "Invalid Records",
        "validation_report": "Validation Report",
    },
    "analyzer": {
        "swimmer_summary": "Swimmer Summary",
        "event_rankings": "Event Rankings",
        "coach_summary": "Coach Summary",
    },
}

report_files = st.session_state.get("report_files", {})

if report_files:
    st.subheader("Download Reports")

    for stage, reports in REPORT_LABELS.items():

        if stage not in report_files:
            continue

        st.markdown(f"**{stage.title()} Reports**")

        for report_key, report_label in reports.items():

            file_path = report_files[stage].get(report_key)

            try:
                report_bytes = get_report_bytes(
                    file_path,
                    st.session_state.get("run_folder"),
                )

                st.download_button(
                    label=f"Download {report_label}",
                    data=report_bytes,
                    file_name=Path(file_path).name,
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    ),
                    key=f"download_{stage}_{report_key}",
                )

            except (OSError, ValueError, TypeError) as error:
                st.warning(
                    f"{report_label} is unavailable: {error}"
                )
st.caption(
    "Upload → Standardize → Validate → Analyze → "
    "Interactive Dashboards → Downloadable Reports."
)