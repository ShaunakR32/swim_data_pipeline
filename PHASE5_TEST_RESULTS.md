# Phase 5E — Test Results

**Project:** Swim Data Pipeline  
**Phase:** 5E — Analyzer Integration and Swimmer Performance Dashboard  
**Status:** Tests completed; reviewer assessment pending

## 1. Manual test scenarios

| Scenario                                                              | Expected behavior                                                     | Actual behavior observed                                                                                                                                  | Status   |
|-----------------------------------------------------------------------|-----------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------|----------|
| Single valid record (`correct_swim_data.xlsx`)                        | 1 valid row; Analyzer runs; dashboard and chart appear                | 1 checked, 1 valid, 0 invalid; Analyzer succeeded; 1 swimmer, 1 event, 2 Analyzer charts; seven metrics and a single-point chart at 114.04 s              | **PASS** |
| Multiple swimmers/events (`phase5e_multi_swimmer_test.csv`)           | Dropdowns filter summary and chart for each swimmer/event             | Alex_Carter and Jamie_Lee selections displayed correct per-event values and plots                                                                         | **PASS** |
| Mixed records (`correct_swim_data.xlsx` + `invalid_age_decimal.xlsx`) | 1 valid and 1 invalid; invalid row excluded from analysis             | 2 checked, 1 valid, 1 invalid; validation report identified `invalid_age_decimal.xlsx`, row 2, missing age; dashboard used the valid 114.04 s record only | **PASS** |
| All-invalid (`broken_and_edge_cases.csv`)                             | Display report; skip Analyzer; no stale dashboard or Python exception | 9 checked, 0 valid, 9 invalid, 63 validation-report entries; Analyzer skipped; no dashboard or error                                                      | **PASS** |
| Uploaded file removed/replaced                                        | Old dashboard clears before a new run                                 | Old dashboard disappeared when uploads were removed or changed                                                                                            | **PASS** |
| Single-swim event                                                     | Show one point and explain that a trend is unavailable                | Chart showed one point and the no-trend information message                                                                                               | **PASS** |
| Multiple dated swims                                                  | Show progress in date order; faster times higher                      | Alex_Carter 200 Fly showed three points at 118.50, 114.80, 110.20 s; Jamie_Lee 200 Fly showed two points at 125.00, 121.00 s                              | **PASS** |
| Unique run folders                                                    | Separate executions do not overwrite one another                      | Two distinct UUID folders were observed under `outputs/runs/`                                                                                             | **PASS** |

### Verified swimmer/event values

| Swimmer     | Event    | Swims | Best time | Improvement |
|-------------|----------|------:|----------:|------------:|
| Alex_Carter | 200 Fly  |     3 |  110.20 s |     +8.30 s |
| Alex_Carter | 100 Free |     1 |   55.80 s |     +0.00 s |
| Jamie_Lee   | 200 Fly  |     2 |  121.00 s |     +4.00 s |
| Jamie_Lee   | 100 Free |     1 |   61.20 s |     +0.00 s |

## 2. Isolated Analyzer failure-handling tests

Test module: `tests/test_phase5e_analyzer_failure.py`.

Command:

``` powershell
python -m pytest tests/test_phase5e_analyzer_failure.py -v
```

| Test                                                          | Expected behavior                                                              | Actual behavior | Status   |
|---------------------------------------------------------------|--------------------------------------------------------------------------------|-----------------|----------|
| `test_analyzer_failure_shows_error_without_dashboard_results` | Simulated Analyzer failure displays an error and does not save dashboard state | Passed          | **PASS** |
| `test_all_invalid_records_skip_analyzer`                      | Zero valid rows prevents Analyzer call                                         | Passed          | **PASS** |
| `test_validator_failure_skips_analyzer`                       | Failed validation prevents Analyzer call                                       | Passed          | **PASS** |
| `test_analyzer_success_check_is_guarded_and_not_duplicated`   | Analyzer success check occurs once, inside the valid-row guard                 | Passed          | **PASS** |

**Result:** 4 passed in 0.18 seconds.

These tests isolate the Analyzer-handling block from `app.py` with
simulated backend results. They **do not** constitute a full Streamlit
browser-level failure test.

## 3. Complete automated regression suite

