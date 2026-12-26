# Swim Data Pipeline | Phase 5 notes

I started this project because I wanted coaches to be able to use times they already had in a spreadsheet without retyping them. By Phase 4 I could process a whole folder of meet results from the terminal. I still had to know where to put the files, which menu option to pick, and where to find the reports.

I wanted to upload a meet file, check a questionable row, and see a swimmer's progress in the same browser tab.

## Phase 5A — Getting one CSV on the page

My first error was `File does not exist: app.py`. I was one folder too high in the terminal. Once I switched to `swim_data_pipeline`, this worked.

```powershell
python -m streamlit run app.py
```

Streamlit starts a local web server and runs my Python script. I can use the app in a browser, but changing a dropdown usually runs the script again from the top. I didn't want to process a folder of spreadsheets every time I picked a swimmer.

For the prototype, I set up the page with `st.set_page_config()`, `st.title()`, and `st.write()`. With one file allowed, `st.file_uploader()` returned `None` until I chose a CSV. I showed a prompt until then. Once I picked a file, I passed it straight to `pd.read_csv()`, displayed the table with `st.dataframe()`, and used `st.metric()` for the row count, `len(df)`. If pandas couldn't read the file, I showed the error. That was the whole prototype.

### Where I put the code

I wrote both the frontend and backend in Python. The easiest way for me to decide where a change belongs is to ask whether I'd want it in the command-line version too. A time of `1:54.04` should convert to `114.04` seconds either way. That belongs in the backend. A heading that gets cut off on the page is a frontend issue I can fix in `app.py`.

In the full app, `app.py` stages the uploads, calls the three modules in order, then uses their results for the dashboards and downloads.

| Module | What I pass in | What I get back |
| --- | --- | --- |
| `standardizer.py` | A folder of CSV and Excel files | Standardized rows, an audit workbook, and conversion warnings |
| `validator.py` | The audit workbook | Valid rows, rejected rows, and a report explaining the errors |
| `analyzer.py` | Only the valid rows | Swimmer summaries, event rankings, the coach summary, and charts |

All three functions return a dictionary. I check `success` before continuing, display `message`, read the counts from `stats`, and use the paths in `files`.

### Why I didn't need a separate web API

I thought having a frontend and backend meant I'd have to run two services. In Streamlit I could just import a function.

```python
result = standardize_files(input_folder, output_folder)
```

The browser communicates with Streamlit. Inside Python, that call passes two paths and returns a dictionary in the same process.

An **API** defines what I can ask software to do, what I need to supply, and what I'll get back. For a web API, **HTTP** sets the rules for exchanging a request and a response. The request has a method, a path, and sometimes a body, such as an uploaded file. The response includes a status code and may carry data or an error message.

I sketched out a few possible endpoints. I haven't built them.

- `GET /health` would retrieve the service status.
- `POST /standardize`, `POST /validate`, and `POST /analyze` would submit data for processing.

Both the method and path identify the operation. Defining `POST /validate` wouldn't automatically give me `GET /validate`. If I added FastAPI, I'd have the endpoint unpack the request, call the existing function, and format the response. The validation rules would stay in `validator.py`.

**JSON** is a text format I could use for a response body.

```json
{
  "success": true,
  "stats": {"rows_checked": 2, "valid_rows": 1, "invalid_rows": 1}
}
```

I'd expect HTTP `200` here. I asked the server to check two rows, and it checked both. One swim failed validation. Other codes I looked at were `201` for a new resource, `400` for a bad request, `404` for a missing resource, and `500` for an unexpected server error.

## Phase 5B — Why I needed a temporary folder

Pandas could already read the upload, so why save a copy? My Standardizer looks for files in a directory. The `UploadedFile` I got from Streamlit was still in memory. Nothing had appeared in `inputs/coach_files/`.

```python
uploaded_files = st.file_uploader(
    "Upload CSV/XLSX file(s)",
    type=["csv", "xlsx"],
    accept_multiple_files=True,
)
```

With multiple uploads enabled, I get a list. It starts empty, and `len(uploaded_files)` gives me the file count.

I use `tempfile.TemporaryDirectory()` to create a fresh folder in the system's temporary storage area. Staging means writing each upload there so the Standardizer can read it.

```python
staged_path = Path(temp_dir) / staged_name
staged_path.write_bytes(uploaded_file.getvalue())
```

