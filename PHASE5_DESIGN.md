# Swim Data Pipeline | Phase 5 design

## Phase 5H — How a run works

The Streamlit app and the command-line menu call the same Python functions. They differ in how they collect inputs and where they save results. The [README](README.md#system-architecture) shows the flow. The [development notes](PHASE5_NOTES.md) cover the problems I ran into along the way.

### What happens when I click Run

`app.py` clears the last results and assigns the run a new ID with `uuid4().hex`. Each completed stage returns a dictionary. The app uses `success` to decide whether to continue, `message` and `stats` to explain the result, and `files` to locate each workbook. It never needs to guess which folder was created most recently.

| Step | Input | Decision |
|---|---|---|
| Stage the uploads | A list of Streamlit `UploadedFile` objects | Save readable CSV and XLSX files in a temporary directory. Report failures individually. Continue if at least one file was staged. |
| `standardize_files()` | The temporary folder | Save the standardized data, audit workbook, and warnings. A failed stage stops the run. Conversion warnings alone do not. |
| `validate_file()` | The audit workbook | Keep the source filename and row number for each error. Save valid rows, invalid rows, and the validation report. |
| `analyze_results()` | The valid-record workbook | Run only when validation succeeded and at least one row passed. Save three workbooks and two charts. |
| Display and download | The current run's results | Load each available dashboard and offer the original Excel workbooks from successful stages. |

For example, the same row can appear in two reports. In `invalid_age_decimal.xlsx`, the Standardizer records the original age of `19.5` in its warnings and leaves the age blank in the audit workbook. The Validator reports a missing age on row 2. The coach can fix that one row in the source file.

### What survives a Streamlit rerun

I keep the pipeline inside the button handler. Choosing a swimmer reruns the page, so the dashboard reads its data from session state outside that handler.

| Session key | What the page uses it for |
|---|---|
| `swimmer_summary` and `valid_records` | Metrics and dated swims for the selected swimmer and event |
| `event_rankings` and `coach_summary` | Rankings for the selected event and the three Coach Summary worksheets |
| `run_folder` and `report_files` | The current output directory and the exact report paths returned by successful stages |

A change to the upload signature or a new click on **Run** calls `clear_pipeline_state()`. Keeping the reset list in one place prevents a new upload from clearing the dashboard but leaving an old download behind. Changing a dashboard selection leaves the run intact.

### What happens when a report fails

A run with no valid swims still produces the Standardizer and Validator reports. An Analyzer failure also leaves those reports available. If analysis succeeds but one workbook cannot be loaded into the dashboard, the app reports the problem for that workbook and can still show the other usable sections.

The download buttons use the original bytes. This preserves all three Coach Summary worksheets. If a file disappears after the page loads, its button can remain visible until the next rerun. At that point the app checks the file again and warns the coach if it cannot be read.

### Where the files go

The temporary directory closes after the processing block. Its staged copies disappear. Each Streamlit run writes its outputs to `outputs/runs/<run_id>/` in separate `standardized/`, `validation/`, `analysis/`, and `charts/` folders. The command-line menu keeps its configured output folders and logging.

A run ID prevents accidental overwrites. It does not decide who can read files on the computer. The app has no user accounts. A person with access to the output folders could open another run's reports. Clearing session state leaves the workbooks and charts on disk. A shared deployment would need per-user access controls, protected storage, and a policy for deleting old reports.

### What changed in 5H

I moved the supported extensions and run-folder setting into `configs.py`, centralized the session reset, clarified malformed-file errors, and separated the workbook reads. The [test results](PHASE5_TEST_RESULTS.md) cover the backend integration test, simulated failures, and clean installation.

## Earlier design decisions

The sections below describe each phase as it was built. The fixed output paths in 5C and 5D predate the run folders introduced in 5E. The original plan considered an HTTP API. The finished Streamlit app calls Python directly, and 5H is the final development phase.

| Phase | What changed |
|---|---|
| 5A | I used one CSV to test the uploader, preview table, row count, and empty state. |
| 5B | I staged multiple CSV and Excel files and handled filename collisions. |
| 5C | I connected the Standardizer and displayed its results. |
| 5D | I passed the audit workbook to the Validator and displayed rejected rows. |
| 5E | I connected the Analyzer and added the swimmer dashboard and run folders. |
| 5F | I added event rankings and the Coach Summary. The cross-event chart stayed in the output folder. |
| 5G | I added downloads for up to nine original Excel workbooks. |

## Phase 5A — Interface boundaries

The prototype read one CSV with pandas and displayed the rows and count. It did not call the pipeline. I used it to work out which parts of the full application belonged in Streamlit.

- `app.py` handles widgets, file staging, the order of calls, and the messages a coach sees.
- `standardizer.py` handles column names and value conversions.
- `validator.py` checks records and detects duplicates.
- `analyzer.py` calculates performance statistics and rankings.

The web interface uses the same rules as the command-line menu. The [API examples in my notes](PHASE5_NOTES.md#why-i-didnt-need-a-separate-web-api) were sketches for learning HTTP. There are no FastAPI routes in this application.

## Phase 5B — Upload and Staging Architecture

### Goal

Phase 5B creates the integration layer between Streamlit uploads and the physical-file interface expected by the existing backend.

The Standardizer, Validator, and Analyzer are not executed during this phase.

### Architecture

`app.py` opens a temporary directory and passes it and the list of uploads to `stage_uploaded_files()`. For each file, the staging function checks the extension, makes the name safe and unique, writes the bytes, and checks readability. Streamlit displays both the prepared files and any errors before the temporary directory closes.

### Upload Design

The uploader accepts `.csv` and `.xlsx` files. With `accept_multiple_files=True`, it returns a list of Streamlit `UploadedFile` objects. There is no hardcoded three-file limit.

### Staging Layer

The staging layer converts each `UploadedFile` into a physical file inside a `TemporaryDirectory`.

For a single successful upload, the result looks like this.

```python
{
    "success": True,
    "message": "1 file(s) successfully prepared for processing.",
    "files": [
        {
            "original_name": "meet results.csv",
            "staged_name": "meet_results.csv",
            "path": str(staged_path),
        }
    ],
    "errors": [],
}
```

A partial failure sets `success` to `False`. The caller can still use the files in `files`.

### Filename Safety

The staging layer does not blindly use a user-supplied filename as a filesystem path.

I start with `Path(filename).name` and clean the stem using `re.sub()`. The app chooses the parent directory, keeps the supported extension, and uses `uploaded_file` as a fallback for a blank stem.

### Duplicate Filename Strategy

Duplicate original filenames are allowed, but they cannot share the same staged filename.

The first `meet_results.csv` keeps its name. The next two become `meet_results_2.csv` and `meet_results_3.csv`. I compare names in lowercase after cleaning them. The staging result keeps both the original and staged names.

### File Readability

The staging layer rejects zero-byte files and asks pandas to read up to five rows. A successful preview can still miss an error deeper in the file. The Standardizer and Validator handle the full dataset.

If two files pass and one fails, the coach sees both prepared files and the reason the third failed. The failed copy is removed.

### Temporary File Lifetime

The temporary files only exist inside:

```python
with tempfile.TemporaryDirectory() as temp_dir:
```

When that context ends, the temporary directory and its contents are automatically deleted.

A stored path string does not keep the underlying file alive.

Because Streamlit can rerun `app.py` after user interactions, later code cannot assume that a temporary path from a previous run still points to an existing file.

In 5B the run ended after staging. This left the Standardizer's directory-based input unchanged.

## Phase 5C — Streamlit to Standardizer Integration

### Executing the first backend stage

In 5C, pressing **Run Standardizer** created a temporary directory. The staging function saved the readable uploads there. `app.py` passed that directory to `standardize_files()` and displayed the returned counts, data, warnings, and audit details. The Standardizer kept responsibility for normalization and all spreadsheet conversions.

### Temporary Input Lifetime

I called `standardize_files()` inside the `TemporaryDirectory()` block. On exit the uploaded copies were removed. Saving the output workbooks elsewhere meant the app could still read them.

### Standardizer Output Location

In 5C, the Standardizer wrote `standardized_swim_data.xlsx`, `standardized_swim_data_audit.xlsx`, and `standardization_warnings.xlsx` to `outputs/standardized/`. In 5E the web app started passing a run-specific folder.

### Displaying the results

The app displays the table from `result["files"]["standardized_file"]`. The count in `result["stats"]["warnings"]` tells the coach how many problems the Standardizer found. The details come from `result["files"]["warning_file"]`.

The audit workbook includes `source_file` and `row_number`. The clean workbook omits those columns. Keeping both files lets the coach work with the standard columns while the Validator can trace errors to specific rows.

### Staging Failure Policy

Checking `staging_result["files"]` lets a partially successful batch continue. If the list is empty, the app explains why it skipped the Standardizer. If the Standardizer returns `success=False`, the app displays its message and stops. A successful run can include conversion warnings.

In 5C the button controlled the only backend call. The Validator and Analyzer were connected in later phases.

## Phase 5D — Validator integration and error messages

### 1. Objective

Connect the existing Phase 4 Validator to the Streamlit application without rewriting any backend validation logic.

The application now supports uploading, staging, standardizing, validating, and reviewing swim records.

The Analyzer is not connected in this phase.

### 2. Updated Architecture

The Standardizer produces the audit workbook. The Validator reads it and writes valid rows, invalid rows, and a report that explains errors. At this point the coach could inspect rejected swims and correct them in the original files.

### 3. Responsibility Separation

**app.py**

- Handles file uploads and temporary staging.
- Coordinates Standardizer and Validator execution.
- Displays processing results, metrics, and output tables.
- Displays errors returned by the backend.

**standardizer.py**

- Reads uploaded coach files.
- Standardizes columns and values.
- Produces standardized data, audit data, and warnings.

**validator.py**

- Checks required fields, ages, events, dates, times, and duplicates.
- Separates valid and invalid records.
- Generates a validation report.

Validation rules are not duplicated inside `app.py`.

### 4. Standardizer → Validator Handoff

The Standardizer returns the path to its audit file:

```python
audit_file = standardizer_result["files"]["audit_file"]
```

The application passes this file directly to Validator:

```python
validator_result = validate_file(
    audit_file,
    VALIDATION_OUTPUT_FOLDER,
)
```

This avoids searching output directories or guessing filenames.

The audit file is used instead of the clean standardized file because it preserves `source_file` and `row_number`.

These fields allow rejected records to be traced back to their original uploaded data.

### 5. Fail-Fast Execution

No usable uploads means no Standardizer call. A failed Standardizer prevents the Validator from running. If validation fails, the app shows the returned message. A successful validation can reject some or even all of the records.

### 6. Validator Result Dictionary

The application uses the existing Validator result structure:

```python
{
    "success": True,
    "message": "...",
    "files": {
        "valid_file": ...,
        "invalid_file": ...,
        "validation_report": ...
    },
    "stats": {
        "rows_checked": ...,
        "valid_rows": ...,
        "invalid_rows": ...,
        "warnings": ...
    }
}
```

The Validation Summary displays the four statistics directly from this dictionary.

The application does not independently recalculate these statistics.

### 7. Validation Review Interface

The interface displays four summary metrics:

- Rows Checked
- Valid Rows
- Invalid Rows
- Validation Warnings

It also displays three separate sections:

**Valid Records:** Records that passed validation and can eventually be sent to Analyzer.

**Invalid Records:** Rejected records, including their validation errors and provenance where available.

**Validation Report:** Individual validation problems. One invalid record can produce multiple report entries.

The application does not automatically correct invalid records. Coaches must review and correct their original data before rerunning the pipeline.

### 8. Validation Status Handling

**All records valid**

- Display a success message.
- Show the valid records.

**Mixed valid and invalid records**

- Display a warning.
- Show valid and invalid records separately.
- Show the validation report for human review.

**Zero valid records**

- Display an error-style status explaining that analysis cannot proceed.
- Continue displaying the invalid records and validation report.
- Do not treat this as a Validator software failure.

**Validator failure**

- Display the returned error message.
- Do not display successful validation results.
- Stop further processing.

### 9. File lifetime and reruns in 5D

The Validator reads the audit workbook, so it no longer needs the uploaded files. In 5D the two output locations were `outputs/standardized/` and `outputs/validation/`. A second run could overwrite files, and an older workbook could remain after a failure. I used the current function's success flag and returned paths to decide which files to display.

At this stage, switching a widget could clear the processing results from the page. The next phase added session state and separate run folders.

### 10. Testing and Verification

Manual testing covered:

- Clean valid records.
- Mixed valid and invalid records.
- Multiple validation problems in one record.
- All-invalid records.
- Duplicate records.
- Standardizer failure and fail-fast behavior.
- Validator failure caused by a locked output file.
- Multiple-file provenance.
- Repeated processing and output modification.

The tests confirmed that validation problems remain traceable using `source_file` and `row_number`.

Automated regression testing:

```text
Command: python -m pytest
Result: 59 passed in 1.85s
```

All existing Standardizer and Validator automated tests passed.

The last step in 5D was reviewing validation results.

## Phase 5E — Swimmer Performance Dashboard Design

### Existing Analyzer Review

**Main function:** `analyze_results(validated_file, output_folder, chart_folder)`

**Input:** The Validator's valid-record Excel file.

**Required columns:** `swimmer_name`, `event`, `meet_date`, `time_seconds`.

**Reports generated:**

- Swimmer Summary
- Event Rankings
- Coach Summary

**Charts generated:**

- Swimmer Progress Chart
- Event Best Times Chart

**Available performance metrics:**

- First time
- Latest time
- Best time
- Worst time
- Average time
- Swim count
- Improvement to latest
- Improvement to best
- Improvement percentage

The original progress chart combined all swimmer-event pairs. To show just one, I filter the validated records by both selections before passing them to the chart function.

**Design decision:** Reuse existing Analyzer calculations and chart functions. Keep `app.py` responsible for selection, display, and workflow coordination.

The dashboard needs the summary for metrics and the individual dated swims for the progress chart.

### 1. Objective

Phase 5E extends the Streamlit application to run the Analyzer after successful validation and display swimmer performance statistics and progress charts.

The existing Phase 4 Standardizer, Validator, and Analyzer remain separate backend modules. Streamlit coordinates their execution and displays the results.

### 2. Pipeline Architecture

The complete processing sequence is:

1. Coach uploads CSV/XLSX files.
2. Uploaded files are staged in a temporary directory.
3. Standardizer processes the staged files.
4. Validator checks the Standardizer's audit file.
5. Only valid records are passed to the Analyzer.
6. Analyzer generates swimmer summaries and chart outputs.
7. Streamlit displays the results in an interactive dashboard.

**Execution rules:**

- Standardizer failure stops downstream processing.
- Validator failure prevents Analyzer execution.
- Zero valid records prevents Analyzer execution.
- Invalid records are excluded from analysis.
- Analyzer failure displays an error without saving new dashboard data.
- Successful analysis makes the dashboard available.

### 3. Unique Run Directories

Each pipeline execution receives a unique identifier generated using `uuid4().hex`.

Outputs are organized under:

- `outputs/runs/<run_id>/standardized/`
- `outputs/runs/<run_id>/validation/`
- `outputs/runs/<run_id>/analysis/`
- `outputs/runs/<run_id>/charts/`

This prevents separate executions from overwriting each other's output files.

Uploaded files are staged using `tempfile.TemporaryDirectory()`, which removes the temporary staging directory when processing finishes.

In 5E, the app saved the reports on disk. Phase 5G added downloads. The app still leaves the output folders in place until someone deletes them.

### 4. Session-State Management

Streamlit uses `st.session_state` to retain two datasets:

- `swimmer_summary`: Aggregated performance statistics returned by the Analyzer.
- `valid_records`: Individual validated swim records, including dates and times.

The application clears both datasets when:

- The uploaded file selection or contents change.
- A new pipeline execution begins.

The upload signature pairs each filename with a SHA-256 digest of its contents. Replacing a file with a different file of the same name changes the signature.

Changing dashboard selections does not require rerunning the Standardizer, Validator, or Analyzer.

### 5. Interactive Swimmer Dashboard

The dashboard provides:

- Swimmer selection dropdown.
- Event selection dropdown, filtered by the selected swimmer.
- Filtered swimmer/event summary table.
- Seven performance metrics:
  - First Time
  - Latest Time
  - Best Time
  - Worst Time
  - Average Time
  - Total Swims
  - Improvement

Positive improvement represents a faster latest performance relative to the first recorded performance.

### 6. Swimmer Progress Charts

The application reuses the existing `create_swimmer_progress_chart()` function from `analyzer.py`.

The dashboard passes only the selected swimmer’s validated swims for that event to the chart function. The function sorts them by meet date, so rows can arrive out of order.

- Horizontal axis: Meet date.
- Vertical axis: Swim time in seconds.
- Lower times represent faster performances.
- The chart visually places faster performances higher.

Charts are generated in memory using `BytesIO` and displayed through Streamlit.

When only one swim exists, the application explains that a performance trend cannot yet be determined.

### 7. Error Handling

The dashboard is populated only after successful Analyzer execution.

The application distinguishes between:

- Successful validation with valid records.
- Successful validation with zero valid records.
- Validator execution failure.
- Analyzer execution failure.

A failed or newly started run must not display results from a previous successful run.

At this stage the individual swimmer dashboard was the only interactive view.

## Phase 5F — Event Rankings and Coach Summary Design

### 1. Objective

Extend the Streamlit application to display Event Rankings and Coach Summary reports generated by the existing Analyzer.

The dashboard must use existing backend calculations rather than duplicate them.

### 2. Event Rankings

- Load `event_rankings.xlsx` into Streamlit session state after successful analysis.
- Provide an event dropdown.
- Display rank, swimmer name, and best time for the selected event.
- Handle missing columns and empty reports.
- Changing the selected event must not rerun the pipeline.

The Analyzer takes the lowest valid time for each swimmer in an event. It uses dense ranks, so tied times share the same rank and there is no gap before the next one. The dropdown filters this existing table.

### 3. Coach Summary

Load all three worksheets from `coach_summary.xlsx` using `pd.read_excel(..., sheet_name=None)`.

**Overview:** Display unique swimmers, unique events, total valid swims, and swimmer-event pairs.

**Event Champions:** Display the fastest swimmer and best time for each event.

**Top Improved:** Display swimmer, event, swim count, improvement to latest time, and improvement percentage.

The Analyzer includes everyone tied for first in Event Champions. Top Improved shows up to ten swimmer-event pairs, sorted by percentage improvement to best and then by seconds improved to best. The displayed change in seconds is from the first swim to the latest. Those two measures can differ when the latest swim is slower than the best.

### 4. Session-State Management

The application stores four datasets:

- `swimmer_summary`
- `valid_records`
- `event_rankings`
- `coach_summary`

All four are cleared when uploaded files change or a new pipeline run begins.

New results are stored only after successful analysis. Dashboard selections do not trigger pipeline execution.

### 5. Event Best-Times Chart

The existing Analyzer generates an event best-times chart.

This chart was not added to the Event Rankings dashboard because it compares times across different swimming events. Differences in distance and stroke make direct comparisons potentially misleading.

The Analyzer continues generating the chart as an output file.

### 6. Backend Changes

No changes were required to `analyzer.py`, `standardizer.py`, or `validator.py`.

Phase 5F extends only the Streamlit presentation layer.

### 7. Validation

The implementation was checked using valid, invalid, mixed, and multi-swimmer datasets.

The ten checks included eight manual scenarios and two automated test runs. The existing automated regression suite passed all 63 tests.

Coach Summary validates worksheet existence, nonempty data, and required columns before displaying each section. Invalid sections show Streamlit error or warning messages without preventing valid sections from displaying.

## Phase 5G — Downloadable Reports Design

### Objective

Allow coaches to download original Excel reports directly from Streamlit.

### Architecture

- Each successful pipeline stage stores its generated report paths in `st.session_state["report_files"]`.
- The current run directory is stored in `st.session_state["run_folder"]`.
- Reports are grouped into Standardizer, Validator, and Analyzer sections.
- Download buttons read the original generated workbooks rather than reconstructing them from DataFrames.

### Session State

Report paths are cleared when uploaded files change or a new processing run begins. Dashboard selections do not clear report paths or rerun the pipeline.

### Security and Error Handling

The `get_report_bytes()` function in `report_utils.py` verifies that each report:

- Belongs to the current run directory.
- Has an `.xlsx` extension.
- Exists and contains data.
- Can be read successfully.

Missing or unreadable files produce warning messages instead of crashing the application.

### Partial Pipeline Completion

Standardizer and Validator reports remain available when analysis cannot proceed. Analyzer downloads are available only after successful analysis.
