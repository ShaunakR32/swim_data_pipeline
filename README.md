# Swim Data Pipeline

One coach records a swim as `200 Butterfly` in `1:54.04`. Another writes
`200 Fly` and `114.04` seconds. The Swim Data Pipeline puts both results in the
same format so coaches can compare times across meets.

Upload CSV or Excel files in Streamlit to check rejected rows, track a swimmer's
progress, compare event rankings and download the reports. The
[sample run](#example-dataset) uses fictional swimmers.

## Installation

You'll need Git and Python. I tested with Python 3.11.4 on Windows.

```bash
git clone https://github.com/ShaunakR32/swim_data_pipeline.git
cd swim_data_pipeline
```

### Windows PowerShell

These commands work even if PowerShell blocks the activation script.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m streamlit run app.py
```

Open the local URL printed in the terminal and leave Streamlit running.

## Example dataset

### Try a clean file

Upload [phase5e_multi_swimmer_test.csv](inputs/phase5e_multi_swimmer_test.csv) from `inputs/`.
Click **Run Standardizer, Validator, and Analyzer**.

The first three rows show Alex's 200 Fly times at three meets.

```csv
swimmer_name,age,team,event,meet_date,time_seconds,coach_name
Alex_Carter,19,NBAC,200 Fly,6/1/2026,118.5,Coach_Smith
Alex_Carter,19,NBAC,200 Fly,7/1/2026,114.8,Coach_Smith
Alex_Carter,19,NBAC,200 Fly,8/1/2026,110.2,Coach_Smith
```

All **7 swims** pass validation. Both swimmers entered both events, giving
**4 swimmer-event pairs**.

### Trace a rejected swim

Keep the CSV selected and add
[invalid_age_decimal.xlsx](inputs/invalid_age_decimal.xlsx). Run the pipeline again.

![CSV and Excel files selected for the same run](screenshots/readme_upload.png)

| Files selected | Rows checked | Valid | Invalid |
|---|---:|---:|---:|
| CSV alone | 7 | 7 | 0 |
| CSV and Excel together | 8 | 7 | 1 |

The validation report says `age is missing` on row 2 of the Excel file.
The original age is `19.5`. The Standardizer requires a whole number, so it
records `19.5` in the warnings report and leaves the age blank in the audit
workbook. The Validator reads that blank cell.

![Validation summary and the rejected record](screenshots/readme_validation.png)

Only the seven valid swims reach the dashboard. To fix a rejected row, edit the
original file and upload it again. Changing the uploads clears the previous results.

### Check the swimmer dashboard

Select **Alex_Carter** and **200 Fly**. Alex went from 118.50 to 110.20 seconds, an
improvement of **8.30 seconds**. Faster swims appear higher on the chart.

![Times and progress chart for a swimmer in one event](screenshots/readme_progress.png)

### Compare swimmers

In **Event Rankings**, choose **200 Fly**. Alex's best time of **110.20 s** beats
Jamie's **121.00 s**. If two swimmers tie for first, both are champions and the next
swimmer ranks second.

![Event rankings and the team overview](screenshots/readme_coach_summary.png)

**Top Improved** ranks swimmer-event pairs by percentage improvement from the
first swim to the best. The seconds column compares the first and latest swims.
If Alex swims the 200 Fly in 112.50 seconds at the next meet, the improvement
drops to 6.00 seconds while the percentage stays at 7.0042%.

### Download a report

Under **Analyzer Reports**, download the Coach Summary. Open it in Excel and check
the **Overview**, **Event Champions** and **Top Improved** sheets.

The workbook includes the whole team even when the dashboard shows just one swimmer.

![Download buttons grouped by processing stage](screenshots/readme_downloads.png)

## Input format

Use one header row and one swim per row. CSV and XLSX files can also use
[alternate headers](standardizer.py) such as `athlete`, `race_date` and `final_time`.

| Field | Expected value |
|---|---|
| `swimmer_name` | Name used to group a swimmer's results |
| `age` | Whole number from 5 through 25 |
| `team` | Team or club name |
| `event` | An event listed in [configs.py](configs.py), or a supported variation |
| `meet_date` | Meet date, preferably `YYYY-MM-DD` to avoid ambiguity |
| `time_seconds` | More than 0 and less than 2,000 seconds. Both `114.04` and `1:54.04` work. |
| `coach_name` | Coach's name |

The duplicate check compares swimmer name, event, meet date and time.

## System architecture

Streamlit and the command-line menu share the same three processing stages.

```mermaid
flowchart TD
    Upload["CSV or Excel uploads"] --> Stage["Temporary directory"]
    Stage --> S["Standardizer"]
    S --> Audit["Audit workbook with source file and row"]
    Audit --> V["Validator"]
    V --> Invalid["Rejected records and reasons"]
    Invalid --> Correct["Coach corrects source files"]
    Correct --> Upload
    V --> Valid["Valid records"]
    Valid -->|At least one row| A["Analyzer"]
    A --> Results["Summaries, rankings and charts"]
    Results --> Dash["Streamlit dashboards"]
    Valid -->|Dated swims| Dash
    S --> Reports["Excel downloads"]
    V --> Reports
    A --> Reports
```

### Design decisions

Streamlit receives uploads in memory. I write temporary copies so the same
Standardizer can read a folder in either interface. If two files share a name,
the second gets a suffix such as `_2`. **Prepared files** shows which name
to look for in the audit workbook.

Each stage returns `success`, `message`, `files` and `stats`. The app passes the
paths in `files` directly to the next stage. The Validator reads the audit
workbook because it keeps `source_file` and `row_number`. The Analyzer reads
only the valid swims.

Changing a dropdown reruns the page. Streamlit reads the tables and report
paths from session state, so switching swimmers doesn't rerun the pipeline.

### Technology and modules

The Python app uses Streamlit for the interface, pandas and openpyxl for
spreadsheets, Matplotlib for charts and pytest for tests.

| Module | Responsibility |
|---|---|
| [app.py](app.py) | Stages uploads, runs the pipeline and displays dashboards and downloads |
| [main.py](main.py) | Runs individual stages or the full pipeline from the terminal |
| [standardizer.py](standardizer.py) | Maps headers and normalizes text, dates, events, ages and times |
| [validator.py](validator.py) | Checks fields and duplicates, separates records and explains rejections |
| [analyzer.py](analyzer.py) | Calculates swimmer statistics, rankings and team results, and draws charts |
| [report_utils.py](report_utils.py) | Checks report paths and reads the original workbook bytes |
| [configs.py](configs.py) | Defines paths, filenames, supported events and validation limits |
| [utils.py](utils.py) | Provides shared file, folder and formatting helpers |
| [logger_setup.py](logger_setup.py) | Configures timestamped logs for the command-line workflow |

### Command-line interface

Create `inputs/coach_files/` if needed and copy your input files there.
From the project root, start the menu and select **4. Run complete pipeline**.

```bash
python main.py
```

On Windows without activation, run `.\.venv\Scripts\python.exe main.py`.
The menu uses fixed folders under `outputs/` and writes logs to `outputs/logs/`.

## Generated reports

Streamlit writes each run to `outputs/runs/<run_id>/` so reports with the same
filename can coexist. A complete run produces nine workbooks and two charts.
Git ignores these generated files.

| Folder | Workbook | Contents |
|---|---|---|
| `standardized/` | `standardized_swim_data.xlsx` | Normalized records |
| | `standardized_swim_data_audit.xlsx` | Normalized records with source file and row |
| | `standardization_warnings.xlsx` | Conversion problems and duplicate warnings |
| `validation/` | `valid_swim_data.xlsx` | Swims used for analysis |
| | `invalid_swim_data.xlsx` | Rejected rows and errors |
| | `validation_report.xlsx` | One entry per validation problem |
| `analysis/` | `swimmer_summary.xlsx` | First, latest, best, worst and average times, swim counts and improvements |
| | `event_rankings.xlsx` | Best time and rank per swimmer in each event |
| | `coach_summary.xlsx` | Team totals, event champions and improvement rankings |

The `charts/` folder contains `swimmer_progress_chart.png` and
`event_best_times_chart.png`.

### When something fails

| Condition | What happens |
|---|---|
| Some uploads fail staging | The app names the failed uploads and continues with the files it could stage. |
| No uploads can be staged | Processing stops before standardization. |
| Standardization or validation fails | Later stages do not run. |
| No swims pass validation | The app skips analysis and keeps the Standardizer and Validator reports. |
| Analysis fails | The earlier reports are still available for that run. |
| A workbook goes missing or becomes unreadable | On the next rerun, the app warns about that download and keeps the others available. |

## Automated testing

From the project root, run the full suite in the virtual environment.

```bash
python -m pytest -q
```

On Windows without activation, use `.\.venv\Scripts\python.exe -m pytest -q`.

To run just the [backend integration test](tests/test_phase5h_integration.py),
use the same Python interpreter.

```bash
python -m pytest tests/test_phase5h_integration.py::test_complete_pipeline -v
```

The test processes five swims across CSV and Excel. It checks four accepted
swims, one rejection, rankings and team totals. It also compares the bytes
returned by the download helper with all nine original workbooks.

The [manual checks](PHASE5_TEST_RESULTS.md#integration-checks) cover the browser
and Excel, including what happens when a file disappears between downloads.

| Recorded Phase 5H run on Windows with Python 3.11.4 | Result |
|---|---|
| Development environment | 71 passed in 6.48 s |
| Fresh clone and virtual environment | 71 passed in 26.46 s |

The [clean installation](PHASE5_TEST_RESULTS.md#clean-installation) used only
`requirements.txt`. The dependency check, dashboards and workbook checks passed.

## Privacy and file handling

Use fictional swimmer data for demos. The app deletes staged copies when the
temporary directory closes. The original files stay on the coach's computer.
Generated reports stay on disk until someone removes them.

Downloads are limited to readable, nonempty `.xlsx` files returned by successful
stages. The helper checks the resolved path against the run directory.
It does not check the workbook's internal structure.

There are no user accounts.
Anyone with read access to the output directory can open other runs.
A shared deployment would need user access controls, protected storage and a
retention policy.

## Known limitations

- Swimmers with identical names can be grouped together. The input has no unique athlete ID.
- Rankings do not distinguish pool course lengths. Compare swims from the same course.
- If the first of two matching swims has an invalid age, the second can still be flagged as a duplicate.
- Blank lines in a CSV can shift the row numbers shown in the audit workbook.
- Package versions are unpinned. Future updates can affect compatibility.
- The project has not been benchmarked on large datasets.

## Project documentation

| Stage | Design | Testing |
|---|---|---|
| Command-line pipeline | [Phase 4 design](PHASE4_DESIGN.md) | [Phase 4 results](TEST_RESULTS.md) |
| Streamlit app | [Phase 5 design](PHASE5_DESIGN.md) and [development notes](PHASE5_NOTES.md) | [Phase 5 results](PHASE5_TEST_RESULTS.md) |
