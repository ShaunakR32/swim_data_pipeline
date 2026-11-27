# Phase 5 Design — Swim Data Pipeline Web Application

## 1. Objective

Convert the completed Phase 4 Python pipeline into a browser-based application a swim coach can use without running Python commands manually.

**Target flow:**

Coach → web app → upload CSV/XLSX → run pipeline → review validation → analyze valid records → view dashboards/charts → download reports.

The tested Phase 4 modules remain the source of backend logic.

## 2. Core Architecture

### Initial architecture

Coach → Streamlit (`app.py`) → temporary upload directory → `standardizer.py` → standardized audit file → `validator.py` → valid/invalid records + report → `analyzer.py` receives valid records only → reports/charts → Streamlit displays results/downloads.

### Responsibilities

**`app.py`**
- UI and user interaction
- browser uploads
- temporary file handling
- calling backend modules
- reading result dictionaries
- controlling workflow
- displaying messages/tables/metrics/charts
- downloads
- necessary UI/session state

`app.py` should **not** contain event normalization, conversion rules, duplicate rules, validation rules, analysis calculations, or ranking logic.

**`standardizer.py`** keeps Phase 4 standardization logic.

**`validator.py`** keeps Phase 4 validation logic.

**`analyzer.py`** keeps Phase 4 analysis logic.

## 3. File Upload Design

Final supported uploads should match backend support: `.csv` and `.xlsx`.

Streamlit returns in-memory `UploadedFile` objects. The Standardizer expects files in a directory. The integration layer will:

1. receive browser upload(s);
2. create a temporary directory;
3. write each upload into it;
4. preserve original filename/extension;
5. call existing `standardize_files()` with that directory;
6. clean temporary inputs after processing.

This prevents uploads from separate runs from being mixed.

## 4. Pipeline Control

Preserve Phase 4 fail-fast behavior.

**Standardizer failure:** display error and stop before Validator.

**Validator failure:** display error and stop before Analyzer.

**Validator succeeds with zero valid rows:** display validation results/invalid records and stop before Analyzer.

**Mixed valid/invalid rows:** show warning and invalid records; Analyzer receives only valid records.

**Analyzer failure:** show analysis error while retaining successful Standardizer/Validator outputs.

## 5. Result Dictionary Integration

Backend modules continue returning:

```python
{
    "success": True,
    "message": "...",
    "files": {...},
    "stats": {...},
}
```

`app.py` uses:
- `success` to control flow;
- `message` for UI messages;
- `stats` for metrics;
- `files` to load/display/download outputs.

Possible metrics include files processed, rows processed, valid rows, invalid rows, warnings, swimmers analyzed, and events analyzed.

## 6. Streamlit UI Design

Main sections:
1. title/instructions;
2. upload area;
3. Run Pipeline control;
4. pipeline status;
5. validation review;
6. analysis dashboard;
7. downloads.

### Uploads
Later use CSV/XLSX and potentially multiple files. Phase 5A accepts one CSV only.

### Status
Use `st.info()`, `st.success()`, `st.warning()`, and `st.error()`.

### Metrics
Use `st.metric()` for counts such as uploaded files, processed rows, valid/invalid rows, and swimmers analyzed.

### Tables
Use `st.dataframe()` for uploaded data, standardized data, invalid records, validation report, swimmer summary, and event rankings.

### Filters
Use widgets such as `st.selectbox()` for swimmer/event selection.

### Charts
Reuse Analyzer-generated charts. Do not rebuild analysis logic in `app.py`.

### Downloads
Use `st.download_button()` to expose generated reports/files.

## 7. Streamlit State

Streamlit reruns `app.py` when users interact with widgets. Use `st.session_state` only for values that must survive reruns, such as current results or current-run paths.

## 8. Error Handling

The coach should see understandable messages instead of raw tracebacks.

User/input problems include unsupported file types, unreadable files, missing columns, and no valid records.

Unexpected program errors should be logged technically while the UI shows a concise error.

## 9. Phase Breakdown

### Phase 5A — Streamlit Foundations
Deliverables:
- `PHASE5_NOTES.md`
- `PHASE5_DESIGN.md`
- basic `app.py`
- screenshot of prototype running

Prototype: one CSV upload, pandas preview, row-count metric, readable error. **No real pipeline connection.**

### Phase 5B — Real File Upload
Add CSV/XLSX, potentially multiple uploads, temporary input directory, safe writing of `UploadedFile` objects, and filename/extension preservation.

### Phase 5C — Connect Pipeline
Connect Standardizer → Validator → Analyzer using existing functions/result dictionaries. Preserve fail-fast behavior. Do not duplicate backend logic.

