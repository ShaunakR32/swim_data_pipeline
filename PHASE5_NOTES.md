# Phase 5 Notes — Web Application and API Foundations

## Goal

Phase 5 turns the Phase 4 command-line Swim Data Pipeline into a coach-usable web application.

**Flow:** Coach → Streamlit → upload CSV/XLSX → Standardizer → Validator → Analyzer → dashboard/reports/charts/downloads.

The existing backend stays in its modules. `app.py` is the **manager**; it should not duplicate backend logic.

## Frontend vs Backend

**Frontend:** what the coach sees. Streamlit provides uploads, buttons, messages, tables, metrics, charts, selectors, and downloads.

**Backend:** the actual work:
- `standardizer.py` cleans/standardizes.
- `validator.py` checks records against rules.
- `analyzer.py` creates statistics, rankings, reports, and charts.

Mental model: `app.py` = manager; backend modules = specialized employees.

## Streamlit

Run locally with:

`python -m streamlit run app.py`

Main commands for this project:
- `st.set_page_config()` — page/browser settings
- `st.title()` — main heading
- `st.write()` — text
- `st.info()`, `st.success()`, `st.warning()`, `st.error()` — messages
- `st.file_uploader()` — upload files
- `st.button()` — trigger actions
- `st.metric()` — important numbers
- `st.dataframe()` — tables
- `st.selectbox()` — select swimmer/event
- `st.download_button()` — downloads
- `st.session_state` — preserve needed values across reruns

Streamlit reruns the script top-to-bottom after widget interactions.

## Uploaded Files

`st.file_uploader()` returns a Streamlit `UploadedFile` object. Before upload, the variable is `None`. After upload, it is a file-like object held in memory.

It is **not automatically saved** into `inputs/coach_files/`.

Pandas can directly preview it with `pd.read_csv(uploaded_file)`.

The existing Standardizer expects real files in a directory. When the pipeline is connected, `app.py` will write the current uploads into a **temporary directory** and give that directory to the Standardizer.

Temporary storage is better because it:
- isolates the current run;
- prevents old files from being processed accidentally;
- preserves filenames/extensions;
- cleans temporary inputs afterward;
- lets Phase 4 Standardizer stay unchanged.

## Result Dictionaries

Phase 4 modules already return structured dictionaries such as:

```python
{
    "success": True,
    "message": "Validation completed successfully.",
    "files": {...},
    "stats": {...},
}
```

This is useful because `app.py` can directly read:
- `result["success"]` to decide whether to continue;
- `result["message"]` to show a message;
- `result["stats"]` for metrics;
- `result["files"]` for reports/downloads.

Fail-fast rules remain:
- Standardizer fails → stop.
- Validator fails → stop.
- Validator succeeds but has zero valid rows → stop before Analyzer.
- Analyzer fails → keep earlier successful outputs and report the failure.

## API Basics

An **API** is a contract that lets one program ask another program to do something.

Restaurant analogy:
- HTTP = communication rules
- API = service system/messenger
- endpoint = one specific available operation
- request = order sent
- response = result returned
- JSON = a common structured data format

### HTTP methods used later

**GET** retrieves information. Example: `GET /health`.

**POST** sends data for processing. Example: `POST /validate`.

An endpoint is commonly identified by **HTTP method + path**. `GET /validate` and `POST /validate` are different operations.

Possible future endpoints:
- `GET /health`
- `POST /standardize`
- `POST /validate`
- `POST /analyze`

Useful status codes:
- **200** success
- **201** created
- **400** bad request
- **404** not found
- **500** server error

## Thin Endpoints

An endpoint should be a doorway, not the worker.

Preferred design:

Client → HTTP request → FastAPI endpoint → existing backend function → result → HTTP response → client.

Do not move validation rules into the API endpoint.

## Direct Function Calls vs API Calls

First working Streamlit version:

Streamlit `app.py` → direct Python function → backend module.

Example: `result = standardize_files(...)`.

Later Phase 5I:

Streamlit/another client → HTTP → FastAPI endpoint → backend module.

The API is not required for the first working web app.

## Phase 5A Prototype

