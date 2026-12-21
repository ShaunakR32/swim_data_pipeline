from pathlib import Path
def get_report_bytes(file_path, run_folder):
    if not file_path or not run_folder:
        raise ValueError("Report path is unavailable.")
 
    report = Path(file_path).resolve()
    run_root = Path(run_folder).resolve()

    if not report.is_relative_to(run_root):
        raise ValueError("Report is outside the current run folder.")

    if report.suffix.lower() != ".xlsx":
        raise ValueError("Only Excel reports can be downloaded.")

    if not report.is_file():
        raise FileNotFoundError("Report file is missing.")

    data = report.read_bytes()

    if not data:
        raise ValueError("Report file is empty.")

    return data