Command:

``` powershell
python -m pytest
```

| Test group                                | Result                        |
|-------------------------------------------|-------------------------------|
| Existing Standardizer and Validator tests | 59 passed                     |
| New Phase 5E Analyzer-handling tests      | 4 passed                      |
| **Total**                                 | **63 passed in 2.08 seconds** |

No failures were reported in the final run.

## 4. Issues found and corrected during Phase 5E

- **Undefined `run_folder`:** Moved UUID run-folder creation into the
  pipeline button handler.
- **Undefined `selected_data`:** Moved metric display into the swimmer
  dashboard scope.
- **Undefined `analyzer_result` with all-invalid data:** Removed
  duplicate Analyzer success checks and nested the remaining check under
  successful validation with at least one valid row.
- **Stale dashboard after changing uploads:** Cleared both
  `swimmer_summary` and `valid_records` when the upload signature
  changes or a new run begins.

## 5. Screenshot evidence to submit separately

Attach readable, full-resolution screenshots of:

1.  Successful Analyzer execution and Analyzer statistics.
2.  Swimmer selection (Alex_Carter and Jamie_Lee).
3.  Event selection (100 Free and 200 Fly).
4.  Seven performance metrics for a selected swimmer/event.
5.  Progress chart with multiple dated swims.
6.  All-invalid validation (9 invalid, 0 valid, no dashboard) or another
    failure/empty-data scenario.

**Evidence limitation:** Screenshot files must be supplied separately.
This document records observed results but does not embed screenshots.

## 6. Final assessment

The completed tests support that the Phase 5E pipeline works for the
recorded valid, mixed, and all-invalid cases. The Analyzer failure path
passed isolated tests. Reviewer approval is still pending.

# Phase 5F — Test Results

## 1. Testing Objective

The goal of Phase 5F testing was to verify that the Event Rankings and Coach Summary dashboards display accurate Analyzer results without duplicating calculations or unnecessarily rerunning the pipeline.

Testing also focused on session-state clearing, invalid data handling, and preserving existing functionality.

## 2. Test Results

| Test | Description | Result |
|---|---|---|
| 1 | Replace uploaded dataset and verify old dashboards disappear | PASS |
| 2 | Upload all-invalid dataset and verify Analyzer is skipped | PASS |
| 3 | Upload mixed valid and invalid records | PASS |
| 4 | Run automated Analyzer failure-handling tests | PASS — 4 tests |
| 5 | Run complete automated regression suite | PASS — 63 tests |
| 6 | Change dashboard dropdowns without rerunning pipeline | PASS |
| 7 | Remove all uploaded files and verify dashboards disappear | PASS |
| 8 | Run the same dataset twice without duplicating results | PASS |
| 9 | Recover successfully after processing an invalid dataset | PASS |
| 10 | Compare Streamlit dashboard values against Analyzer Excel reports | PASS |

### Test 1 — Dataset Replacement

I replaced the existing uploaded dataset with `correct_swim_data.xlsx`.

The previous dashboards disappeared before I ran the pipeline again. After clicking Run, the dashboards displayed only the new dataset's results.

**Result: PASS**

### Test 2 — All-Invalid Dataset

I uploaded `broken_and_edge_cases.csv`.

Results:
- Rows checked: 9
- Valid rows: 0
- Invalid rows: 9
- Validation report entries/warnings: 63

The application displayed an error explaining that analysis could not proceed. The Analyzer was skipped, and no previous dashboards remained visible.

**Result: PASS**

### Test 3 — Mixed Valid and Invalid Data

I uploaded `correct_swim_data.xlsx` and `invalid_age_decimal.xlsx` together.

The invalid age record was rejected. The Analyzer processed the valid swim and produced the expected dashboard results.

The Coach Summary displayed one swimmer, one event, and one valid swim.

**Result: PASS**

### Test 4 — Analyzer Failure Handling

I ran:

```powershell
python -m pytest tests/test_phase5e_analyzer_failure.py -q
```

Result: **4 passed in 0.29 seconds**.

These automated tests verify existing Analyzer failure-handling behavior, including skipping analysis when no valid records are available.

**Result: PASS**

### Test 5 — Full Regression Suite

I ran:

```powershell
python -m pytest -q
```

Result: **63 passed in 3.43 seconds**.

The existing automated tests continued passing after the Phase 5F dashboard changes.

**Result: PASS**

### Test 6 — Dropdown Selection Without Reprocessing

I changed the swimmer, event, and Event Rankings dropdown selections.

The dashboard values updated correctly without creating a new pipeline run folder.

**Result: PASS**

### Test 7 — Removing All Uploaded Files

I removed all uploaded files.

The application displayed "No files have been uploaded yet," and the Swimmer Performance, Event Rankings, and Coach Summary dashboards disappeared.

**Result: PASS**

### Test 8 — Running the Same Dataset Twice

I ran `phase5e_multi_swimmer_test.csv` twice without changing the uploaded file.

Both runs produced the same correct results, without duplicate swimmers or rankings. Separate run folders were created.

**Result: PASS**

### Test 9 — Recovery After Invalid Data

I first processed the all-invalid dataset and confirmed that no dashboards appeared.

I then uploaded the valid multi-swimmer dataset and ran the pipeline again.

The Analyzer completed successfully, and all dashboards displayed the correct results without retaining errors or results from the previous dataset.

**Result: PASS**

### Test 10 — Excel Report Comparison

I compared the Streamlit dashboards against the Analyzer's generated Excel files.

**Event Rankings**

| Event | Rank | Swimmer | Best Time |
|---|---|---|---|
| 100 Free | 1 | Alex_Carter | 55.8 s |
| 100 Free | 2 | Jamie_Lee | 61.2 s |
| 200 Fly | 1 | Alex_Carter | 110.2 s |
| 200 Fly | 2 | Jamie_Lee | 121.0 s |

**Coach Overview**

| Metric | Value |
|---|---|
| Unique swimmers | 2 |
| Unique events | 2 |
| Total valid swims | 7 |
| Swimmer-event pairs | 4 |

**Event Champions**

Alex_Carter ranked first in both 100 Free and 200 Fly.

**Top Improved**

- Alex_Carter, 200 Fly: 8.3 seconds improvement, approximately 7.00%.
- Jamie_Lee, 200 Fly: 4.0 seconds improvement, 3.20%.
- Both 100 Free records: zero improvement because only one swim was recorded per swimmer.

All dashboard values matched the corresponding Excel reports.

**Result: PASS**

## 3. Written Reflections

### Reflection 1 — Why did I reuse the Analyzer's ranking calculations?

The Analyzer already calculates swimmers' best times and rankings. Recalculating those values in Streamlit would duplicate logic and increase the risk of inconsistent results.

I used Streamlit to filter and display the existing reports while keeping calculations in `analyzer.py`.

### Reflection 2 — How did I prevent stale dashboard data?

I stored the reports in Streamlit session state and cleared the relevant keys whenever uploaded files changed or a new pipeline run began.

I tested this by replacing uploads, removing all files, and recovering from invalid data. In each case, previous dashboard results were cleared correctly.

### Reflection 3 — How did I organize the Coach Summary?

I divided the Coach Summary into three sections:

- Overview: four team-level metrics.
- Event Champions: the fastest swimmer in each event.
- Top Improved: swimmers' performance changes over time.

This makes the report easier to navigate than displaying all the information in one large table.

### Reflection 4 — How does the Event Rankings dashboard handle missing or empty data?

The dashboard checks that the expected columns exist before displaying rankings.

If required columns are missing, it displays an error message. If the report contains no rankings or events, it displays an informational message.

These checks are implemented, although I have not separately tested them with a deliberately modified Excel report.

### Reflection 5 — What was the most important design decision?

The most important decision was separating backend calculations from dashboard presentation.

The Analyzer generates the results, while Streamlit loads and displays them. Session state allows users to switch between swimmers and events without rerunning the pipeline.

This keeps the application responsive and makes the code easier to maintain.

## 4. Known Limitations

- Missing-column handling has not been manually tested with a deliberately corrupted report.
- Analyzer failure handling was verified through automated tests rather than a manually triggered failure in Streamlit.
- Some table column names still use internal field names.
- Improvement percentages could be formatted more clearly.
- The existing event best-times chart remains an Analyzer output and is not displayed in the dashboard because direct comparisons between different swimming events can be misleading.