The first `app.py` intentionally only:
1. creates the page;
2. accepts one CSV;
3. reads it with pandas;
4. displays row count;
5. displays the DataFrame;
6. shows a readable error if loading fails.

It does not yet call Standardizer, Validator, or Analyzer.

---

# Phase 5B — Upload and Temporary File Staging

## Multiple File Uploads

Phase 5B allows the coach to upload multiple `.csv` and `.xlsx` files at the same time.

Streamlit uses:

```python
st.file_uploader(
    "Upload CSV/XLSX file(s)",
    type=["csv", "xlsx"],
    accept_multiple_files=True,
)
```

When `accept_multiple_files=True`, Streamlit returns a list of `UploadedFile` objects.

These objects are file-like objects held by Streamlit. They are not normal physical files already stored inside `inputs/coach_files/`.

Because the existing Standardizer expects physical files in a directory, the uploaded files need to be staged before they can eventually be passed to the Standardizer.

## TemporaryDirectory

Python's built-in `tempfile` module provides `TemporaryDirectory()`.

A temporary directory exists so a program can store files that are only needed for a short period of time.

When this code begins:

```python
with tempfile.TemporaryDirectory() as temp_dir:
```

Python creates a real temporary directory in the operating system's temporary storage area.

Files can then be written into that directory and treated like normal physical files.

When the `with` block ends, Python automatically deletes the temporary directory and the files inside it.

This is preferable to permanently copying uploads into `inputs/coach_files/` because old uploads could remain there and accidentally be included in a later run. A temporary directory keeps each staging operation isolated and automatically cleans up afterward.

## Converting UploadedFile Objects Into Physical Files

The browser upload starts as a Streamlit `UploadedFile`.

The staging layer gets the bytes from the uploaded file and writes them into the temporary directory:

```text
Streamlit UploadedFile
        ↓
Get uploaded bytes
        ↓
TemporaryDirectory
        ↓
Physical .csv/.xlsx file
```

This creates the type of physical file that the existing backend will eventually be able to process.

I did not modify `standardizer.py` to accept Streamlit objects because the frontend and backend should stay separate. The staging layer handles the conversion between them.

## Filename Safety

A filename supplied by a user should not automatically be trusted as a filesystem path.

For example, a filename containing directory components such as:

```text
../../file.csv
```

could potentially cause a program to write outside the intended directory if it were used directly.

The staging code first uses:

```python
Path(filename).name
```

to keep only the filename and remove directory components.

It also replaces unusual characters in the filename with underscores. The final staged path is then created underneath the temporary directory.

This provides a simple safeguard against an uploaded filename controlling where the program writes a file.

## Duplicate Filenames

Two uploaded files can have the same original filename.

For example:

```text
meet_results.csv
meet_results.csv
```

If both were written using the same path, the second file could overwrite the first one.

The staging code prevents this by generating a unique staged filename:

```text
meet_results.csv
meet_results_2.csv
meet_results_3.csv
```

The original filename is also remembered so the application can still show which uploaded file each staged file came from.

## Staging Functions

The staging logic is separated from the Streamlit display code.

The main functions are:

- `make_safe_filename()` — creates a safer filename.
- `make_unique_filename()` — prevents filename collisions.
- `check_staged_file()` — checks that a file is non-empty and readable.
- `stage_uploaded_files()` — manages the staging process.

The staging function returns a result dictionary containing:

```python
{
    "success": True,
    "message": "...",
    "files": [...],
    "errors": [...]
}
```

This keeps the file-processing logic separate from the UI. Streamlit reads the result and decides which success, warning, or error messages to display.

## Basic File Checks

Phase 5B checks whether an uploaded file:

- has a supported `.csv` or `.xlsx` extension,
- is not empty,
- can be opened by Pandas.

For example:

```python
pd.read_csv(file_path, nrows=5)
```

or:

```python
pd.read_excel(file_path, nrows=5)
```

This is only a readability check. Phase 5B does not validate the actual swim records.

For example, a readable file containing an invalid age is still allowed through staging. Data validation remains the responsibility of the Validator in a later phase.

If one uploaded file fails, the application reports that file separately instead of crashing and losing the successfully staged files.

## TemporaryDirectory and Streamlit Reruns

