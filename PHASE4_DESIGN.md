# Phase 4 Design – Swim Data Pipeline

## 1. Proposed Folder Structure

```text
swim_data_pipeline/
│
├── main.py
├── standardizer.py
├── validator.py
├── analyzer.py
├── configs.py
├── utils.py
├── logger_setup.py
│
├── inputs/
│   └── coach_files/
│
├── outputs/
│   ├── standardized/
│   ├── validation/
│   ├── analysis/
│   ├── charts/
│   └── logs/
│
├── tests/
│   ├── test_inputs/
│   └── expected_outputs/
│
├── PHASE4_DESIGN.md
├── README.md
├── requirements.txt
└── .gitignore
```

## 2. Pipeline Data Flow

```text
Raw Coach Files
      ↓
STANDARDIZER
      ↓
Standardized Data + Audit Data
      ↓
VALIDATOR
      ↓
 ┌──────────────┐
 ↓              ↓
Valid Rows    Invalid Rows
 ↓              ↓
 ↓         HUMAN REVIEW
 ↓              ↓
 ↓        Correct source data
 ↓         and rerun pipeline
 ↓
ANALYZER
      ↓
Reports / Rankings / Charts
```

## 3. Main Functions

### standardizer.py

Function:

```python
standardize_files(input_folder, output_folder)
```

Input:

- Folder containing raw coach CSV/Excel files
- Folder where standardized outputs will be saved

Returns:

- Whether standardization succeeded
- Path to standardized file
- Path to audit file
- Path to warning file
- Number of files/rows/warnings

### validator.py

Function:

```python
validate_file(input_file, output_folder)
```

Input:

- Audit-standardized file produced by the Standardizer
- Folder where validation outputs will be saved

The audit file is used so `source_file` and original `row_number` information can be preserved during validation.

Returns:

- Whether validation succeeded
- Path to valid-record file
- Path to invalid-record file
- Path to validation report
- Number of rows checked
- Number of valid rows
- Number of invalid rows
- Number of validation warnings

### analyzer.py

Function:

```python
analyze_results(validated_file, output_folder, chart_folder)
```

Input:

- Valid-record file produced by Validator
- Analysis output folder
- Chart output folder

Returns:

- Whether analysis succeeded
- Path to swimmer summary
- Path to event rankings
- Path to coach summary
- Paths to generated charts
- Number of swimmers analyzed
- Number of events analyzed
- Number of charts generated

## 4. Result Dictionary Format

All three major modules will return results using the same general dictionary structure:

```python
{
    "success": True,
    "message": "...",
    "files": {
        ...
    },
    "stats": {
        ...
    }
}
```

This allows `main.py` to handle results from each module consistently instead of depending mainly on printed output.

### Standardizer Result

```python
{
    "success": True,
    "message": "Standardization completed successfully",
    "files": {
        "standardized_file": "...",
        "audit_file": "...",
        "warning_file": "..."
    },
    "stats": {
        "files_processed": 10,
        "rows_processed": 150,
        "warnings": 7
    }
}
```

If standardization fails:

```python
{
    "success": False,
    "message": "Standardization failed",
    "files": {},
    "stats": {}
}
```

### Validator Result

```python
{
    "success": True,
    "message": "Validation completed successfully",
    "files": {
        "valid_file": "...",
        "invalid_file": "...",
        "validation_report": "..."
    },
    "stats": {
        "rows_checked": 150,
        "valid_rows": 140,
        "invalid_rows": 10,
        "warnings": 10
    }
}
```

If validation fails:

```python
{
    "success": False,
    "message": "Validation failed",
    "files": {},
    "stats": {}
}
```

### Analyzer Result

```python
{
    "success": True,
    "message": "Analysis completed successfully",
    "files": {
        "swimmer_summary": "...",
        "event_rankings": "...",
        "coach_summary": "...",
        "charts": [
            "...",
            "..."
        ]
    },
    "stats": {
        "swimmers_analyzed": 25,
        "events_analyzed": 8,
        "charts_generated": 6
    }
}
```

If analysis fails:

```python
{
    "success": False,
    "message": "Analysis failed",
    "files": {},
    "stats": {}
}
```

The exact numbers above are examples only. The actual dictionaries will contain values from the current pipeline run.

## 5. Failure / Stop Conditions

The pipeline will use fail-fast processing. A stage will not run unless it has reliable input from the previous stage.

### Standardizer Fails

```text
STANDARDIZER FAILS
        ↓
       STOP
        ↓
Validator does not run
Analyzer does not run
```

Possible reasons include:

- Input folder is missing
- No supported files are found
- Files cannot be read
- Required standardization output cannot be created

