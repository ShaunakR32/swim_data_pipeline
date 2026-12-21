from pathlib import Path

import pandas as pd
import pytest

from standardizer import standardize_files
from validator import validate_file
from analyzer import analyze_results
from report_utils import get_report_bytes


def test_complete_pipeline(tmp_path):
    input_folder = tmp_path / "inputs"
    input_folder.mkdir()

    run_folder = tmp_path / "run"

    columns = [
        "swimmer_name",
        "age",
        "team",
        "event",
        "meet_date",
        "time_seconds",
        "coach_name",
    ]

    csv_data = pd.DataFrame(
        [
            ["Alpha", 15, "Test Team", "100 Free",
             "2026-01-01", 60.0, "Test Coach"],

            ["Beta", 16, "Test Team", "100 Free",
             "2026-01-01", 62.0, "Test Coach"],
        ],
        columns=columns,
    )

    excel_data = pd.DataFrame(
        [
            ["Alpha", 15, "Test Team", "100 Free",
             "2026-02-01", 55.0, "Test Coach"],

            ["Beta", 16, "Test Team", "200 Fly",
             "2026-02-01", 120.0, "Test Coach"],

            ["Gamma", 15.5, "Test Team", "100 Free",
             "2026-02-01", 50.0, "Test Coach"],
        ],
        columns=columns,
    )

    csv_data.to_csv(
        input_folder / "coach_a.csv",
        index=False,
    )

    excel_data.to_excel(
        input_folder / "coach_b.xlsx",
        index=False,
    )

    # Stage 1: Standardizer

    standardizer_result = standardize_files(
        input_folder,
        run_folder / "standardized",
    )

    assert standardizer_result["success"], (
        standardizer_result["message"]
    )

    assert standardizer_result["stats"]["files_processed"] == 2
    assert standardizer_result["stats"]["rows_processed"] == 5

    # Stage 2: Validator

    validator_result = validate_file(
        standardizer_result["files"]["audit_file"],
        run_folder / "validation",
    )

    assert validator_result["success"], (
        validator_result["message"]
    )

    assert validator_result["stats"]["rows_checked"] == 5
    assert validator_result["stats"]["valid_rows"] == 4
    assert validator_result["stats"]["invalid_rows"] == 1

    valid_df = pd.read_excel(
        validator_result["files"]["valid_file"]
    )

    invalid_df = pd.read_excel(
        validator_result["files"]["invalid_file"]
    )

    assert len(valid_df) == 4
    assert len(invalid_df) == 1
    assert "Gamma" not in valid_df["swimmer_name"].values
    assert invalid_df.iloc[0]["swimmer_name"] == "Gamma"

    # Stage 3: Analyzer

    analyzer_result = analyze_results(
        validator_result["files"]["valid_file"],
        run_folder / "analysis",
        run_folder / "charts",
    )

    assert analyzer_result["success"], (
        analyzer_result["message"]
    )

    # Verify swimmer summary

    summary = pd.read_excel(
        analyzer_result["files"]["swimmer_summary"]
    )

    assert len(summary) == 3

    alpha = summary[
        (summary["swimmer_name"] == "Alpha")
        & (summary["event"] == "100 Free")
    ].iloc[0]

    assert alpha["swim_count"] == 2
    assert alpha["first_time"] == pytest.approx(60.0)
    assert alpha["latest_time"] == pytest.approx(55.0)
    assert alpha["best_time"] == pytest.approx(55.0)
    assert alpha["average_time"] == pytest.approx(57.5)
    assert alpha["improvement_to_latest"] == pytest.approx(5.0)
    assert alpha["improvement_percentage"] == pytest.approx(
        5 / 60 * 100
    )

    # Verify event rankings

    rankings = pd.read_excel(
        analyzer_result["files"]["event_rankings"]
    )

    free_rankings = rankings[
        rankings["event"] == "100 Free"
    ].sort_values("rank")

    assert free_rankings["swimmer_name"].tolist() == [
        "Alpha", "Beta"
    ]

    assert free_rankings["rank"].tolist() == [1, 2]

    assert free_rankings["best_time"].tolist() == [
        55.0, 62.0
    ]

    # Verify Coach Summary

    coach_summary = pd.read_excel(
        analyzer_result["files"]["coach_summary"],
        sheet_name=None,
    )

    assert set(coach_summary) == {
        "Overview",
        "Event Champions",
        "Top Improved",
    }

    overview = coach_summary["Overview"].iloc[0]

    assert overview["unique_swimmers"] == 2
    assert overview["unique_events"] == 2
    assert overview["total_valid_swims"] == 4
    assert overview["swimmer_event_combinations"] == 3

    champions = coach_summary["Event Champions"]

    assert dict(
        zip(champions["event"], champions["swimmer_name"])
    ) == {
        "100 Free": "Alpha",
        "200 Fly": "Beta",
    }

    # Stage 4: Verify original report downloads

    report_groups = [
        (
            standardizer_result,
            ["standardized_file", "warning_file", "audit_file"],
        ),
        (
            validator_result,
            ["valid_file", "invalid_file", "validation_report"],
        ),
        (
            analyzer_result,
            ["swimmer_summary", "event_rankings", "coach_summary"],
        ),
    ]

    for result, report_keys in report_groups:
        for key in report_keys:
            report_path = Path(result["files"][key])

            assert report_path.is_file()

            assert get_report_bytes(
                report_path,
                run_folder,
            ) == report_path.read_bytes()