A temporary file only exists while its `TemporaryDirectory` context is active.

For example:

```python
with tempfile.TemporaryDirectory() as temp_dir:
    # staged files exist here

# staged files have been deleted here
```

The path string may still exist in a Python result after the block ends, but the actual file it points to has been deleted.

This matters because Streamlit reruns the script after many widget interactions. A later rerun cannot assume that temporary files created during an earlier run still exist.

For Phase 5B this is acceptable because the files only need to exist long enough to prove that they can be safely staged and checked.

Phase 5C will need to consider the lifetime of these files when the Standardizer is connected.

## Standard Library vs Third-Party Packages

`tempfile`, `pathlib`, and `re` are part of Python's standard library.

They need to be imported in the code, but they do not need to be installed separately. Therefore, they do not belong in `requirements.txt`.

Third-party packages such as `pandas` and `streamlit` do need to be installed separately and remain in `requirements.txt`.

## Phase 5B Testing

I tested:

- no files uploaded,
- multiple files,
- CSV files,
- XLSX files,
- a mixture of CSV and XLSX,
- an empty/unreadable file,
- partial success when one file fails,
- duplicate filenames.

For duplicate filenames, two files with the same original name were successfully staged as separate files. The second staged filename received `_2` so it did not overwrite the first.

No Standardizer, Validator, or Analyzer functions are called during Phase 5B.

---

# Phase 5C — Connecting Streamlit to the Standardizer

## Goal

Phase 5C connects the Streamlit frontend to the existing Phase 4 Standardizer for the first time.

The Phase 5C workflow is:

```text
Upload CSV/XLSX files
        ↓
Streamlit UploadedFile objects
        ↓
Review selected files
        ↓
Click Run Standardizer
        ↓
TemporaryDirectory
        ↓
Physical staged files
        ↓
standardize_files()
        ↓
Standardizer result dictionary
        ↓
Streamlit displays results
```

The Validator and Analyzer are not connected in this phase.

## Explicit Processing Button

Uploading files does not automatically run the Standardizer.

The user must click:

```text
Run Standardizer
```

This is useful because Streamlit reruns the script after many user interactions. Standardization should only occur when the user explicitly requests it rather than automatically running during every rerun.

The interaction is:

```text
Upload
  ↓
Review selected files
  ↓
Run Standardizer
  ↓
Process files
```

## Temporary Input Lifetime

Streamlit uploads begin as `UploadedFile` objects rather than normal physical files.

The existing Standardizer expects a directory containing physical CSV/XLSX files.

Phase 5B already created the staging layer that converts uploaded files into temporary physical files.

Phase 5C runs:

```python
standardize_files(
    temp_dir,
    STANDARDIZED_OUTPUT_FOLDER,
)
```

while the `TemporaryDirectory` still exists.

This ordering is necessary because once:

```python
with tempfile.TemporaryDirectory() as temp_dir:
```

ends, Python deletes the temporary directory and its files.

Therefore, this would be incorrect:

```text
Stage files
↓
Delete TemporaryDirectory
↓
Call Standardizer
```

The Standardizer would receive a path to files that no longer exist.

The correct order is:

```text
Create TemporaryDirectory
↓
Stage uploads
↓
Call Standardizer while files exist
↓
Standardizer finishes reading files
↓
TemporaryDirectory ends
↓
Temporary uploads are deleted
```

## Temporary Inputs vs Standardizer Outputs

The temporary uploaded files and Standardizer output files have different lifetimes.

Temporary inputs exist only long enough for the Standardizer to read them.

Standardizer outputs are written to:

```text
outputs/standardized/
```

rather than inside the temporary upload directory.

The Standardizer creates:

```text
standardized_swim_data.xlsx
standardized_swim_data_audit.xlsx
standardization_warnings.xlsx
```

These files remain after the temporary input directory is deleted.

This allows Streamlit and later pipeline stages to continue using the generated outputs.

## Reusing the Existing Standardizer

Phase 5C imports:

```python
from standardizer import standardize_files
```

The existing backend standardization logic was not copied into `app.py`.

`app.py` controls the web workflow.

`standardizer.py` continues to own:

- column normalization,
- column aliases,
- text cleaning,
- event normalization,
- date conversion,
- age conversion,
- swim-time conversion,
- duplicate handling,
- standardization warnings,
- output generation.

This keeps the frontend and backend responsibilities separate.

## Standardizer Result Dictionary

The Streamlit application uses the result dictionary already returned by `standardize_files()`.

A successful result contains:

```python
{
    "success": True,
    "message": "Standardization completed successfully.",
    "files": {
        "standardized_file": ...,
        "audit_file": ...,
        "warning_file": ...
    },
    "stats": {
        "files_processed": ...,
        "rows_processed": ...,
        "warnings": ...
    }
}
```

The application uses:

```python
result["success"]
```

to determine whether standardization succeeded.

It uses:

```python
result["message"]
```

for the user-facing status message.

It uses:

```python
result["stats"]
```

for processing metrics.

It uses:

```python
result["files"]
```

to access the exact files created by the Standardizer.

The application does not search the output directory to guess which files were created.

## Standardization Metrics

After a successful run, Streamlit displays:

```text
Files Processed
Rows Processed
Warnings
```

The values come directly from:

```python
result["stats"]
```

and are not hardcoded.

## Warnings vs Failure

A standardization warning is not the same as a Standardizer failure.

For example, during Phase 5C testing:

```text
Files Processed: 1
Rows Processed: 9
Warnings: 7
```

The Standardizer still returned:

```python
"success": True
```

The run therefore succeeded with warnings.

Streamlit displays the warning count and reads the Standardizer-generated warning workbook so the user can inspect the individual warnings.

The UI does not recreate the warning logic.

## Staging Errors vs Standardization Warnings

A staging error happens before the Standardizer runs.

For example, an empty or unreadable file may fail when Pandas attempts to open it.

A standardization warning occurs after a readable file reaches the Standardizer and the Standardizer identifies a value that requires attention.

Conceptually:

```text
Unreadable/corrupt file
        ↓
Staging error

Readable file with problematic data
        ↓
Standardizer
        ↓
Standardization warning
```

## Standardized Output vs Audit Output

The Standardizer produces both:

```text
standardized_swim_data.xlsx
```

and:

```text
standardized_swim_data_audit.xlsx
```

The clean standardized file removes:

```text
source_file
row_number
```

and is suitable for viewing standardized swim data.

The audit file preserves:

```text
source_file
row_number
```

so a record can later be traced back to its original uploaded file and row.

This provenance information will be important when the Validator is connected because an invalid record can be traced back to its source.

## Partial Staging Success

The current staging policy allows successfully staged files to continue even if another uploaded file fails staging.

For example:

```text
10 uploaded files
↓
9 readable files
1 unreadable file
↓
9 files staged
1 staging error reported
↓
Standardizer processes the 9 usable files
```

The failed file is reported separately.

This behavior is deliberate and prevents one unreadable upload from discarding all of the other usable files.

## Complete Failure

If no uploaded files can be staged, the Standardizer is not called.

The application displays:

```text
The Standardizer was not run because no usable uploaded files were available.
```

If `standardize_files()` itself returns:

```python
"success": False
```

Streamlit displays the returned failure message rather than treating the run as successful.

Expected failures are therefore presented to the user without requiring a raw traceback.

# Phase 5C – Streamlit Rerun Considerations

Streamlit reruns `app.py` from top to bottom after many user interactions.

The temporary uploaded physical files only exist while their `TemporaryDirectory` context is active. They cannot be assumed to exist during a later rerun.

The Standardizer-generated files are different because they are written to the persistent:

```text
outputs/standardized/
```

directory.

Phase 5C does not currently require `st.session_state` for the main processing workflow.

The Standardizer is run only when the user explicitly clicks `Run Standardizer`, and its outputs are read and displayed during that processing run.

If later phases require interface state or results to remain available across additional widget interactions, session state can be introduced for that specific purpose rather than being added everywhere prematurely.

## Phase 5C Testing

Phase 5C was tested with multiple conditions.

### Clean XLSX

A clean XLSX file was uploaded.

Result:

```text
Files Processed: 1
Rows Processed: 1
Warnings: 0
```

Standardization succeeded.