### Validator Fails

```text
STANDARDIZER SUCCEEDS
        ↓
VALIDATOR FAILS
        ↓
       STOP
        ↓
Analyzer does not run
```

The standardized outputs will remain available, but the Analyzer will not run because no reliable valid-record file was produced.

### Validator Succeeds but `valid_rows = 0`

```text
STANDARDIZER SUCCEEDS
        ↓
VALIDATOR SUCCEEDS
        ↓
Valid rows = 0
        ↓
       STOP
        ↓
Analyzer does not run
```

The invalid-record file and validation report will still be created so the user can review the problems.

### Analyzer Fails

```text
STANDARDIZER SUCCEEDS
        ↓
VALIDATOR SUCCEEDS
        ↓
ANALYZER FAILS
        ↓
Keep previous outputs
        ↓
Report and log analyzer failure
```

Standardizer and Validator outputs will not be deleted if the Analyzer fails.

The main rule is:

> The pipeline should never continue when the next stage does not have reliable input.

## 6. Human Review Process

Human review occurs after validation when invalid records have been identified.

```text
VALIDATOR
    ↓
 ┌───────────────┐
 ↓               ↓
Valid Rows    Invalid Rows
 ↓               ↓
Analyzer      Validation Report
                 ↓
             HUMAN REVIEW
                 ↓
        Correct original coach data
                 ↓
            Rerun pipeline
```

Invalid records are never automatically corrected or passed to the Analyzer.

The Validator may identify the problem, but it should not guess missing or incorrect information.

For example, if a swimmer's age is missing or contains an unusable value, the program can report the error but should not invent an age.

The Validator receives the Standardizer's audit file so invalid records can retain:

- `source_file`
- original `row_number`

This allows the user to locate the problem in the original coach file.

The user must:

1. Review the invalid-record file and validation report.
2. Use `source_file` and `row_number` to locate the problem in the original coach data.
3. Correct the original source data.
4. Rerun the pipeline.

Only records that pass validation are sent to the Analyzer.

## 7. `configs.py` Responsibilities

### Purpose

`configs.py` stores project-wide configuration values and constants that may be used by multiple modules.

This prevents the same paths, limits, column names, and other settings from being hardcoded in several Python files.

### Examples

`configs.py` may contain:

- Base project directory
- Input folder
- Standardized output folder
- Validation output folder
- Analysis output folder
- Chart output folder
- Log output folder
- Required columns
- Valid events
- Supported file extensions
- Minimum swimmer age
- Maximum swimmer age
- Swim-time limits
- Duplicate-identification columns
- Standard output filenames

Example structure:

```python
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

INPUT_FOLDER = BASE_DIR / "inputs" / "coach_files"

OUTPUT_FOLDER = BASE_DIR / "outputs"
STANDARDIZED_OUTPUT_FOLDER = OUTPUT_FOLDER / "standardized"
VALIDATION_OUTPUT_FOLDER = OUTPUT_FOLDER / "validation"
ANALYSIS_OUTPUT_FOLDER = OUTPUT_FOLDER / "analysis"
CHART_OUTPUT_FOLDER = OUTPUT_FOLDER / "charts"
LOG_OUTPUT_FOLDER = OUTPUT_FOLDER / "logs"
```

Project rules such as required columns and valid events can also be stored here when they are shared across modules.

## 8. `utils.py` Responsibilities

### Purpose

`utils.py` contains small reusable helper functions that are genuinely needed by multiple modules.

Possible functions include:

```python
create_required_folders()
check_file_exists()
generate_timestamp()
print_section_header()
```

Other reusable file or path helpers may also belong here if more than one module needs them.

A function should not be moved into `utils.py` just because it is small.

If a function is only related to standardization, it should remain in `standardizer.py`.

If a function is only related to validation, it should remain in `validator.py`.

If a function is only related to analysis, it should remain in `analyzer.py`.

The purpose of `utils.py` is to reduce genuinely repeated code, not to become a storage file for unrelated helper functions.

## 9. `logger_setup.py` Responsibilities

### Purpose

`logger_setup.py` configures application logging for the complete pipeline.

### Main Function

```python
setup_logger(log_folder)
```

The function will configure Python's built-in `logging` module and create a log file for the current pipeline run.

Log filenames should preferably include a timestamp.

Example:

```text
outputs/logs/pipeline_2026-08-14_152200.log
```

### Logging Should Record

- Pipeline started
- Pipeline completed
- Standardization started/completed
- Validation started/completed
- Analysis started/completed
- Files processed
- Important warnings
- Errors
- Stage failures
- Pipeline stop conditions

