import pandas as pd

from validator import (
    validate_age,
    validate_event,
    validate_meet_date,
    validate_time,
    validate_row,
    find_duplicate_indices,
    build_validation_results,
)


def test_valid_age_is_accepted():
    assert validate_age(15) is None


def test_minimum_age_is_accepted():
    assert validate_age(5) is None


def test_maximum_age_is_accepted():
    assert validate_age(25) is None


def test_age_below_minimum_is_rejected():
    result = validate_age(4)

    assert result is not None
    assert "between" in result


def test_age_above_maximum_is_rejected():
    result = validate_age(30)

    assert result is not None
    assert "between" in result


def test_decimal_age_is_rejected():
    result = validate_age(15.5)

    assert result == "age must be a whole number"


def test_missing_age_is_rejected():
    assert validate_age(pd.NA) == "age is missing"


def test_valid_event_is_accepted():
    assert validate_event("50 Free") is None


def test_long_distance_event_is_accepted():
    assert validate_event("1650 Free") is None


def test_unknown_event_is_rejected():
    result = validate_event("50 Banana")

    assert result is not None
    assert "not recognized" in result


def test_valid_meet_date_is_accepted():
    assert validate_meet_date("2026-08-20") is None


def test_invalid_meet_date_is_rejected():
    result = validate_meet_date("not-a-date")

    assert result == "meet_date is invalid"


def test_missing_meet_date_is_rejected():
    assert validate_meet_date(pd.NA) == "meet_date is missing"


def test_normal_swim_time_is_accepted():
    assert validate_time(62.45) is None


def test_long_distance_time_is_allowed():
    assert validate_time(1000) is None


def test_time_just_below_maximum_is_allowed():
    assert validate_time(1999.99) is None


def test_time_at_maximum_is_rejected():
    result = validate_time(2000)

    assert result is not None
    assert "less than 2000" in result


def test_time_above_maximum_is_rejected():
    result = validate_time(2500)

    assert result is not None


def test_zero_time_is_rejected():
    result = validate_time(0)

    assert result is not None


def test_negative_time_is_rejected():
    result = validate_time(-5)

    assert result is not None


def test_missing_time_is_rejected():
    assert validate_time(pd.NA) == "time_seconds is missing"


def test_duplicate_policy_keeps_first_record():
    df = pd.DataFrame(
        [
            {
                "swimmer_name": "Alex Carter",
                "event": "50 Free",
                "meet_date": "2026-08-01",
                "time_seconds": 28.50,
            },
            {
                "swimmer_name": "Alex Carter",
                "event": "50 Free",
                "meet_date": "2026-08-01",
                "time_seconds": 28.50,
            },
        ]
    )

    duplicate_indices = find_duplicate_indices(df)

    assert duplicate_indices == {1}


def test_duplicate_policy_flags_only_later_copies():
    df = pd.DataFrame(
        [
            {
                "swimmer_name": "Alex Carter",
                "event": "50 Free",
                "meet_date": "2026-08-01",
                "time_seconds": 28.50,
            },
            {
                "swimmer_name": "Alex Carter",
                "event": "50 Free",
                "meet_date": "2026-08-01",
                "time_seconds": 28.50,
            },
            {
                "swimmer_name": "Alex Carter",
                "event": "50 Free",
                "meet_date": "2026-08-01",
                "time_seconds": 28.50,
            },
        ]
    )

    duplicate_indices = find_duplicate_indices(df)

    assert duplicate_indices == {1, 2}


def test_different_times_are_not_duplicates():
    df = pd.DataFrame(
        [
            {
                "swimmer_name": "Alex Carter",
                "event": "50 Free",
                "meet_date": "2026-08-01",
                "time_seconds": 28.50,
            },
            {
                "swimmer_name": "Alex Carter",
                "event": "50 Free",
                "meet_date": "2026-08-01",
                "time_seconds": 28.40,
            },
        ]
    )

    duplicate_indices = find_duplicate_indices(df)

    assert duplicate_indices == set()


def test_valid_row_has_no_errors():
    row = pd.Series(
        {
            "swimmer_name": "Alex Carter",
            "age": 15,
            "team": "Dolphins",
            "event": "100 Free",
            "meet_date": "2026-08-20",
            "time_seconds": 60.25,
            "coach_name": "Coach Smith",
        }
    )

    assert validate_row(row) == []


def test_invalid_row_reports_multiple_errors():
    row = pd.Series(
        {
            "swimmer_name": "",
            "age": 30,
            "team": "",
            "event": "100 Banana",
            "meet_date": "bad-date",
            "time_seconds": 2500,
            "coach_name": "",
        }
    )

    errors = validate_row(row)

    assert "swimmer_name is missing" in errors
    assert "team is missing" in errors
    assert "coach_name is missing" in errors
    assert any("age must be between" in error for error in errors)
    assert any("event is not recognized" in error for error in errors)
    assert "meet_date is invalid" in errors
    assert any("time_seconds must be greater than" in error for error in errors)


def test_build_validation_results_keeps_first_duplicate_valid():
    df = pd.DataFrame(
        [
            {
                "swimmer_name": "Alex Carter",
                "age": 15,
                "team": "Dolphins",
                "event": "50 Free",
                "meet_date": "2026-08-01",
                "time_seconds": 28.50,
                "coach_name": "Coach Smith",
                "source_file": "coach_a.xlsx",
                "row_number": 2,
            },
            {
                "swimmer_name": "Alex Carter",
                "age": 15,
                "team": "Dolphins",
                "event": "50 Free",
                "meet_date": "2026-08-01",
                "time_seconds": 28.50,
                "coach_name": "Coach Smith",
                "source_file": "coach_a.xlsx",
                "row_number": 3,
            },
        ]
    )

    valid_df, invalid_df, report_df = build_validation_results(df)

    assert len(valid_df) == 1
    assert len(invalid_df) == 1

    assert valid_df.iloc[0]["row_number"] == 2
    assert invalid_df.iloc[0]["row_number"] == 3

    assert "duplicate record" in invalid_df.iloc[0]["validation_errors"]
    assert len(report_df) == 1


def test_validation_report_preserves_source_information():
    df = pd.DataFrame(
        [
            {
                "swimmer_name": "Alex Carter",
                "age": 30,
                "team": "Dolphins",
                "event": "50 Free",
                "meet_date": "2026-08-01",
                "time_seconds": 28.50,
                "coach_name": "Coach Smith",
                "source_file": "coach_a.xlsx",
                "row_number": 7,
            }
        ]
    )

    valid_df, invalid_df, report_df = build_validation_results(df)

    assert len(valid_df) == 0
    assert len(invalid_df) == 1

    assert report_df.iloc[0]["source_file"] == "coach_a.xlsx"
    assert report_df.iloc[0]["row_number"] == 7