The standardized data appeared in Streamlit.

The audit output contained one row and preserved:

```text
source_file
row_number
```

All three Standardizer output files were created in `outputs/standardized/`.

### Standardization Warning Test

`broken_and_edge_cases.csv` was uploaded.

Result:

```text
Files Processed: 1
Rows Processed: 9
Warnings: 7
```

Standardization succeeded despite the warnings.

The warning report was displayed separately from the standardized data.

This confirmed that warnings do not automatically mean Standardizer failure.

### Problematic Upload Test

`empty_file.csv` was uploaded.

Staging reported:

```text
empty_file.csv: No columns to parse from file
```

No usable files remained.

The Standardizer was therefore not run.

The application displayed:

```text
The Standardizer was not run because no usable uploaded files were available.
```

The application did not crash.

## Backend Regression Testing

After the Phase 5C Streamlit integration, the existing automated backend tests were run using:

```powershell
python -m pytest
```

Result:

```text
59 passed in 2.04s
```

All 59 existing Standardizer and Validator tests passed.

This confirms that adding the Streamlit interface and Standardizer integration did not break the tested Phase 4 backend behavior.

## Phase 5C Boundary

Phase 5C stops at:

```text
UPLOAD
  ↓
STAGE
  ↓
STANDARDIZE
  ↓
DISPLAY STANDARDIZATION RESULT
```

The Validator and Analyzer are not called.

They will be connected in later phases.

## Phase 5D – Validator Integration

### Goal
Connect the existing Phase 4 Validator to the Streamlit application without rewriting backend validation logic.

### Implementation
- Imported validate_file() from validator.py.
- Created a persistent validation output directory.
- Passed the Standardizer's audit_file directly to Validator.
- Ensured Validator only runs when Standardizer succeeds.
- Used the Validator's returned result dictionary to display results.

### Validation UI
The application now displays:
- Rows Checked
- Valid Rows
- Invalid Rows
- Validation Warnings
- Valid Records
- Invalid Records
- Validation Report

### Error Handling
- Standardizer failure prevents Validator from running.
- Validator failure displays an error without crashing Streamlit.
- Invalid records are kept separate from valid records.
- Zero valid records produces a warning that analysis cannot proceed.
- Validation warnings do not automatically mean Validator failed.

### Provenance
The audit file preserves source_file and row_number.
These fields allow invalid records to be traced back to their original uploaded files.

### Manual Testing
- Clean valid data: Passed
- Mixed valid and invalid data: Passed
- Multiple validation errors: Passed
- All-invalid data: Passed
- Duplicate records: Passed
- Standardizer failure: Passed
- Validator failure: Passed
- Multiple-file provenance: Passed
- Repeated processing: Passed

### Automated Regression Testing
Command: python -m pytest

Result: 59 passed in 1.85s

### Phase Boundary
Phase 5D connects upload, staging, standardization, validation, and result display.

Analyzer is not connected yet.

## Phase 5E — Implementation Notes and Test Results

**Status:** Implementation completed; ready for revision assessment.

### 1. Completed Features

- Connected the Phase 4 Analyzer to the Streamlit application.
- Added a valid-record check before Analyzer execution.
- Implemented unique UUID-based output folders.
- Added Analyzer success and failure messages.
- Loaded Analyzer summary data into Streamlit session state.
- Stored validated individual swim records for chart generation.
- Added swimmer and event dropdowns.
- Added seven performance metrics.
- Integrated swimmer progress charts using the existing Analyzer chart function.
- Added single-swim trend messaging.
- Added stale-result protection when uploads change or a new run starts.
- Updated the application title, button label, and footer to reflect Phase 5E.

### 2. Manual Test Results

**Test A — Single Valid Record**

Input: `correct_swim_data.xlsx`

Results:

- 1 record checked.
- 1 valid record.
- 0 invalid records.
- Analyzer completed successfully.
- 1 swimmer and 1 event analyzed.
- 2 Analyzer charts generated.
- Dashboard displayed all seven metrics.
- Progress chart displayed one point at 114.04 seconds.
- Single-swim trend message displayed correctly.

**Result: PASS**

**Test B — Multiple Swimmers and Events**

