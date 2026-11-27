from pathlib import Path

import pandas as pd
import pytest

from report_utils import get_report_bytes


def test_valid_report(tmp_path):
    report = tmp_path / "coach_summary.xlsx"

    pd.DataFrame({"unique_swimmers": [2]}).to_excel(
        report, index=False
    )

    result = get_report_bytes(report, tmp_path)

    assert result == report.read_bytes()


def test_missing_report(tmp_path):
    report = tmp_path / "missing.xlsx"

    with pytest.raises(FileNotFoundError):
        get_report_bytes(report, tmp_path)

def test_empty_report(tmp_path):
    report = tmp_path / "empty.xlsx"
    report.touch()

    with pytest.raises(ValueError, match="Report file is empty"):
        get_report_bytes(report, tmp_path)

def test_report_outside_run(tmp_path):
    run_folder = tmp_path / "current_run"
    run_folder.mkdir()

    report = tmp_path / "outside.xlsx"
    report.write_bytes(b"test data")

    with pytest.raises(ValueError, match="outside"):
        get_report_bytes(report, run_folder)


def test_unsupported_extension(tmp_path):
    report = tmp_path / "report.txt"
    report.write_text("test data")

    with pytest.raises(ValueError, match="Only Excel"):
        get_report_bytes(report, tmp_path)


def test_unavailable_path(tmp_path):
    with pytest.raises(ValueError, match="unavailable"):
        get_report_bytes(None, tmp_path)

def test_unreadable_report(tmp_path, monkeypatch):
    report = tmp_path / "coach_summary.xlsx"
    report.write_bytes(b"test data")

    def deny_access(self):
        raise PermissionError("Access denied")

    monkeypatch.setattr(Path, "read_bytes", deny_access)

    with pytest.raises(PermissionError, match="Access denied"):
        get_report_bytes(report, tmp_path)