Application logs are different from validation or standardization warning reports.

A validation warning report explains problems with the swim data.

An application log records what the software did while it was running.

## 10. `intermediate/` Folder Decision

The `intermediate/` folder will not be used in the final project structure.

The pipeline already has clearly defined locations for data produced between stages:

```text
outputs/standardized/
outputs/validation/
outputs/analysis/
```

The audit-standardized file acts as the input to the Validator, and the valid-record file acts as the input to the Analyzer.

Because these files already have defined locations, an additional `intermediate/` folder would not currently have a clear purpose.

## 11. Output File Names

The project will use consistent and descriptive output filenames.

### Standardizer Outputs

```text
outputs/standardized/standardized_swim_data.xlsx
outputs/standardized/standardized_swim_data_audit.xlsx
outputs/standardized/standardization_warnings.xlsx
```

### Validator Outputs

```text
outputs/validation/valid_swim_data.xlsx
outputs/validation/invalid_swim_data.xlsx
outputs/validation/validation_report.xlsx
```

### Analyzer Outputs

```text
outputs/analysis/swimmer_summary.xlsx
outputs/analysis/event_rankings.xlsx
outputs/analysis/coach_summary.xlsx
```

### Charts

Charts will be stored in:

```text
outputs/charts/
```

Chart filenames will describe the swimmer, event, or analysis they represent.

### Logs

Logs will be stored in:

```text
outputs/logs/
```

Log filenames will use timestamps so previous execution logs are not overwritten.

## 12. Complete Pipeline Function Flow

The stages will pass file paths directly to one another.

The Validator will not independently search for an input file by filename.

The Standardizer will return the exact path of the audit file it created, and `main.py` will pass that path directly to the Validator.

The audit file is used because it contains the standardized data plus:

```text
source_file
row_number
```

This allows validation errors to be traced back to the original coach data.

The same direct file-passing rule applies between the Validator and Analyzer.

Conceptually:

```python
standardizer_result = standardize_files(
    INPUT_FOLDER,
    STANDARDIZED_OUTPUT_FOLDER
)

if not standardizer_result["success"]:
    stop_pipeline

validator_result = validate_file(
    standardizer_result["files"]["audit_file"],
    VALIDATION_OUTPUT_FOLDER
)

if not validator_result["success"]:
    stop_pipeline

if validator_result["stats"]["valid_rows"] == 0:
    stop_pipeline

analyzer_result = analyze_results(
    validator_result["files"]["valid_file"],
    ANALYSIS_OUTPUT_FOLDER,
    CHART_OUTPUT_FOLDER
)

if not analyzer_result["success"]:
    report_and_log_failure
```

This is conceptual design only. The exact implementation may change slightly when coding begins.

The important architecture is:

```text
Raw Coach Files
        ↓
standardize_files()
        ↓
standardizer_result["files"]["audit_file"]
        ↓
validate_file()
        ↓
validator_result["files"]["valid_file"]
        ↓
analyze_results()
        ↓
Reports / Rankings / Charts
```

Each stage explicitly passes its result to the next stage instead of requiring the next module to guess or search for its input.

The regular standardized file is still created as a clean standardized output for the user.

The audit file is specifically passed to the Validator because it contains the additional provenance information needed for human review.

## 13. Architecture Explanation

The project is divided into separate modules because each stage has a different responsibility.

### `standardizer.py`

Responsible for converting raw coach files into one consistent format.

It answers:

> Can this data be converted into the required format?

### `validator.py`

Responsible for deciding whether standardized records satisfy the project's data rules.

It answers:

> Is this standardized record acceptable and safe to use?

### `analyzer.py`

Responsible for calculating swim-performance results using only valid records.

It answers:

> What useful performance information can be calculated from the approved data?

### `main.py`

Acts as the coordinator of the complete application.

It will:

- Display the menu
- Call the correct module
- Pass output paths between stages
- Check success/failure results
- Stop the pipeline when necessary
- Display useful summaries to the user
- Coordinate logging

Separating responsibilities makes the project easier to understand, test, maintain, and modify.

Functions return information instead of relying only on `print()` because returned values can be passed to other modules, checked by `main.py`, logged, and tested.

Invalid records never reach the Analyzer because calculations based on unreliable data could produce incorrect reports and rankings.

`configs.py` stores shared settings and constants.

`utils.py` stores only reusable helpers needed by multiple modules.

Application logs record what the program did during execution, while validation and standardization warning reports describe problems found in the data.

The overall design follows this principle:

> Standardize the data, validate its reliability, analyze only valid records, and stop whenever reliable input is unavailable. 