Input: `phase5e_multi_swimmer_test.csv`

Tested two swimmers across two events.

Verified results:

| Swimmer | Event | Swims | Best Time | Improvement |
|---|---|---:|---:|---:|
| Alex_Carter | 200 Fly | 3 | 110.20 s | +8.30 s |
| Alex_Carter | 100 Free | 1 | 55.80 s | +0.00 s |
| Jamie_Lee | 200 Fly | 2 | 121.00 s | +4.00 s |
| Jamie_Lee | 100 Free | 1 | 61.20 s | +0.00 s |

Swimmer selection, event filtering, metrics, and progress charts displayed the expected values.

**Result: PASS**

**Test C — Mixed Valid and Invalid Records**

Inputs:

- `correct_swim_data.xlsx`
- `invalid_age_decimal.xlsx`

Results:

- 2 records checked.
- 1 valid record.
- 1 invalid record.
- Invalid record identified in the validation report.
- Source file and original row number preserved.
- Analyzer processed only the valid record.
- Dashboard displayed the valid 114.04-second performance.

**Result: PASS**

**Test D — All-Invalid Records**

Input: `broken_and_edge_cases.csv`

Results:

- 9 records checked.
- 0 valid records.
- 9 invalid records.
- 63 validation-report entries.
- Validation report displayed.
- Analyzer skipped.
- No stale dashboard displayed.
- No Python exception after correcting the Analyzer condition.

**Result: PASS**

**Test E — Uploaded File Changes**

Verified that removing or replacing uploaded files clears the previous dashboard before a new pipeline run.

**Result: PASS**

**Test F — Analyzer Failure Handling**

Added `tests/test_phase5e_analyzer_failure.py`.

Four isolated tests passed:

1. Analyzer failure shows an error without storing dashboard results.
2. All-invalid records skip Analyzer execution.
3. Validator failure skips Analyzer execution.
4. Analyzer success checks are guarded and not duplicated.

These are isolated code-level tests, not a complete Streamlit browser failure test.

**Result: PASS**

### 3. Automated Regression Tests

Command:

`python -m pytest`

Final results:

- Existing Standardizer and Validator tests: 59 passed.
- New Phase 5E tests: 4 passed.
- **Total: 63 passed in 2.08 seconds.**
- No failed tests.

### 4. Bugs Identified and Corrected

**Bug 1 — Undefined `run_folder`**

Cause: Incorrect placement of the run-folder assignment.

Resolution: Generate the UUID run folder inside the pipeline button handler.

**Bug 2 — Incorrect placement of dashboard metrics**

Cause: Metrics code referenced `selected_data` outside the dashboard section.

Resolution: Moved the metrics into the appropriate dashboard scope.

**Bug 3 — Undefined `analyzer_result`**

Cause: The Analyzer success check ran even when zero valid records prevented Analyzer execution. A duplicate condition also existed.

Resolution: Removed the duplicate condition and nested the Analyzer success/failure handling inside the valid-record check.

**Bug 4 — Stale dashboard results**

Cause: Streamlit session state could retain previous results after uploaded files changed.

Resolution: Clear both `swimmer_summary` and `valid_records` when uploaded file contents change or a new run starts.

### 5. Current Limitations

- Generated output files remain in UUID run folders until manually removed.
- Coaches cannot yet download generated reports directly through the Streamlit interface.
- Session-state data is not permanent storage.
- The new Phase 5E tests do not replace full end-to-end browser testing.

### 6. Phase 5E Completion Summary

The application now supports:

**Upload → Standardize → Validate → Analyze → Display Dashboard**

Successful runs produce swimmer statistics and progress charts. Invalid records remain available for review but are excluded from analysis.

The implementation has passed the recorded manual checks and all 63 automated tests.

**Next milestone:** Submit Phase 5E for revision before proceeding with additional features.

# Phase 5F — Implementation Notes

## 1. What I Completed

I extended the Streamlit dashboard to display two additional Analyzer reports:

**Event Rankings**
- Added a dropdown to select a swimming event.
- Displayed each swimmer's rank and best time.
- Used the rankings already calculated by `analyzer.py`.
- Added checks for empty reports and missing columns.

