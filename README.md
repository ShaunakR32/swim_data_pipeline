# Swim Data Pipeline

A Python-based data processing and analysis system for standardizing, validating, and analyzing swim performance data submitted by coaches.

The project is designed as a multi-stage pipeline so that raw coach data is cleaned and checked before it reaches the analysis stage.

---

## Overview

Coaches may submit swim data using different CSV or Excel formats. The Swim Data Pipeline converts those files into a consistent structure, validates the records, separates valid and invalid data, and generates performance reports and charts.

The pipeline follows this flow:

```text
Raw Coach Files
       ↓
STANDARDIZER
       ↓
Standardized Data + Audit File
       ↓
VALIDATOR
       ↓
 ┌───────────────┐
 ↓               ↓
Valid Records   Invalid Records
 ↓               ↓
ANALYZER        Human Review
 ↓
Reports + Charts
```

Invalid records are never automatically corrected and sent to the Analyzer. They must be reviewed, corrected in the original coach data, and processed through the pipeline again.

---

## Main Features

### Data Standardization

The Standardizer:

- Reads `.csv` and `.xlsx` coach files
- Maps supported alternate column names to a standard schema
- Cleans text fields
- Converts ages to whole numbers
- Converts swim times to seconds
- Converts dates to a consistent format
- Normalizes supported event-name variations
- Preserves source file and original row information in an audit file
- Records standardization warnings

### Data Validation

The Validator checks:

- Required fields
- Swimmer age
- Swim event
- Meet date
- Swim time
- Duplicate records

Records are separated into valid and invalid datasets.

A validation report explains why invalid records were rejected and preserves information that can be used to trace them back to their original source.

### Swim Performance Analysis

Only valid records are passed to the Analyzer.

The Analyzer produces:

- Swimmer performance summaries
- Event rankings
- Coach summary workbook
- Swimmer progress chart
- Best-times-by-event chart

Analysis includes statistics such as:

- First time
- Latest time
- Best time
- Average time
- Number of swims
- Improvement to best
- Improvement to latest
- Improvement percentage
- Event rankings

### Logging

The application creates timestamped log files containing information such as:

- Pipeline start and completion
- Stage start and completion
- Files and rows processed
- Important warnings
- Errors
- Pipeline failures

---

## Project Structure

```text
swim_data_pipeline/
│
├── main.py
├── configs.py
├── standardizer.py
├── validator.py
├── analyzer.py
├── utils.py
├── logger_setup.py
│
├── PHASE4_DESIGN.md
├── TEST_RESULTS.md
├── README.md
├── requirements.txt
├── .gitignore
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
└── tests/
    ├── test_inputs/
    └── expected_outputs/
```

---

## Module Responsibilities

### `main.py`

Controls the application and connects the complete pipeline.

It:

- Displays the application menu
- Starts individual pipeline stages
- Passes output paths directly between stages
- Enforces pipeline stop conditions
- Displays results
- Records application activity through the logger

### `configs.py`

Stores project-wide configuration and constants, including:

- Project directories
- Input and output folders
- Required columns
- Valid swim events
- Supported file extensions
- Age limits
- Swim-time limits
- Duplicate detection fields
- Standard output filenames

### `standardizer.py`

Reads raw coach files and converts them into the standard project schema.

It creates:

```text
standardized_swim_data.xlsx
standardized_swim_data_audit.xlsx
standardization_warnings.xlsx
```

### `validator.py`

Validates standardized records and separates valid and invalid data.

It creates:

```text
valid_swim_data.xlsx
invalid_swim_data.xlsx
validation_report.xlsx
```

### `analyzer.py`

Analyzes validated swim records.

It creates:

```text
swimmer_summary.xlsx
event_rankings.xlsx
coach_summary.xlsx
swimmer_progress_chart.png
event_best_times_chart.png
```

### `utils.py`

Contains small reusable helper functions used by multiple modules.

Examples include:

- Creating required folders
- Checking whether a file exists
- Generating timestamps
- Printing section headers

### `logger_setup.py`

Configures application logging and creates timestamped pipeline log files.

---

## Requirements

The project requires Python 3 and the following Python packages:

```text
pandas
matplotlib
openpyxl
```