### Phase 5D — Validation and Error UI
Display valid/invalid counts, warnings, invalid records, validation report, and clear stage failures. Invalid records are not silently corrected.

### Phase 5E — Swimmer Dashboard
Display swimmer/event data such as first/latest/best/worst/average times, swim count, improvement, and progress chart using Analyzer outputs.

### Phase 5F — Rankings and Charts
Display event rankings, swimmer progress charts, event best-time charts, and coach summary information with useful filters.

### Phase 5G — Downloads
Provide downloads for standardized audit, valid/invalid records, validation report, swimmer summary, event rankings, coach summary, and other useful generated outputs.

### Phase 5H — Testing
Test no upload, valid CSV/XLSX, malformed files, missing columns, invalid/all-invalid/mixed data, duplicates, multiple uploads if supported, backend failures, rerun/session behavior, and downloads. Existing Phase 4 pytest tests must continue passing.

### Phase 5I — API / FastAPI Introduction
After the direct-call Streamlit app works, introduce a small API layer for learning.

Possible endpoints:
- `GET /health`
- `POST /standardize`
- `POST /validate`
- `POST /analyze`

Possible later alternative: `POST /pipeline`.

Purpose: learn HTTP requests/responses, endpoints, GET/POST, JSON, status codes, and how endpoints call existing backend functions.

Architecture:

Client → HTTP request → FastAPI endpoint → Phase 4 function → result dictionary → HTTP/JSON response → client.

Endpoints remain thin and do not replace backend modules.

## 10. API Concepts Used

**GET:** retrieve information, e.g. `GET /health`.

**POST:** send data/files for processing, e.g. `POST /validate`.

**Request:** data/file sent to an endpoint.

**Response:** data returned by the API.

**JSON:** structured text format commonly used for API results.

Initial status codes to understand: **200, 201, 400, 404, 500**.

## 11. Separation of Concerns

Core rule:

- Streamlit manages user experience/workflow.
- FastAPI endpoints later manage HTTP communication.
- Phase 4 modules manage swim-data logic.

Both Streamlit and future API interfaces should reuse the same backend functions.

This allows the backend to eventually support Streamlit, API clients, another frontend, or future meet-management integration without rewriting core rules.

## 12. Out of Scope Initially

Do not add yet: authentication, accounts, database, OAuth, API keys, microservices, Docker/Kubernetes, WebSockets, complex async architecture, or cloud deployment architecture.

First priority is a correct local web application using the tested Phase 4 backend.

## 13. Definition of Success

Phase 5 is complete when a coach can:
1. upload supported swim data;
2. run the existing pipeline without command-line work;
3. clearly see processing status;
4. understand validation problems;
5. view useful swimmer/event analysis;
6. view charts;
7. download generated reports.

The web layer should make the backend easier to use without weakening the separation between Standardizer, Validator, and Analyzer.

---

# Phase 5B — Upload and Staging Architecture

## Goal

Phase 5B creates the integration layer between Streamlit uploads and the physical-file interface expected by the existing backend.

The Standardizer, Validator, and Analyzer are not executed during this phase.

## Architecture

```text
Coach
  ↓
st.file_uploader()
  ↓
List of UploadedFile objects
  ↓
stage_uploaded_files()
  ↓
Validate supported extension
  ↓
Create safe filename
  ↓
Prevent duplicate filename collision
  ↓
TemporaryDirectory
  ↓
Write physical CSV/XLSX files
  ↓
Check files are non-empty/readable
  ↓
Return staging result
  ↓
Streamlit displays success/errors
  ↓
TemporaryDirectory context ends
  ↓
Temporary files automatically deleted
```

## Upload Design

The uploader accepts:

```text
.csv
.xlsx
```

and uses:

```python
accept_multiple_files=True
```

There is no hardcoded maximum of three files.

The returned value is a list of Streamlit `UploadedFile` objects.

## Staging Layer

The staging layer converts each `UploadedFile` into a physical file inside a `TemporaryDirectory`.

The main staging function receives:

```text
uploaded files
temporary directory path
```

and returns structured information about successful files and errors.

The result structure is:

```python
{
    "success": True/False,
    "message": "...",
    "files": [
        {
            "original_name": "...",
            "staged_name": "...",
            "path": "..."
        }
    ],
    "errors": [...]
}
```

This design keeps Streamlit UI code separate from filesystem logic.

## Filename Safety

The staging layer does not blindly use a user-supplied filename as a filesystem path.

Directory components are removed using:

```python
Path(filename).name
```

The filename is then cleaned so unusual characters are replaced with underscores.

The staged path is constructed underneath the temporary directory.