## 5. Final Status

**Phase 5F testing completed.**

- 10 test scenarios completed successfully.
- 63 automated regression tests passed.
- Event Rankings verified against Excel.
- Coach Summary verified against Excel.
- Session-state clearing verified.
- Existing backend modules preserved.

Phase 5F is ready for reviewing, with the remaining limitations documented.
## Phase 5F — Final Correction: Coach Summary Error Handling

**Objective:** Ensure missing or incomplete Coach Summary worksheets produce understandable messages without crashing Streamlit.

| Test | Expected Result | Actual Result | Status |
|---|---|---|---|
| Missing Event Champions worksheet | Display an error; other sections remain available | Expected error displayed; Overview and Top Improved remained functional | PASS |
| Empty Overview worksheet | Display a warning instead of accessing a missing row | Warning displayed; Event Champions and Top Improved remained functional | PASS |
| Missing `unique_swimmers` column | Identify the missing column without crashing | Correct column identified; other sections remained functional | PASS |
| Normal valid dataset | All three Coach Summary sections display correctly | Metrics and both tables displayed correctly | PASS |
| Existing automated tests | No regressions | 63 passed in 2.80 seconds | PASS |

**Testing method:** The three error scenarios were simulated by temporarily modifying the Coach Summary data stored in Streamlit session state. The temporary test code was removed afterward.

**Implementation:** Added worksheet existence, empty-data, and required-column checks to Overview, Event Champions, and Top Improved. No Analyzer changes were required.

## Phase 5G — Reflection

### 1. How did you ensure each download belongs to the correct pipeline run?

Each processing run creates a unique output directory. Session state stores the current run directory and the report paths returned by successful pipeline stages. Before reading a report, `get_report_bytes()` verifies that its path is inside the current run directory.

### 2. Why did you download the original generated workbook instead of reconstructing it from a DataFrame?

Downloading the original workbook preserves all worksheets, columns, formatting, and data. Reconstructing reports would introduce unnecessary processing and could result in missing information.

### 3. What happens when a report file is deleted after processing?

On the next Streamlit refresh, the application detects the missing file, displays a warning, and removes its download button. Other available reports remain accessible.

### 4. How did you prevent a failed run from offering stale downloads?

Previous report paths are cleared whenever uploaded files change or a new processing run begins. Report paths are stored only after their corresponding pipeline stage succeeds. Therefore, a failed stage cannot offer reports from a previous run.

### 5. Which design decisions did you make independently?

I used AI guidance for the download architecture and implementation, while taking responsibility for testing and verifying the results. I investigated unexpected behavior during the missing-file test and verified that the application referenced the correct run directory. I also checked that repeated downloads preserved the original workbook contents without rerunning the pipeline. This helped me understand the importance of file management, session state, and reliable error handling.

### Phase 5G — Screenshot Evidence

#### 1. Download Reports

All nine download buttons are available following successful pipeline execution.

![Download Reports](screenshots/13_download_buttons.png)

#### 2. Original Excel Workbook

The downloaded Coach Summary retains all three worksheets and correct summary values.

![Downloaded Workbook](screenshots/14_downloaded_workbook.png)

#### 3. Repeated Downloads

Multiple downloads of the same report complete successfully.

![Repeated Downloads](screenshots/15_repeated_downloads.png)

#### 4. Dataset Replacement

Previous dashboards and download options are cleared when a different dataset is uploaded.

![Dataset Replacement](screenshots/16_dataset_replacement.png)

#### 5. Partial Validation

The pipeline correctly identifies one valid record and one invalid record.

![Partial Validation](screenshots/17_partial_validation.png)

#### 6. All-Invalid Dataset

Standardizer and Validator downloads remain available when analysis cannot proceed.

![All-Invalid Downloads](screenshots/18_all_invalid_downloads.png)

#### 7. Missing Report File

The missing Coach Summary workbook produces a warning while other downloads remain available.

![Missing Report](screenshots/19_missing_report.png)

#### 8. Automated Regression Testing

All 70 automated tests passed in 4.99 seconds during final verification.

![Automated Tests](screenshots/20_automated_tests.png)

**Final Status: PASS — Ready for review.**