Install the dependencies using:

```bash
pip install -r requirements.txt
```

---

## Preparing Input Data

Place coach files inside:

```text
inputs/coach_files/
```

Supported file formats are:

```text
.csv
.xlsx
```

The standardized project schema contains:

```text
swimmer_name
age
team
event
meet_date
time_seconds
coach_name
```

The Standardizer also supports several alternate column names and converts them into this standard schema.

---

## Running the Program

From the `swim_data_pipeline` directory, run:

```bash
python main.py
```

The program displays:

```text
==================================================
              SWIM DATA PIPELINE
==================================================

1. Standardize coach files
2. Validate standardized data
3. Analyze validated data
4. Run complete pipeline
5. View output locations
6. Exit
```

For normal use, select:

```text
4. Run complete pipeline
```

This automatically runs:

```text
Standardizer
     ↓
Validator
     ↓
Analyzer
```

---

## Pipeline Failure Rules

The application uses fail-fast behavior so unreliable data is not passed into later stages.

### Standardizer Failure

```text
Standardizer fails
       ↓
STOP
       ↓
Validator does not run
Analyzer does not run
```

### Validator Failure

```text
Validator fails
       ↓
STOP
       ↓
Analyzer does not run
```

### No Valid Records

```text
Validator succeeds
       ↓
valid_rows = 0
       ↓
STOP
       ↓
Analyzer does not run
```

### Analyzer Failure

If the Analyzer fails:

- Standardizer outputs are preserved
- Validator outputs are preserved
- The analysis failure is reported and logged

---

## Human Review Process

Invalid records are never automatically corrected or passed to the Analyzer.

The intended process is:

```text
Validator identifies invalid record
              ↓
Validation report explains problem
              ↓
User reviews original coach file
              ↓
User corrects original data
              ↓
Pipeline is run again
```

This prevents the application from guessing what incorrect data was supposed to contain.

---

## Output Files

### Standardization Outputs

Located in:

```text
outputs/standardized/
```

Files:

```text
standardized_swim_data.xlsx
standardized_swim_data_audit.xlsx
standardization_warnings.xlsx
```

### Validation Outputs

Located in:

```text
outputs/validation/
```

Files:

```text
valid_swim_data.xlsx
invalid_swim_data.xlsx
validation_report.xlsx
```

### Analysis Outputs

Located in:

```text
outputs/analysis/
```

Files:

```text
swimmer_summary.xlsx
event_rankings.xlsx
coach_summary.xlsx
```

### Charts

Located in:

```text
outputs/charts/
```

Files:

```text
swimmer_progress_chart.png
event_best_times_chart.png
```

### Logs

Located in:

```text
outputs/logs/
```

Log files use timestamped names such as:

```text
pipeline_2026-08-20_201421.log
```

---

## Testing

Phase 4 was tested using 14 individual test cases covering valid input, invalid input, malformed data, missing values, alternate column names, unsupported files, and pipeline failure behavior.

Final individual test result:

```text
Tests:  14
Passed: 14
Failed: 0
```

A combined multi-file stress test was also completed successfully.

The test suite covers:

- Valid CSV files
- Valid Excel files
- Alternate column names
- Blank required fields
- Invalid ages
- Out-of-range ages
- Invalid dates
- Invalid swim times
- Missing required columns
- Empty files
- Unsupported file types
- Event-name normalization
- Malformed/edge-case data
- Pipeline stop conditions

See `TEST_RESULTS.md` for detailed results.

---

## Design Principles

The project separates Standardization, Validation, and Analysis because each stage has a different responsibility.

```text
Standardizer = Convert and organize data
Validator    = Decide whether data is valid
Analyzer     = Analyze trusted data
```

Stages return structured result dictionaries instead of relying only on printed output.

The general result structure is:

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

This allows `main.py` to determine whether the next pipeline stage should run and to pass file paths directly between modules.

---

## Current Status

Phase 4 implementation is complete.

Completed components include:

- Modular pipeline architecture
- Standardization
- Validation
- Human-review workflow
- Swim performance analysis
- Charts and reports
- Application logging
- Main menu and complete pipeline execution
- Fail-fast behavior
- Individual and combined testing
- Design documentation
- Test documentation