## Duplicate Filename Strategy

Duplicate original filenames are allowed, but they cannot share the same staged filename.

Example:

```text
Original                  Staged

meet_results.csv    →     meet_results.csv
meet_results.csv    →     meet_results_2.csv
meet_results.csv    →     meet_results_3.csv
```

This prevents one uploaded file from silently overwriting another.

The original filename remains stored in the staging result for traceability and user display.

## File Readability

After a file is written to the temporary directory, the staging layer checks that:

1. the file is not empty,
2. CSV files can be opened with Pandas,
3. XLSX files can be opened with Pandas.

This is not swim-data validation.

Standardization and validation rules remain in the existing backend modules.

## Error Design

One bad upload should not crash the entire application.

For multiple uploads, successful files are recorded separately from failed files.

Example:

```text
3 files uploaded
       ↓
2 readable files → successfully staged
1 bad file       → error recorded
       ↓
Streamlit shows both results
```

## Temporary File Lifetime

The temporary files only exist inside:

```python
with tempfile.TemporaryDirectory() as temp_dir:
```

When that context ends, the temporary directory and its contents are automatically deleted.

A stored path string does not keep the underlying file alive.

Because Streamlit can rerun `app.py` after user interactions, later code cannot assume that a temporary path from a previous run still points to an existing file.

Phase 5B does not require persistence across reruns. This issue will be considered when the Standardizer is connected in Phase 5C.

## Separation of Responsibilities

```text
Streamlit UI
    ↓
receives uploads and displays results

Staging functions
    ↓
convert uploads into safe temporary physical files

Standardizer
    ↓
NOT CALLED IN PHASE 5B

Validator
    ↓
NOT CALLED IN PHASE 5B

Analyzer
    ↓
NOT CALLED IN PHASE 5B
```

`standardizer.py` is not modified to understand Streamlit `UploadedFile` objects.

This preserves the existing backend interface and keeps web-specific behavior in the integration layer.

## Phase 5B Completion

Phase 5B is complete when the application can:

- accept multiple CSV/XLSX uploads,
- recognize each uploaded file,
- safely create temporary physical files,
- prevent duplicate filename overwrites,
- detect empty/unreadable files,
- report successful and failed staging clearly,
- automatically clean up temporary files,
- complete without running any Phase 4 pipeline stage.

---

# Phase 5C — Streamlit to Standardizer Integration

## Architecture

Phase 5C connects the browser interface to the existing Phase 4 Standardizer.

```text
Coach
  ↓
Streamlit file uploader
  ↓
UploadedFile objects
  ↓
Review selected files
  ↓
Run Standardizer button
  ↓
TemporaryDirectory
  ↓
stage_uploaded_files()
  ↓
Physical CSV/XLSX files
  ↓
standardize_files()
  ↓
Result dictionary
  ↓
 ┌─────────────────────────────┐
 │                             │
Stats                       Output Files
 │                             │
 ↓                             ↓
Files Processed       standardized_swim_data.xlsx
Rows Processed        standardized_swim_data_audit.xlsx
Warnings              standardization_warnings.xlsx
 │                             │
 └──────────────┬──────────────┘
                ↓
          Streamlit UI
```

## Responsibility Boundaries

The application is divided into three responsibilities.

```text
Streamlit UI
    ↓
Upload files
Display selected files
Start processing
Display results

Staging Layer
    ↓
Create safe filenames
Prevent filename collisions
Write temporary physical files
Check basic readability

Standardizer
    ↓
Normalize coach data
Generate warnings
Generate standardized output
Generate audit output
Return result dictionary
```

Standardization logic remains in `standardizer.py`.

It is not duplicated inside `app.py`.

## Temporary Input Location

Uploaded Streamlit files are written into a Python:

```python
tempfile.TemporaryDirectory()
```

The exact operating-system path is temporary and is not treated as a permanent project location.

The staged files only exist while the `TemporaryDirectory` context is active.

## Temporary Input Lifetime

The sequence is:

```text
TemporaryDirectory created
        ↓
Uploads written to directory
        ↓
Files physically exist
        ↓
standardize_files() executes
        ↓
Standardizer finishes reading files
        ↓
TemporaryDirectory context exits
        ↓
Temporary uploaded files deleted
```

`standardize_files()` must execute before the temporary directory is deleted.

## Standardizer Output Location

Standardizer outputs are written to:

```text
outputs/standardized/
```

This is deliberately separate from the temporary input directory.

Generated files therefore remain available after the uploaded temporary files have been deleted.

The generated outputs are:

```text
standardized_swim_data.xlsx
standardized_swim_data_audit.xlsx
standardization_warnings.xlsx
```