If I used the permanent input folder and left January's results there, uploading February's could process January twice. A fresh folder keeps the batch separate.

### When two names turn into one

I choose the folder. A filename like `../../meet_results.csv` could otherwise point outside it. In `make_safe_filename()`, I use `Path(filename).name` to keep just the filename, set aside the extension, and clean the stem.

```python
safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._")
```

The `^` at the start of the brackets excludes the listed characters from the match. The `+` lets `re.sub()` replace five consecutive spaces with one underscore. If stripping periods and underscores leaves nothing, I use `uploaded_file`. Then I put the lowercase extension back.

Now `meet results.csv` and `meet_results.csv` have the same name. That's why I call `make_unique_filename()` **after** cleanup. I keep a set of lowercase names and try `meet_results_2.csv`, `meet_results_3.csv`, and so on until one is free. I keep `original_name`, `staged_name`, and `path` together. Whether two rows describe the same swim is a separate check for the Validator.

### What counts as readable?

I reject unsupported extensions and zero-byte files. In `check_staged_file()`, I ask `pd.read_csv()` or `pd.read_excel()` for `nrows=5`. That can catch a broken workbook early. It tells me very little about row 200 or whether an age is valid.

If a file fails, I remove its staged copy and record the error. Along with `success` and `message`, `stage_uploaded_files()` returns two lists, `files` and `errors`. One bad upload makes `success` false even if nine other files are usable.

I tried no uploads, each format on its own, mixed batches, empty and unreadable files, and two files with the same name. Both copies survived the last test. The second got `_2`. I stopped at staging in 5B.

I imported `tempfile`, `pathlib`, and `re` without adding them to `requirements.txt`. They come with Python. I install pandas and Streamlit separately.

## Phase 5C — Running the Standardizer

I put processing behind **Run Standardizer** so I could finish choosing files first. At this point I only needed the results during that button click.

```python
with tempfile.TemporaryDirectory() as temp_dir:
    staging_result = stage_uploaded_files(uploaded_files, temp_dir)

    if staging_result["files"]:
        standardizer_result = standardize_files(
            temp_dir,
            STANDARDIZED_OUTPUT_FOLDER,
        )
```

I could still print the path after the `with` block ended. By then Python had deleted the directory and its contents. Moving the Standardizer call outside the `with` block would have given it a perfectly readable string pointing to a folder that no longer existed.

Checking `staging_result["files"]` lets the readable files through even if another upload failed. If none survive, I skip the Standardizer. I use `st.info()`, `st.success()`, `st.warning()`, and `st.error()` to explain what happened.

I left column aliases, text cleanup, event normalization, age, date and time conversions, and warning rules in `standardizer.py`. In 5C the three workbooks went into `outputs/standardized/`, outside the temporary directory.

| File I tried | What happened |
| --- | --- |
| `correct_swim_data.xlsx` | One row, no warnings. All three workbooks were created. |
| `broken_and_edge_cases.csv` | Nine rows processed, seven warnings, `success=True`. I could inspect the warnings separately. |
| `empty_file.csv` | Pandas reported `No columns to parse from file`. Staging stopped that file before standardization. |

The “empty” CSV was **5 bytes**. A size check alone would've missed it.

I used `files_processed`, `rows_processed`, and `warnings` from `stats` for the counts. To see what went wrong, I opened `standardization_warnings.xlsx` using `standardizer_result["files"]["warning_file"]`. I already had the exact path, so I didn't need to search the output folder.

## Phase 5D — Finding the original row

“Age is missing on row 12” isn't much help if I've uploaded three spreadsheets. The `standardized_file` from `standardize_files()` points to `standardized_swim_data.xlsx`, which leaves out the source columns. I passed `standardized_swim_data_audit.xlsx` to `validate_file()` because it keeps `source_file` and `row_number`.

```python
if standardizer_result["success"]:
    audit_file = standardizer_result["files"]["audit_file"]
    validator_result = validate_file(audit_file, validation_folder)
```

The audit file tells me where a row came from. It doesn't record every edit to every cell. If staging renamed a file, I can use the upload list to match the staged name to the original.

I put **Rows Checked**, **Valid Rows**, **Invalid Rows**, and **Validation Warnings** above the valid records, invalid records, and validation report. I save all three workbooks outside the temporary folder. To fix a rejected swim, I go back to the source row and upload the corrected file.

If standardization fails, I skip validation. If validation fails, I show its error and stop. A completed validation with zero valid rows still gives me a report, but there's nothing to analyze.

