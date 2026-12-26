# Swim Data Pipeline | Phase 5 test results

The full suite passed **71 tests** in the development environment and **71 tests** in a fresh clone using Python 3.11.4. These are two runs of the same suite. The times below are historical measurements.

- [Phase 5H integration checks](#integration-checks)
- [Clean installation](#clean-installation)
- [File handling and privacy](#file-handling-and-privacy)

## Phase 5E — Swimmer dashboard

### 1. Manual test scenarios

| Scenario | Expected behavior | Actual behavior observed | Status |
|---|---|---|---|
| Single valid record (`correct_swim_data.xlsx`) | One row passes and the Analyzer produces a dashboard and chart. | One of one passed. The Analyzer produced two charts for one swimmer and one event. Seven metrics and a single-point chart at 114.04 s | **PASS** |
| Multiple swimmers/events (`phase5e_multi_swimmer_test.csv`) | Dropdowns filter summary and chart for each swimmer/event | Alex_Carter and Jamie_Lee selections displayed correct per-event values and plots | **PASS** |
| Mixed records (`correct_swim_data.xlsx` + `invalid_age_decimal.xlsx`) | 1 valid and 1 invalid. Invalid row excluded from analysis | 2 checked, 1 valid, 1 invalid. Validation report identified `invalid_age_decimal.xlsx`, row 2, missing age. Dashboard used the valid 114.04 s record only | **PASS** |
| All-invalid (`broken_and_edge_cases.csv`) | Display report. Skip Analyzer. No stale dashboard or Python exception | 9 checked, 0 valid, 9 invalid, 63 validation-report entries. The Analyzer was skipped. No stale dashboard or Python exception appeared. | **PASS** |
| Uploaded file removed/replaced | Old dashboard clears before a new run | Old dashboard disappeared when uploads were removed or changed | **PASS** |
| Single-swim event | Show one point and explain that a trend is unavailable | Chart showed one point and the no-trend information message | **PASS** |
| Multiple dated swims | Show progress in date order. Faster times higher | Alex_Carter 200 Fly showed three points at 118.50, 114.80, 110.20 s. Jamie_Lee 200 Fly showed two points at 125.00, 121.00 s | **PASS** |
| Unique run folders | Separate executions do not overwrite one another | Two distinct UUID folders were observed under `outputs/runs/` | **PASS** |

#### Verified swimmer/event values

| Swimmer | Event | Swims | Best time | Improvement |
|---|---|------:|----------:|------------:|
| Alex_Carter | 200 Fly |     3 |  110.20 s |     +8.30 s |
| Alex_Carter | 100 Free |     1 |   55.80 s |     +0.00 s |
| Jamie_Lee | 200 Fly |     2 |  121.00 s |     +4.00 s |
| Jamie_Lee | 100 Free |     1 |   61.20 s |     +0.00 s |

### 2. Isolated Analyzer failure-handling tests

I ran the four isolated tests in their own module.

```powershell
python -m pytest tests/test_phase5e_analyzer_failure.py -v
```

| Test | Expected behavior | Actual behavior | Status |
|---|---|---|---|
| `test_analyzer_failure_shows_error_without_dashboard_results` | Simulated Analyzer failure displays an error and does not save dashboard state | Passed | **PASS** |
| `test_all_invalid_records_skip_analyzer` | Zero valid rows prevents Analyzer call | Passed | **PASS** |
| `test_validator_failure_skips_analyzer` | Failed validation prevents Analyzer call | Passed | **PASS** |
| `test_analyzer_success_check_is_guarded_and_not_duplicated` | Analyzer success check occurs once, inside the valid-row guard | Passed | **PASS** |

**Result:** 4 passed in 0.18 seconds.

These tests isolate the Analyzer-handling block from `app.py` with
simulated backend results. They **do not** constitute a full Streamlit
browser-level failure test.

### 3. Complete automated regression suite

```powershell
python -m pytest
```

| Test group | Result |
|---|---|
| Existing Standardizer and Validator tests | 59 passed |
| New Phase 5E Analyzer-handling tests | 4 passed |
| **Total** | **63 passed in 2.08 seconds** |

No failures were reported in the 5E run.

### 4. Issues found and corrected during Phase 5E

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

### Related examples

The later [swimmer progress view](screenshots/readme_progress.png) and [all-invalid run](screenshots/25a_all_invalid_validation.png) illustrate these cases. The isolated tests above specifically cover the Analyzer error path.

## Phase 5F — Event rankings and Coach Summary

### 1. Testing Objective

The goal of Phase 5F testing was to verify that the Event Rankings and Coach Summary dashboards display accurate Analyzer results without duplicating calculations or unnecessarily rerunning the pipeline.

Testing also focused on session-state clearing, invalid data handling, and preserving existing functionality.

### 2. Test Results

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

#### Test 1 — Dataset Replacement

I replaced the existing uploaded dataset with `correct_swim_data.xlsx`.

The previous dashboards disappeared before I ran the pipeline again. After clicking Run, the dashboards displayed only the new dataset's results.

**Result: PASS**

#### Test 2 — All-Invalid Dataset

I uploaded `broken_and_edge_cases.csv`.

Results:

- Rows checked: 9
- Valid rows: 0
- Invalid rows: 9
- Validation report entries/warnings: 63

The application displayed an error explaining that analysis could not proceed. The Analyzer was skipped, and no previous dashboards remained visible.

**Result: PASS**

#### Test 3 — Mixed Valid and Invalid Data

I uploaded `correct_swim_data.xlsx` and `invalid_age_decimal.xlsx` together.

The invalid age record was rejected. The Analyzer processed the valid swim and produced the expected dashboard results.

The Coach Summary displayed one swimmer, one event, and one valid swim.

**Result: PASS**

#### Test 4 — Analyzer Failure Handling

```powershell
python -m pytest tests/test_phase5e_analyzer_failure.py -q
```

Result: **4 passed in 0.29 seconds**.

These automated tests verify existing Analyzer failure-handling behavior, including skipping analysis when no valid records are available.

**Result: PASS**

#### Test 5 — Full Regression Suite

```powershell
python -m pytest -q
```

Result: **63 passed in 3.43 seconds**.

The existing automated tests continued passing after the Phase 5F dashboard changes.

**Result: PASS**

#### Test 6 — Dropdown Selection Without Reprocessing

I changed the swimmer, event, and Event Rankings dropdown selections.

The dashboard values updated correctly without creating a new pipeline run folder.

**Result: PASS**

#### Test 7 — Removing All Uploaded Files

I removed all uploaded files.

The application displayed "No files have been uploaded yet," and the Swimmer Performance, Event Rankings, and Coach Summary dashboards disappeared.

**Result: PASS**

#### Test 8 — Running the Same Dataset Twice

I ran `phase5e_multi_swimmer_test.csv` twice without changing the uploaded file.

Both runs produced the same correct results, without duplicate swimmers or rankings. Separate run folders were created.

**Result: PASS**

#### Test 9 — Recovery After Invalid Data

I first processed the all-invalid dataset and confirmed that no dashboards appeared.

I then uploaded the valid multi-swimmer dataset and ran the pipeline again.

The Analyzer completed successfully, and all dashboards displayed the correct results without retaining errors or results from the previous dataset.

**Result: PASS**

#### Test 10 — Excel Report Comparison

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

### 3. Written Reflections

#### Reflection 1 — Why did I reuse the Analyzer's ranking calculations?

The Analyzer already calculates swimmers' best times and rankings. Recalculating those values in Streamlit would duplicate logic and increase the risk of inconsistent results.

I used Streamlit to filter and display the existing reports while keeping calculations in `analyzer.py`.

#### Reflection 2 — How did I prevent stale dashboard data?

I stored the reports in Streamlit session state and cleared the relevant keys whenever uploaded files changed or a new pipeline run began.

I tested this by replacing uploads, removing all files, and recovering from invalid data. In each case, previous dashboard results were cleared correctly.

#### Reflection 3 — How did I organize the Coach Summary?

I divided the Coach Summary into three sections:

- Overview: four team-level metrics.
- Event Champions: the fastest swimmer in each event.
- Top Improved: swimmers' performance changes over time.

This makes the report easier to navigate than displaying all the information in one large table.

#### Reflection 4 — How does the Event Rankings dashboard handle missing or empty data?

The dashboard checks that the expected columns exist before displaying rankings.

If required columns are missing, it displays an error message. If the report contains no rankings or events, it displays an informational message.

These checks are implemented, although I have not separately tested them with a deliberately modified Excel report.

#### Reflection 5 — What was the most important design decision?

The most important decision was separating backend calculations from dashboard presentation.

The Analyzer generates the results, while Streamlit loads and displays them. Session state allows users to switch between swimmers and events without rerunning the pipeline.

This keeps the application responsive and makes the code easier to maintain.

### 4. Known Limitations

- I did not remove columns from the Event Rankings workbook. The Coach Summary checks below used simulated changes in session state.
- In 5F, I checked Analyzer failure with isolated tests. In 5H, I also simulated a missing input file in the app.
- Some table column names still use internal field names.
- Improvement percentages could be formatted more clearly.
- The existing event best-times chart remains an Analyzer output and is not displayed in the dashboard because direct comparisons between different swimming events can be misleading.

### 5. Final Status

**Phase 5F testing completed.**

- Eight manual scenarios and two automated test runs passed.
- 63 automated regression tests passed.
- Event Rankings verified against Excel.
- Coach Summary verified against Excel.
- Session-state clearing verified.
- Existing backend modules preserved.

### Phase 5F correction — Coach Summary error handling

**Objective:** Ensure missing or incomplete Coach Summary worksheets produce understandable messages without crashing Streamlit.

| Test | Expected Result | Actual Result | Status |
|---|---|---|---|
| Missing Event Champions worksheet | Display an error. Other sections remain available | Expected error displayed. Overview and Top Improved remained functional | PASS |
| Empty Overview worksheet | Display a warning instead of accessing a missing row | Warning displayed. Event Champions and Top Improved remained functional | PASS |
| Missing `unique_swimmers` column | Identify the missing column without crashing | Correct column identified. Other sections remained functional | PASS |
| Normal valid dataset | All three Coach Summary sections display correctly | Metrics and both tables displayed correctly | PASS |
| Existing automated tests | No regressions | 63 passed in 2.80 seconds | PASS |

**Testing method:** The three error scenarios were simulated by temporarily modifying the Coach Summary data stored in Streamlit session state. The temporary test code was removed afterward.

**Implementation:** Added worksheet existence, empty-data, and required-column checks to Overview, Event Champions, and Top Improved. No Analyzer changes were required.

## Phase 5G — Downloadable reports

### 1. How did you ensure each download belongs to the correct pipeline run?

Two runs can both produce `coach_summary.xlsx`. I save the paths each stage returns in session state. Before reading a file, `get_report_bytes()` checks that its resolved path is inside the current run folder.

### 2. Why did you download the original generated workbook instead of reconstructing it from a DataFrame?

The Coach Summary has three sheets. Exporting the Overview table alone would leave out Event Champions and Top Improved. Sending the original workbook bytes keeps all three sheets and their formatting.

### 3. What happens when a report file is deleted after processing?

I thought this test had failed when I deleted `coach_summary.xlsx` and could still see the button. Switching from Alex to Jamie made Streamlit rerun the page. The app checked the file again, replaced the button with a warning and left the other downloads available.

### 4. How did you prevent a failed run from offering stale downloads?

I clear the saved paths when the uploads change and when a new run starts. Each stage adds its reports only after it succeeds. If analysis fails, the earlier stages still have their own reports for that run.

### 5. Which design decisions did you make independently?

I grouped the downloads by stage in the same order as the results on the page. When testing an edge case where every row failed validation, the pipeline still generated six workbooks—grouping them by stage made it easy to go straight to the Validator Reports to inspect the rejected rows and failure reasons.

I used AI to help implement the run-scoped download tracking and polish the documentation, then reviewed the implementation, verified the behavior in Streamlit, and inspected the downloaded workbooks in Excel.


### Download checks

| Check | Recorded result | Evidence |
|---|---|---|
| Successful run | All nine Excel buttons appeared in three groups. | [Download options](screenshots/13_download_buttons.png) |
| Workbook contents | The downloaded Coach Summary kept its Overview, Event Champions, and Top Improved sheets. | Manual workbook check |
| Repeated downloads | Two copies of the same Event Rankings file appeared in Downloads. | [Two copies](screenshots/15_repeated_downloads.png) |
| Dataset replacement | Selecting a different dataset cleared the previous dashboards and download options before processing. | [Replacement selected](screenshots/16_dataset_replacement.png) |
| Partial validation | One of two rows passed. | [Counts](screenshots/17_partial_validation.png) |
| All-invalid input | The three Standardizer and three Validator downloads remained. | [Earlier reports](screenshots/18_all_invalid_downloads.png) |
| Missing report | A warning replaced the Coach Summary button on rerun. Other downloads remained. | [Missing workbook](screenshots/19_missing_report.png) |
| Full regression suite | 70 passed in 4.99 s. | Recorded test result |

## Phase 5H — Final integration and reproducibility

### Integration checks

I ran the backend integration test on its own with the following command.

```powershell
python -m pytest tests/test_phase5h_integration.py::test_complete_pipeline -v
```

**One test passed in 5.60 s.** Its CSV and XLSX fixtures produced four valid records and one invalid record. The test checked the expected statistics and report bytes. The sample in the README uses different files.

Each link below opens a screenshot from the corresponding check. Some early integration runs still show the 5G title. The application title was updated during 5H.

| Scenario | Expected behavior | Recorded result and evidence | Status |
|---|---|---|---|
| Single valid file | Analyze the one valid swim. | [One valid swim, no invalid rows, analysis successful](screenshots/22_single_file.webp) | Pass |
| Multiple CSV and Excel files | Combine all eight valid swims. | [Eight checked, eight valid, analysis successful](screenshots/23_multiple_files.webp) | Pass |
| Mixed records | Exclude the bad age and keep the valid swim. | [One of two rows passed](screenshots/24a_mixed_validation.webp). The [validation report](screenshots/24b_mixed_report.webp) points to row 2 of `invalid_age_decimal.xlsx`. | Pass |
| All-invalid CSV | Skip analysis and keep earlier reports. | [All nine rows failed](screenshots/25a_all_invalid_validation.png). [Six downloads remained](screenshots/25b_all_invalid_downloads.png). | Pass |
| Empty and malformed files | Stop before standardization if neither file is readable. | [Both uploads were rejected](screenshots/26_empty_malformed_files.png). | Pass |
| Partial staging | Keep the readable file. | [One staged, two failed](screenshots/27a_partial_staging.webp). [The one remaining row passed](screenshots/27b_partial_validation.webp). | Pass |
| Duplicate records | Exclude the duplicate from analysis. | [Three checked, two valid, one invalid](screenshots/28b_duplicate_validation.png). [Reports remained available](screenshots/28c_duplicate_downloads.png). | Pass |
| Standardizer failure | Stop before validation. | [Missing headers left no usable coach data](screenshots/29a_standardizer_failure.webp). | Pass |
| Validator failure | Stop before analysis. | [A simulated missing audit file left only Standardizer reports](screenshots/29b_validator_failure.webp). | Pass |
| Analyzer failure | Keep reports from earlier stages. | [A simulated missing valid-record file left six earlier reports](screenshots/29c_analyzer_failure.webp). | Pass |
| Repeated execution and isolation | Separate runs should preserve the same summary without overwriting each other. | [Two run folders](screenshots/30a_run_isolation.png) and [the expected 2 swimmers, 2 events, 7 swims and 4 pairs](screenshots/30b_repeated_execution.png). | Pass |
| Dataset replacement | Clear old results before Run and offer only the replacement reports afterward. | I first checked downloads for [one swimmer](screenshots/31a_single_dataset_report.png) and [two swimmers](screenshots/31b_multi_dataset_report.png). When I switched back to `correct_swim_data.xlsx`, the [old dashboards and downloads were gone before I clicked Run](screenshots/45_dataset_replacement_before_run.png). The [new Coach Summary](screenshots/46_dataset_replacement_after_run.png) showed 1 swimmer, 1 event, 1 valid swim and 1 swimmer-event pair. | Pass |
| Dashboard selections and downloads | Keep downloads available and verify the workbook after changing a selection. | I [changed the swimmer and event](screenshots/32a_dashboard_interactions.png) and [downloaded the Coach Summary](screenshots/32b_download_after_interactions.png) without running the pipeline again. The [Overview worksheet](screenshots/44_download_after_interactions.png) still showed the full team totals of 2 swimmers, 2 events, 7 valid swims and 4 swimmer-event pairs. | Pass |
| Missing workbook | Warn about the missing report on rerun. | [Coach Summary warning with other downloads available](screenshots/33_missing_report.png). | Pass |
| All-invalid Excel file | Skip analysis when no rows pass. | [One rejected row](screenshots/34a_invalid_xlsx.webp) and [only the earlier reports](screenshots/34b_invalid_xlsx_downloads.webp). | Pass |
| Dashboard workbook fails to load | Report the loading error without crashing. | [Analysis succeeded and the app reported the Coach Summary loading error](screenshots/36_report_loading_failure.png). The temporary test change was removed. | Pass |
| Unused imports and local variables | No findings from Ruff F401 and F841. | `python -m ruff check . --select F401,F841` passed. | Pass |
| Full suite | All 70 previous tests and the new integration test pass. | All 71 tests passed [after integration](screenshots/35_final_integration_tests.png) and [on the final run](screenshots/47_final_test_suite.png). | Pass |

### Development environment

I ran `python -m pytest -q` from the folder containing `app.py`.

The first run with the new integration test took 6.49 seconds.

![Full suite with the integration test](screenshots/35_final_integration_tests.png)

After checking the downloads and replacing the dataset in Streamlit, I ran the suite again. All 71 tests passed in 6.48 seconds.

![Final test run with the local path redacted](screenshots/47_final_test_suite.png)

### Clean installation

#### Test environment

- Operating system: Windows
- Python version: 3.11.4
- Fresh GitHub repository clone
- Isolated Python virtual environment
- Dependencies installed exclusively from `requirements.txt`

#### Test results

| Test | Result |
|---|---|
| Fresh repository clone | PASS |
| Virtual environment creation | PASS |
| Python executable isolation | PASS |
| Dependency installation | PASS |
| Dependency conflict check | PASS |
| Automated regression tests | 71 passed in 26.46 seconds |
| Streamlit application launch | PASS |
| Sample dataset processing | PASS |
| Interactive dashboards | PASS |
| Report downloads | PASS |
| Downloaded workbook verification | PASS |

#### Sample dataset results

Dataset: `phase5e_multi_swimmer_test.csv`

- Files processed: 1
- Valid records: 7
- Invalid records: 0
- Unique swimmers: 2
- Unique events: 2
- Swimmer-event pairs: 4
- Charts generated: 2

#### Environment notes

PowerShell blocked the virtual environment activation script. The virtual environment's Python executable was used directly without modifying Windows security settings.

No additional dependencies were required.

#### Screenshot evidence

![Dependency Installation](screenshots/39_clean_dependency_installation.png)

![Automated Tests](screenshots/40_clean_environment_tests.png)

The two screenshots above document dependency installation and the test run. The browser steps and workbook inspection are recorded as manual checks.

### File handling and privacy

#### Repository privacy

- Confirmed that all input datasets contain fictional information.
- Inspected tracked filenames and available Git history.
- Scanned current and historical tracked text files for potential credentials and personal paths.
- No actual credentials were identified by the keyword scans.
- I checked 21 screenshots during the initial privacy review and blacked out local paths in three terminal images. I also redacted the PowerShell path in the final test screenshot.
- Verified that Git excludes generated outputs, virtual environments, credentials, Streamlit secrets, and Python caches.

#### File handling checks

| Test | Result |
|---|---|
| Temporary upload cleanup during normal execution | PASS |
| Unique run-directory implementation | PASS |
| Report path restrictions | PASS |
| Unsupported report extension rejection | PASS |
| Missing report handling | PASS |
| Empty report handling | PASS |
| Unavailable report path handling | PASS |
| Unreadable report handling | PASS |
| Git exclusion rules | PASS |

I ran `python -m pytest tests/test_phase5g_downloads.py -v`. All seven report retrieval tests passed in 3.05 seconds. They cover a readable file, a missing file, an empty file, a file outside the run folder, an unsupported extension, an unavailable path, and an unreadable file. These seven tests are part of the 71-test suite.

I also checked temporary staging, the UUID run folder, and Git exclusions separately.

![Report Security Tests](screenshots/43_report_security_tests.png)

#### Limits of these checks

- Generated reports and charts remain on disk until manually deleted.
- Authentication and user accounts are not implemented.
- Run isolation does not constitute a complete cross-user security boundary.
- Report retrieval checks file extensions but does not independently validate workbook contents.
- Temporary file cleanup was verified during normal execution, not every possible failure condition.
- Keyword scans cannot guarantee the absence of all sensitive information.
- The application has not undergone a comprehensive production security audit.

The application is intended for demonstration using synthetic data. Sensitive swimmer information should not be submitted to an unsecured public deployment.