## Result Dictionary Flow

`standardize_files()` returns a structured result rather than requiring `app.py` to inspect the filesystem.

```text
standardize_files()
        ↓
{
    success,
    message,
    files,
    stats
}
        ↓
Streamlit
```

The UI uses:

```text
success → success/failure decision
message → user-facing status
stats   → metrics
files   → exact generated output paths
```

This keeps the interface between frontend and backend explicit.

## Standardized Data Display

After successful standardization, Streamlit loads the path returned as:

```python
result["files"]["standardized_file"]
```

and displays the resulting dataframe.

The UI does not independently reconstruct or standardize the data.

## Warning Display

The Standardizer returns both:

```python
result["stats"]["warnings"]
```

and:

```python
result["files"]["warning_file"]
```

If warnings exist, Streamlit displays a warning status and loads the Standardizer-generated warning report.

Warnings do not automatically change:

```python
result["success"]
```

to `False`.

Therefore the UI distinguishes:

```text
Success with no warnings
Success with warnings
Failure
```

## Audit Output

The audit output preserves provenance fields:

```text
source_file
row_number
```

The clean standardized output does not require these fields for its main coach-facing view.

The audit file exists for traceability and will be used when later pipeline stages need to identify the original source of a record.

## Staging Failure Policy

Each upload is staged independently.

If some files fail but other files succeed:

```text
Good uploads → Standardizer
Bad uploads  → staging error report
```

The Standardizer is called as long as at least one file was successfully staged.

If zero files are successfully staged:

```text
0 usable files
↓
Standardizer is not called
↓
Clear error displayed
```

## Standardizer Failure

If:

```python
result["success"] is False
```

the Streamlit application:

1. displays a standardization failure message;
2. displays `result["message"]`;
3. does not attempt to treat the run as successful.

No Validator or Analyzer follows the failed Standardizer.

## Streamlit Reruns

The processing action is controlled by:

```text
Run Standardizer
```

rather than automatically running whenever files are uploaded.

This prevents normal Streamlit reruns from automatically triggering backend processing.

Temporary input files do not survive after their `TemporaryDirectory` context ends.

Standardizer outputs remain because they are stored separately in `outputs/standardized/`.

No broad use of `st.session_state` is required for Phase 5C.

## Phase 5C Implemented Pipeline

```text
Browser
   ↓
Streamlit
   ↓
UploadedFile objects
   ↓
Temporary upload staging
   ↓
Physical coach files
   ↓
STANDARDIZER
   ↓
Result dictionary
   ↓
Standardized data + Audit data + Warnings
   ↓
Streamlit metrics and tables
```

Phase 5C deliberately ends here.

```text
Validator  → NOT CONNECTED
Analyzer   → NOT CONNECTED
FastAPI    → NOT CONNECTED
```
## Phase 5D – Validator Integration and Validation Review UI

### 1. Objective

Connect the existing Phase 4 Validator to the Streamlit application without rewriting any backend validation logic.

The application now supports uploading, staging, standardizing, validating, and reviewing swim records.

The Analyzer is not connected in this phase.

### 2. Updated Architecture

```text
Coach uploads CSV/XLSX files
            |
            v
     Streamlit (app.py)
            |
            v
    Temporary file staging
            |
            v
   Standardizer (standardizer.py)
            |
            v
   Persistent standardized audit file
            |
            v
     Validator (validator.py)
            |
       +----+----+
       |         |
       v         v
  Valid Data  Invalid Data
       |         |
       v         v
    Future    Validation Report
   Analyzer        |
                   v
              Human Review
```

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

The processing stages execute in order:

```text
Staging fails completely → STOP
Standardizer fails       → STOP
Validator fails          → STOP
Validator succeeds       → Display results
```

Validator only runs when:

```python
standardizer_result["success"]
```

is `True`.

A Validator failure displays its returned error message without crashing the application.

Invalid records do not automatically mean Validator failed.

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

### 9. Temporary File Lifecycle

Uploaded files are temporarily staged using `TemporaryDirectory()`.

The Standardizer reads these temporary files and writes persistent outputs to:

```text
outputs/standardized/
```

The Validator reads the persistent audit file and writes its own outputs to:

```text
outputs/validation/
```

The Validator does not need the original temporary uploaded files because its input is the Standardizer's persistent audit output.

### 10. Phase 5D – Output Lifecycle Considerations

The current backend uses fixed output filenames.

Running the pipeline again can overwrite previous output files.

The application uses file paths returned by the current processing result rather than searching for the newest file.

This reduces the risk of displaying an unrelated output file.

