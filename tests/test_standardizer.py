from datetime import time, timedelta

import pandas as pd

from standardizer import (
    normalize_column_name,
    normalize_event,
    convert_time_to_seconds,
    convert_age,
    convert_date,
)


def test_column_name_normalization_with_spaces():
    assert normalize_column_name("Swimmer Name") == "swimmer_name"


def test_column_name_normalization_with_hyphens():
    assert normalize_column_name("Swimmer-Name") == "swimmer_name"


def test_column_name_normalization_with_extra_underscores():
    assert normalize_column_name("__Swimmer___Name__") == "swimmer_name"


def test_lowercase_free_is_normalized():
    assert normalize_event("50 free") == "50 Free"


def test_full_freestyle_name_is_normalized():
    assert normalize_event("100 Freestyle") == "100 Free"


def test_backstroke_is_normalized():
    assert normalize_event("100 backstroke") == "100 Back"


def test_breaststroke_is_normalized():
    assert normalize_event("100 Breaststroke") == "100 Breast"


def test_butterfly_is_normalized():
    assert normalize_event("200 butterfly") == "200 Fly"


def test_individual_medley_is_normalized():
    assert normalize_event("200 individual medley") == "200 IM"


def test_medley_is_normalized():
    assert normalize_event("200 medley") == "200 IM"


def test_event_with_underscores_is_normalized():
    assert normalize_event("50_freestyle") == "50 Free"


def test_event_with_extra_spaces_is_normalized():
    assert normalize_event("  100   backstroke  ") == "100 Back"


def test_numeric_seconds_are_preserved():
    assert convert_time_to_seconds(62.45) == 62.45


def test_numeric_string_time_is_converted():
    assert convert_time_to_seconds("62.45") == 62.45


def test_minutes_seconds_string_is_converted():
    assert convert_time_to_seconds("1:02.45") == 62.45


def test_invalid_seconds_part_is_rejected():
    assert convert_time_to_seconds("1:75") is None


def test_negative_seconds_part_is_rejected():
    assert convert_time_to_seconds("1:-2") is None


def test_negative_minutes_are_rejected():
    assert convert_time_to_seconds("-1:20") is None


def test_invalid_time_text_is_rejected():
    assert convert_time_to_seconds("not a time") is None


def test_blank_time_is_rejected():
    assert convert_time_to_seconds("") is None


def test_datetime_time_object_is_converted():
    value = time(
        hour=0,
        minute=1,
        second=2,
        microsecond=450000,
    )

    assert convert_time_to_seconds(value) == 62.45


def test_python_timedelta_is_converted():
    value = timedelta(
        minutes=1,
        seconds=2.45,
    )

    assert convert_time_to_seconds(value) == 62.45


def test_pandas_timedelta_is_converted():
    value = pd.Timedelta(
        minutes=1,
        seconds=2.45,
    )

    assert convert_time_to_seconds(value) == 62.45


def test_negative_timedelta_is_rejected():
    value = timedelta(seconds=-5)

    assert convert_time_to_seconds(value) is None


def test_valid_integer_age_is_converted():
    assert convert_age("15") == 15


def test_decimal_age_is_rejected():
    assert pd.isna(convert_age(15.5))


def test_non_numeric_age_is_rejected():
    assert pd.isna(convert_age("abc"))


def test_out_of_range_age_is_preserved_by_standardizer():
    assert convert_age(30) == 30


def test_valid_date_is_converted():
    result = convert_date("2026-08-20")

    assert result == pd.Timestamp("2026-08-20")


def test_numeric_date_is_rejected():
    assert pd.isna(convert_date(12345))


def test_invalid_date_text_is_rejected():
    assert pd.isna(convert_date("not-a-date"))