# Swim Data Pipeline

Coaches often get meet results in several spreadsheets. One file might list a swim as `200 Butterfly` in `1:54.04`. Another might record it as `200 Fly` in `114.04` seconds. The Swim Data Pipeline puts those records into the same format, flags rows that need correction, and uses the valid swims to show progress and event rankings.

Upload CSV or Excel files through Streamlit, inspect rejected records by source file and row, and download the original Excel reports. To try it locally, follow the [installation steps](#installation) and run the [synthetic example](#example-dataset).

## Application Interface

### File Upload

Choose one or more CSV and Excel files, then click **Run Standardizer, Validator, and Analyzer**. The example below uses two synthetic files.

![Application Upload Interface](screenshots/readme_upload.png)

### Data Validation

The application displays validation statistics, valid and invalid records, and explanations for rejected records.

A coach can correct a rejected swim in the original spreadsheet and upload it again. Only valid records reach the Analyzer.

![Validation Results](screenshots/readme_validation.png)

### Swimmer Performance Dashboard

Users can select individual swimmers and events to explore performance statistics and historical trends.

Available metrics include:

- First and latest recorded times
- Best and worst times
- Average time
- Total recorded swims
- Performance improvement

The progress chart uses an inverted vertical axis so that faster performances appear higher on the chart.

![Swimmer Performance Dashboard](screenshots/readme_progress.png)

### Event Rankings and Coach Summary

The application generates event-specific rankings, identifies event champions, and summarizes swimmer improvement.

![Event Rankings and Coach Summary](screenshots/readme_coach_summary.png)

### Downloadable Reports

Users can download nine Excel reports generated across the standardization, validation, and analysis stages of a successful run.

![Downloadable Reports](screenshots/readme_downloads.png)

## System Architecture

The project separates the user interface from the data processing backend.

```mermaid
flowchart TD
    A[CSV and Excel Files] --> B[Streamlit Interface]
    B --> C[Temporary File Staging]
    C --> D[Standardizer]
    D --> E[Audit workbook with source file and row]
    E --> F[Validator]
    F --> G[Valid Records]
    F --> H[Invalid Records]
    H --> I[Human Review and Correction]
    I --> A
    G -->|At least one valid row| J[Analyzer]
    J --> K[Performance Reports and Charts]
    K --> L[Interactive Dashboards]
    G -->|Dated swims| L
    D --> M[Downloadable Reports]
    F --> M
    J --> M
```

Each processing stage has a distinct responsibility and returns structured results to the application.

The Streamlit interface manages file uploads, pipeline execution, session state, dashboard interactions, and report downloads.

The backend modules can also be accessed through the original command-line interface.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application and processing logic |
| Pandas | Data manipulation and spreadsheet processing |
| Streamlit | Interactive web application |
| Matplotlib | Performance visualization |
| OpenPyXL | Excel workbook processing |
| pytest | Automated testing |
| Git and GitHub | Version control |

Testing used Python 3.11.4 on Windows.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/ShaunakR32/swim_data_pipeline.git
cd swim_data_pipeline
```

Repository access is required if the repository is private.

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Verify dependencies

```bash
python -m pip check
```

If Windows PowerShell blocks virtual environment activation, the environment can be used directly without changing system security settings:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Running the Application

### Streamlit Interface

From the project root, run:

```bash
python -m streamlit run app.py
```

If using the virtual environment directly on Windows:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local application URL displayed in the terminal.

### Application Workflow

1. Upload one or more CSV or Excel files.
2. Review the selected files.
3. Run the complete pipeline.
4. Inspect standardization warnings and validation results.
5. Explore swimmer performance and event rankings.
6. Download the generated Excel reports.
7. Correct rejected records in the original source files and reprocess them when necessary.

### Command-Line Interface

The original command-line interface remains available:

```bash
python main.py
```

For command-line processing, place coach files inside:

```text
inputs/coach_files/
```

The command-line interface supports individual processing stages and complete pipeline execution.

## Input Data

Supported file formats:

- `.csv`
- `.xlsx`

The standard data schema contains the following fields:

| Column | Description |
|---|---|
| swimmer_name | Swimmer identifier or name |
| age | Swimmer age |
| team | Team identifier or name |
| event | Swimming event |
| meet_date | Date of recorded performance |
| time_seconds | Swim time in seconds |
| coach_name | Coach identifier or name |

Supported alternate column names are mapped to the standard schema during processing.

### Example Input

The following fictional records illustrate the standardized input structure:

```csv
swimmer_name,age,team,event,meet_date,time_seconds,coach_name
Demo_Swimmer_A,19,Demo_Team,200 Fly,2026-06-01,118.5,Demo_Coach
Demo_Swimmer_A,19,Demo_Team,200 Fly,2026-07-01,114.8,Demo_Coach
Demo_Swimmer_A,19,Demo_Team,200 Fly,2026-08-01,110.2,Demo_Coach
Demo_Swimmer_B,18,Demo_Team,200 Fly,2026-06-01,125.0,Demo_Coach
```

### Example Dataset

Choose [inputs/phase5e_multi_swimmer_test.csv](inputs/phase5e_multi_swimmer_test.csv) in Streamlit, then click **Run Standardizer, Validator, and Analyzer**. This file contains seven fictional swims.

Expected results when processing this dataset independently:

| Metric | Expected Result |
|---|---:|
| Files processed | 1 |
| Records processed | 7 |
| Valid records | 7 |
| Invalid records | 0 |
| Unique swimmers | 2 |
| Unique events | 2 |
| Swimmer-event pairs | 4 |

Select **Alex_Carter** and **200 Fly**. The three times are 118.50, 114.80, and 110.20 seconds. The dashboard shows **8.30 seconds** of improvement from the first swim to the latest.

To test validation, upload that same CSV together with [inputs/invalid_age_decimal.xlsx](inputs/invalid_age_decimal.xlsx). The pipeline checks **8 records**, accepts **7**, and rejects **1**. The warning workbook shows the original age of `19.5` on row 2. The Standardizer leaves the age blank, so the validation report flags a missing age. Both messages refer to the same swim.

## Processing Stages

### Standardization

The Standardizer:

- Reads supported CSV and Excel files.
- Maps alternate column names to a common schema.
- Cleans text fields.
- Converts valid ages into whole numbers.
- Converts supported swim-time formats into seconds.
- Normalizes supported date and event formats.
- Records standardization warnings.
- Preserves source filenames and original row numbers in an audit file.

Values that cannot be reliably converted are not replaced with guessed values.

### Validation

The Validator checks:

- Required fields
- Swimmer ages
- Supported swim events
- Meet dates
- Swim-time limits
- Duplicate records

Records are separated into valid and invalid datasets.

The validation report explains rejected records and provides source information to support manual correction.

### Analysis

Only valid records are passed to the Analyzer.

The Analyzer generates:

- Swimmer performance summaries
- Event-specific rankings
- Coach summary workbooks
- Swimmer progress charts
- Best-times-by-event charts

Performance calculations include first, latest, best, worst, and average times, swim counts, improvement to best, improvement to latest, and improvement percentage.

Improvement percentage measures the reduction from the first recorded time to the best recorded time relative to the first recorded time.

The dashboard shows improvement in seconds from the first swim to the latest. That value can differ from the improvement to the best swim if the swimmer slowed down at the most recent meet.

The Analyzer ranks each swimmer's best time within an event. Tied times share a rank, and the next distinct time takes the next rank (1, 1, 2).

## Project Structure

| Location | Contents |
|---|---|
| Project root | Python modules, `requirements.txt`, README, design notes, and test results |
| `inputs/` | Synthetic examples for the web app |
| `inputs/coach_files/` | Input folder for the command-line workflow. Create it if absent. |
| `outputs/runs/` | Streamlit results, grouped by run and created during processing |
| `screenshots/` | Images linked from this README and the test results |
| `tests/` | Automated tests, including the backend integration test |

## Module Responsibilities

| Module | Responsibility |
|---|---|
| `app.py` | Streamlit interface, upload staging, pipeline execution, session state, dashboards, and downloads |
| `main.py` | Command-line interface and backend pipeline coordination |
| `configs.py` | Shared configuration, paths, validation limits, supported formats, and output filenames |
| `standardizer.py` | Input normalization, schema conversion, warnings, and audit records |
| `validator.py` | Data-quality checks, duplicate detection, and record separation |
| `analyzer.py` | Performance calculations, rankings, reports, and chart generation |
| `report_utils.py` | Report path validation and safe retrieval of downloadable report bytes |
| `utils.py` | Shared filesystem and application helper functions |
| `logger_setup.py` | Timestamped logging for command-line pipeline execution |

## Generated Reports

### Standardization Reports

| File | Purpose |
|---|---|
| `standardized_swim_data.xlsx` | Standardized input records |
| `standardized_swim_data_audit.xlsx` | Records with source provenance |
| `standardization_warnings.xlsx` | Data conversion and standardization warnings |

### Validation Reports

| File | Purpose |
|---|---|
| `valid_swim_data.xlsx` | Records that passed validation |
| `invalid_swim_data.xlsx` | Rejected records |
| `validation_report.xlsx` | Explanations and source information for validation failures |

### Analysis Reports

| File | Purpose |
|---|---|
| `swimmer_summary.xlsx` | Individual swimmer and event statistics |
| `event_rankings.xlsx` | Event-specific performance rankings |
| `coach_summary.xlsx` | Overall statistics, event champions, and improvement rankings |

The Coach Summary workbook contains three worksheets:

- Overview
- Event Champions
- Top Improved

The Analyzer also generates PNG performance charts.

## Output Management

Each Streamlit run uses a fresh `outputs/runs/<run_id>/` folder. The stages write to `standardized/`, `validation/`, `analysis/`, and `charts/` inside it. A second run can write another `coach_summary.xlsx` without overwriting the first one.

The command-line interface uses its configured standard output directories and timestamped log files.

Generated reports are excluded from version control.

## Pipeline Failure Handling

The application uses fail-fast behavior to prevent unreliable data from reaching downstream processing stages.

| Condition | Application Behavior |
|---|---|
| Individual upload cannot be staged | Reports the failure and continues with successfully staged files |
| All uploads fail staging | Stops processing |
| Standardizer fails | Validator and Analyzer do not run |
| Validator fails | Analyzer does not run |
| No valid records remain | Analyzer is skipped |
| Analyzer fails | Completed standardization and validation reports remain available |
| Report file is removed or cannot be read | On the next rerun, Streamlit shows a warning for that download and keeps working downloads available |

Invalid records require human review and correction before being processed again.

## Engineering Design Decisions

### Separation of Responsibilities

Standardization, validation, and analysis are implemented as independent modules.

This reduces coupling between processing stages and allows backend logic to be tested independently of the Streamlit interface.

### Structured Stage Results

Processing stages return structured dictionaries rather than relying exclusively on printed output.

A general result structure is:

```python
{
    "success": True,
    "message": "...",
    "files": {
        # Generated output paths
    },
    "stats": {
        # Processing statistics
    }
}
```

This allows the application to evaluate stage success, pass output paths directly between modules, and display meaningful processing results.

### Data Provenance

The Validator reads the audit workbook, which keeps `source_file` and `row_number`. If two uploads have the same name, the staging step gives the second file a suffix such as `_2`. The audit file uses that staged name. The **Prepared files** list shows which upload it came from.

### Run Isolation

Unique output directories separate generated files between Streamlit processing runs.

Report retrieval checks that requested files belong to the current run directory before making them available for download.

### Session State Management

Streamlit session state preserves processing results during dashboard interactions.

Changing a swimmer or event selection does not require the entire backend pipeline to execute again.

Replacing the uploaded dataset clears previous processing results to reduce the risk of displaying stale data.

### Human Review

The application distinguishes data normalization from data correction.

Recognizable formatting differences can be standardized automatically, but ambiguous or invalid values require manual review rather than guessed corrections.

## Automated Testing

Run the automated test suite from the project root:

```bash
python -m pytest -q
```

On Windows, the virtual environment can also be used directly:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

The test suite covers:

- CSV and Excel processing
- Alternate column names
- Missing and invalid values
- Event-name normalization
- Duplicate detection
- Pipeline failure handling
- Performance calculations
- Event rankings
- Coach summary generation
- Report retrieval and path restrictions
- End-to-end backend integration

A comprehensive integration test processes synthetic CSV and Excel files through the complete backend and verifies expected validation results, performance calculations, rankings, and report outputs.

### Recorded Phase 5H results

| Test Environment | Result |
|---|---|
| Original development environment | 71 passed |
| Fresh repository clone and isolated environment | 71 passed |
| Dependency conflict check | Passed |
| Streamlit execution from fresh installation | Passed |
| Sample dataset processing | Passed |
| Report download verification | Passed |

The fresh-environment test suite completed in 26.46 seconds using Python 3.11.4.

The clean installation used a fresh clone and only the packages listed in `requirements.txt`. The [integration checks](PHASE5_TEST_RESULTS.md#integration-checks) include the automated test results and screenshots from manual checks in Streamlit and Excel.

Detailed testing and design documentation:

- [Phase 4 Test Results](TEST_RESULTS.md)
- [Phase 4 Design](PHASE4_DESIGN.md)
- [Phase 5 Design](PHASE5_DESIGN.md)
- [Phase 5 Development Notes](PHASE5_NOTES.md)
- [Phase 5 Test Results](PHASE5_TEST_RESULTS.md)

## Data Privacy and File Handling

The app removes the staged copies when the temporary directory closes. The original files stay on the coach's computer. Generated workbooks and charts remain on disk until someone deletes them, even after a session ends.

Streamlit offers the workbooks returned by successful stages of the current run. The download helper checks that the resolved path stays within that run, the file has an `.xlsx` extension, and the file is readable and nonempty. It does not validate the structure of an Excel workbook.

The example data and screenshots use fictional swimmers. Anyone with filesystem access to the output folders may be able to read other runs. The app has no user accounts or per-user permissions. Use synthetic data for demonstrations. A shared deployment would need access controls, protected storage and a retention policy.

## Known Limitations

- Input support is limited to CSV and XLSX files.
- Swimmers are identified by name rather than a globally unique athlete identifier.
- Identical swimmer names may cause records belonging to different individuals to be grouped together.
- Pool course lengths are not independently distinguished in performance comparisons.
- Validation rules use configured age ranges, event names, and swim-time limits.
- Dependencies are not pinned to exact versions, so future package updates may affect compatibility.
- The application has not been benchmarked for large-scale production workloads.