However, previous files may remain on disk after a failed run. The application must rely on the current stage's success status rather than treating file existence as proof of success.

Future versions could use timestamped or run-specific output folders to preserve processing history and separate different runs.

This is not implemented in Phase 5D.

### 11. Streamlit Rerun Considerations

Streamlit reruns the application script when users interact with certain controls.

Currently, processing is controlled by the **Run Standardizer** button, which also triggers Validator after successful standardization.

Results are displayed during that processing run.

Persistent output files remain on disk after Streamlit reruns, but displayed results may disappear following an unrelated interaction.

`st.session_state` was not introduced because Phase 5D does not require preserving results across those interactions.

It may be considered later if the interface needs persistent result views or multi-step processing controls.

### 12. Testing and Verification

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

### 13. Phase 5D Boundaries

Phase 5D implements:

```text
Upload → Stage → Standardize → Validate → Review
```

The following remain outside this phase:

- Analyzer integration
- Swimmer dashboards
- Rankings and charts
- Download controls
- Database and authentication
- FastAPI and deployment

The next phase will connect validated records to the Analyzer after Phase 5D receives approval.
# Phase 5E — Swimmer Performance Dashboard Design

## 1. Existing Analyzer Review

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

**Identified gap:** The current progress chart includes every swimmer/event combination. Phase 5E requires a chart filtered to the selected swimmer and event.

**Design decision:** Reuse existing Analyzer calculations and chart functions. Keep `app.py` responsible for selection, display, and workflow coordination.

The application will use st.session_state to preserve Analyzer results across Streamlit reruns. Changing the selected swimmer or event will update the dashboard without rerunning the pipeline. A new upload and processing run will replace the previous session results. Temporary output files may be deleted once the required data and downloadable file contents have been safely retained.
## Phase 5E — Analyzer Integration and Swimmer Performance Dashboard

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

**Current limitation:** Generated output directories are persistent. Automatic deletion and coach downloads are not yet implemented.

### 4. Session-State Management

Streamlit uses `st.session_state` to retain two datasets:

- `swimmer_summary`: Aggregated performance statistics returned by the Analyzer.
- `valid_records`: Individual validated swim records, including dates and times.

The application clears both datasets when:

- The uploaded file selection or contents change.
- A new pipeline execution begins.

Uploaded file changes are detected using filenames and SHA-256 content hashes.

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

The chart uses validated individual swim records filtered by swimmer and event.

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

### 8. Phase Boundaries and Future Work

Phase 5E focuses on connecting the existing backend to an interactive dashboard.

Deferred features include:

- Immediate downloads of reports and charts for coaches.
- Automatic cleanup of completed run directories.
- Output retention policies.
- Additional dashboard features and user-facing refinements.

These features are not required for Phase 5E completion.
# Phase 5F — Event Rankings and Coach Summary Design

## 1. Objective

Extend the Streamlit application to display Event Rankings and Coach Summary reports generated by the existing Analyzer.

The dashboard must use existing backend calculations rather than duplicate them.

## 2. Event Rankings

- Load `event_rankings.xlsx` into Streamlit session state after successful analysis.
- Provide an event dropdown.
- Display rank, swimmer name, and best time for the selected event.
- Handle missing columns and empty reports.
- Changing the selected event must not rerun the pipeline.

## 3. Coach Summary

Load all three worksheets from `coach_summary.xlsx` using `pd.read_excel(..., sheet_name=None)`.

**Overview:** Display unique swimmers, unique events, total valid swims, and swimmer-event pairs.

**Event Champions:** Display the fastest swimmer and best time for each event.

**Top Improved:** Display swimmer, event, swim count, improvement to latest time, and improvement percentage.

All displayed values come from the Analyzer.

## 4. Session-State Management

The application stores four datasets:

- `swimmer_summary`
- `valid_records`
- `event_rankings`
- `coach_summary`

All four are cleared when uploaded files change or a new pipeline run begins.

New results are stored only after successful analysis. Dashboard selections do not trigger pipeline execution.

## 5. Event Best-Times Chart

The existing Analyzer generates an event best-times chart.

This chart was not added to the Event Rankings dashboard because it compares times across different swimming events. Differences in distance and stroke make direct comparisons potentially misleading.

The Analyzer continues generating the chart as an output file.

## 6. Backend Changes

No changes were required to `analyzer.py`, `standardizer.py`, or `validator.py`.

Phase 5F extends only the Streamlit presentation layer.

## 7. Validation

The implementation was checked using valid, invalid, mixed, and multi-swimmer datasets.

Ten manual test scenarios were completed. The existing automated regression suite passed all 63 tests.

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