**Coach Summary**
- Added four overview metrics: swimmers, events, valid swims, and swimmer-event pairs.
- Added an Event Champions table.
- Added a Top Improved table showing swim count and improvement.
- Loaded all three worksheets from `coach_summary.xlsx`.

## 2. Changes to app.py

I added two session-state variables:

- `event_rankings`
- `coach_summary`

The Event Rankings report is loaded with `pd.read_excel()`.

The Coach Summary uses `sheet_name=None` to load all three worksheets into a dictionary.

I also updated both session-state clearing locations so all four datasets are removed when:
- The uploaded files change.
- A new pipeline run begins.

This prevents old results from appearing after a different dataset is uploaded.

## 3. Important Design Decisions

**Reuse backend calculations:** Rankings, best times, and improvement percentages remain calculated in `analyzer.py`. Streamlit only displays these results.

**Use session state:** Changing a dropdown updates the displayed data without rerunning the Standardizer, Validator, or Analyzer.

**Keep the existing event chart as an output:** The Analyzer generates an event best-times chart, but I did not add it to the dashboard because comparing times across different swimming events can be misleading.

**Preserve existing functionality:** I did not modify the Standardizer, Validator, or Analyzer modules.

## 4. Testing Completed

I completed ten test scenarios covering:

1. Replacing an uploaded dataset.
2. Processing an all-invalid dataset.
3. Processing mixed valid and invalid records.
4. Running Analyzer failure-handling tests.
5. Running the complete automated test suite.
6. Switching dashboard selections without rerunning the pipeline.
7. Removing all uploaded files.
8. Running the same dataset twice.
9. Recovering after an invalid dataset.
10. Comparing dashboard values against the Excel reports.

**Automated results:**
- Analyzer failure-handling tests: 4 passed.
- Full regression suite: 63 passed.

**Multi-swimmer verification:**
- 2 swimmers
- 2 events
- 7 valid swims
- 4 swimmer-event pairs

Event Rankings, Event Champions, and Top Improved values matched the Excel outputs.

## 5. Problems and Lessons Learned

**Session-state clearing:** I needed to update both clearing locations, not just the Run button, to prevent stale data.

**Excel worksheets:** I learned that `pd.read_excel()` normally reads one worksheet, while `sheet_name=None` reads all worksheets.

**Dashboard organization:** Separate sections for rankings, team metrics, champions, and improvements make the results easier to understand.

**Avoiding duplicate logic:** Reusing Analyzer outputs makes the application easier to test and maintain.

**UI readability:** I shortened the metric label from "Swimmer-Event Combinations" to "Swimmer-Event Pairs" because the original label was truncated.

## 6. Remaining Limitations

- The missing-column handling in Event Rankings has not been manually tested with a deliberately modified report.
- The Analyzer failure tests are automated; a failure was not manually triggered through the Streamlit interface.
- The dashboard currently displays raw column names in several tables.
- Improvement percentages could be formatted to two decimal places for readability.
- The generated event best-times chart is not displayed in Streamlit.

## 7. Phase 5F Status

**Implementation complete.**

Event Rankings and Coach Summary are working, the existing automated tests pass, and the dashboard results match the Analyzer reports.

The phase is ready for revision feedback, with the remaining limitations documented.

## Phase 5H — Code Quality and Maintainability

### Improvements Completed

- Updated `.gitignore` to exclude virtual environments, testing caches, credentials, and temporary Excel files.
- Centralized supported file extensions and run-directory configuration in `configs.py`.
- Created `clear_pipeline_state()` to eliminate repeated session-state clearing logic.
- Added independent error handling when loading Analyzer reports into session state.
- Improved error messages for malformed uploads.
- Removed development phase numbers from the application interface.
- Corrected outdated comments describing output locations.

### Code Quality Assessment

- Preserved separation between frontend and backend modules.
- Retained the command-line interface and its logging utilities.
- Reduced unnecessary duplication without restructuring the application.
- Improved path portability and error handling.
- Checked for unused imports and local variables using Ruff.

### Verification

Command: `python -m ruff check . --select F401,F841`

Result: All checks passed.

The existing backend architecture and processing rules remain unchanged. No unrelated features were introduced.