All nine manual checks passed. I tried clean, mixed, and all-invalid data, several errors on one record, duplicate swims, failures in each stage, tracing records across files, and running the same inputs again.

## Phase 5E — The dashboard worked until every row failed

I tried `broken_and_edge_cases.csv` again. The Standardizer had processed nine rows with seven warnings. The Validator rejected all nine and wrote **63 entries** to the validation report. One swim can have several errors.

Skipping the Analyzer was exactly what I wanted. Then I got a `NameError` on `analyzer_result`.

### The extra success check

I only assigned `analyzer_result` when at least one row passed. Further down, a second `if analyzer_result["success"]` ran even when I'd skipped the call. Clean data hid the bug because the variable always existed.

I removed the duplicate check and kept both outcomes inside the same condition.

```python
if validator_result["success"] and validator_result["stats"]["valid_rows"] > 0:
    valid_file = validator_result["files"]["valid_file"]
    analyzer_result = analyze_results(
        valid_file,
        run_folder / "analysis",
        run_folder / "charts",
    )

    if analyzer_result["success"]:
        st.success(analyzer_result["message"])
        # Load dashboard data here.
    else:
        st.error(analyzer_result["message"])
```

I reran the same file. I got the validation report, no old dashboard, and no exception.

### Switching swimmers without processing everything again

I fixed another `NameError` by assigning `run_folder = RUNS_OUTPUT_FOLDER / uuid4().hex` inside the button handler, before the first stage used it. Running the same files twice gave me two folders under `outputs/runs/`, each with its own `standardized`, `validation`, `analysis`, and `charts` paths.

Picking a swimmer in `st.selectbox()` reruns the script. On that pass `st.button()` returns `False`, so Python skips the block where I assigned the results. I keep two DataFrames in `st.session_state` across those reruns.

- `swimmer_summary` gives me first, latest, best, worst, and average times, swim count, and improvement for a swimmer and event.
- `valid_records` gives me the dated swims I need for the Analyzer's progress chart function.

I filter by swimmer before building the event dropdown. I initially tried to display metrics before `selected_data` existed. Moving them inside the block where I select the swimmer and event fixed that.

Replacing the uploads caused the opposite problem. The old times could stay on screen until I clicked **Run**. I now clear the results when the uploads change and again when a run starts.

### Checking the times by hand

With `correct_swim_data.xlsx`, one swim passed, none failed, and the Analyzer generated two charts for one swimmer and one event. All seven metrics appeared. The progress chart had one point at **114.04 s**, so I added a message explaining why I couldn't show a trend.

These were the four selections I checked with `phase5e_multi_swimmer_test.csv`.

| Swimmer | Event | Swims | Best time | First to latest |
| --- | --- | ---: | ---: | ---: |
| Alex_Carter | 200 Fly | 3 | 110.20 s | +8.30 s |
| Alex_Carter | 100 Free | 1 | 55.80 s | +0.00 s |
| Jamie_Lee | 200 Fly | 2 | 121.00 s | +4.00 s |
| Jamie_Lee | 100 Free | 1 | 61.20 s | +0.00 s |

For Alex's 200 Fly, `118.50 - 110.20 = +8.30`. Positive means faster. For the 100 Free, the first and latest times are the same swim. I can't tell from that zero whether Alex improved.

Adding `invalid_age_decimal.xlsx` to the clean workbook gave me one valid and one invalid row. I could trace the rejection to its file and row. Only the **114.04 s** swim reached the dashboard.

## Phase 5F — Comparing swimmers

I used to keep Alex's best time in my head while I switched to Jamie. Now I pick 200 Fly in Event Rankings and see Alex's **110.20 s** ahead of Jamie's **121.00 s**. I read `event_rankings.xlsx` with `pd.read_excel()` and filter by event. I leave the rankings, best times, and improvement calculations in `analyzer.py`.

I left the best-times chart in the output folder. Seeing that a 100 Free takes less time than a 200 Fly tells me very little about which swim was better.

### Three tabs in Excel, one DataFrame in Python

By default, `pd.read_excel()` gave me only the first sheet of `coach_summary.xlsx`. Passing `sheet_name=None` gave me a dictionary keyed by worksheet name.

The **Overview** matched the CSV. Two swimmers entered two events each, giving me **seven valid swims and four swimmer-event pairs**. Alex's three 200 Fly swims count as one pair. I shortened “Swimmer-Event Combinations” to “Swimmer-Event Pairs” because the longer label got cut off.

I checked **Event Champions** and **Top Improved** against the workbook, including swim counts and improvement. I also added checks before reading the first Overview row or selecting columns. A missing worksheet, an empty Overview, or a missing column now gets its own message. I added `event_rankings` and `coach_summary` to both session reset points. All three backend modules stayed unchanged.

I switched selections without rerunning the pipeline, removed and replaced uploads, ran the same files twice, tried mixed and all-invalid batches, and recovered with a good file. The dashboard values matched the reports.

At this point I had checks for empty rankings and missing columns, but I hadn't deliberately removed a ranking column or forced an Analyzer failure in the browser. I'd still shorten a few raw column names and round the improvement percentages to two decimal places.

## Phase 5G — Downloading the right workbook

Two runs can both produce `coach_summary.xlsx`. I use the exact paths each successful stage returns and save them in `st.session_state["report_files"]`. That keeps downloads available when I switch swimmers. If analysis fails or there's nothing to analyze, I can still download the earlier reports.

I grouped the downloads by stage. I give `st.download_button()` the original workbook bytes so opening the coach summary in Excel still gives me all three tabs.

In `report_utils.py`, `get_report_bytes()` resolves the path and checks that it's inside the current run folder. It checks for the `.xlsx` extension and reports missing or empty files. A damaged workbook can still pass those checks if it contains readable bytes.

## Phase 5H — What I cleaned up

By now I had the same list of session keys in two places. I moved it into `clear_pipeline_state()`. Both reset points call it, so I only have one list to update. Clearing session state leaves the generated reports on disk until I remove them myself.

I handled each Analyzer workbook separately so a problem opening the coach summary wouldn't hide a usable swimmer summary. I also made malformed upload errors more specific.

I moved the supported extensions and run folder setting into `configs.py`, fixed comments pointing to the old output folders, and kept the menu in `main.py` and its logging intact. I removed phase numbers from the interface after changing the footer to 5D once and wondering why the title still said 5C.

I updated `.gitignore` to exclude generated outputs, virtual environments, caches, local credentials, and temporary Excel files.

### What I could still see after switching swimmers

When I switched from Alex to Jamie, the Python script ran again. The dashboard kept working because the tables were in session state. The download buttons needed something else. They still had to find the Excel files on disk. That explained why the Coach Summary button could stay on screen after I deleted the workbook. The next rerun checked the path again.

The run folder keeps two sets of results from overwriting each other. Someone who can open the folders on the computer can still read the reports. That's one reason I used fictional data in the examples.

## Checks I ran as I went

| Phase | Result from `python -m pytest` |
| --- | --- |
| 5C | 59 passed in 2.04 s |
| 5D | 59 passed in 1.85 s |
| 5E | 63 passed in 2.08 s |
| 5F | 63 passed |
| 5G, after adding seven download tests | 70 passed in 4.99 s |
| Start of 5H, before adding the integration test | 70 passed in 6.30 s |
| 5H, with the integration test | 71 passed in 6.49 s |
| 5H, fresh clone and virtual environment | 71 passed in 26.46 s |
| 5H, final local run after the dashboard and download checks | 71 passed in 6.48 s |

The four tests in `tests/test_phase5e_analyzer_failure.py` brought the count from 59 to 63. I checked that an Analyzer failure leaves no dashboard results and that both a failed Validator and an all-invalid file skip analysis. The fourth test checks for the duplicate success condition that caused the `NameError`. I still had to check the charts and dropdowns in the browser.

After recording the 70-test baseline, I ran `tests/test_phase5h_integration.py::test_complete_pipeline` on its own. It passed in 5.60 s on Python 3.11.4.

The integration test sent a CSV and an Excel file through all three stages. Four rows passed and one failed. I checked the statistics and report bytes as well as the row counts. The seven report tests in `tests/test_phase5g_downloads.py` also passed on their own in 3.05 s. They're included in the 71.

For the clean install, I cloned the project into a separate folder and installed the packages in `requirements.txt`. PowerShell blocked the activation script, so I called `.\.venv\Scripts\python.exe` directly. The same seven-swim CSV gave me two swimmers, two events, and four swimmer-event pairs. I could open the downloaded workbook.

I also ran `python -m ruff check . --select F401,F841`. Both checks passed, covering unused imports and unused local variables.
