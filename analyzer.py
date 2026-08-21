from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from configs import (
    SWIMMER_SUMMARY_FILE_NAME,
    EVENT_RANKINGS_FILE_NAME,
    COACH_SUMMARY_FILE_NAME,
)


ANALYSIS_REQUIRED_COLUMNS = [
    "swimmer_name",
    "event",
    "meet_date",
    "time_seconds",
]


def read_validated_file(validated_file):
    """Read the valid-record Excel file produced by the Validator."""
    validated_file = Path(validated_file)

    if not validated_file.exists():
        return None, f"Validated file was not found: {validated_file}"

    if not validated_file.is_file():
        return None, f"Analyzer input is not a file: {validated_file}"

    if validated_file.stat().st_size == 0:
        return None, "The validated file is empty (0 bytes)."

    try:
        df = pd.read_excel(validated_file)
    except Exception as error:
        return None, f"Could not read validated file: {error}"

    if df.empty:
        return None, "The validated file contains no usable rows."

    missing_columns = [
        column
        for column in ANALYSIS_REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        return (
            None,
            "Analyzer input is missing required columns: "
            + ", ".join(missing_columns),
        )

    df = df.copy()

    df["meet_date"] = pd.to_datetime(
        df["meet_date"],
        errors="coerce",
    )

    df["time_seconds"] = pd.to_numeric(
        df["time_seconds"],
        errors="coerce",
    )

    if df["meet_date"].isna().any():
        return None, "Analyzer input contains invalid meet_date values."

    if df["time_seconds"].isna().any():
        return None, "Analyzer input contains invalid time_seconds values."

    return df, None


def create_swimmer_summary(df):
    """Create one summary row for each swimmer/event combination."""
    summary_rows = []

    for (swimmer_name, event), swimmer_data in df.groupby(
        ["swimmer_name", "event"]
    ):
        swimmer_data = swimmer_data.sort_values("meet_date")
        times = swimmer_data["time_seconds"].tolist()

        first_time = times[0]
        latest_time = times[-1]
        best_time = min(times)
        worst_time = max(times)
        average_time = sum(times) / len(times)

        improvement_to_best = first_time - best_time
        improvement_to_latest = first_time - latest_time

        improvement_percentage = (
            (improvement_to_best / first_time) * 100
            if first_time != 0
            else 0.0
        )

        summary_rows.append(
            {
                "swimmer_name": swimmer_name,
                "event": event,
                "first_time": first_time,
                "latest_time": latest_time,
                "best_time": best_time,
                "worst_time": worst_time,
                "average_time": average_time,
                "swim_count": len(times),
                "improvement_to_best": improvement_to_best,
                "improvement_to_latest": improvement_to_latest,
                "improvement_percentage": improvement_percentage,
            }
        )

    summary_df = pd.DataFrame(summary_rows)

    if summary_df.empty:
        return summary_df

    return summary_df.sort_values(
        ["event", "best_time", "swimmer_name"]
    ).reset_index(drop=True)


def create_event_rankings(df):
    """Rank swimmers within each event using each swimmer's best time."""
    rankings = (
        df.groupby(["event", "swimmer_name"])["time_seconds"]
        .min()
        .reset_index(name="best_time")
    )

    rankings["rank"] = (
        rankings.groupby("event")["best_time"]
        .rank(method="dense")
        .astype(int)
    )

    return rankings.sort_values(
        ["event", "rank", "best_time", "swimmer_name"]
    ).reset_index(drop=True)


def create_coach_summary_tables(df, swimmer_summary, event_rankings):
    """Create overview, event-champion, and top-improvement tables."""
    overview = pd.DataFrame(
        [
            {
                "unique_swimmers": int(df["swimmer_name"].nunique()),
                "unique_events": int(df["event"].nunique()),
                "total_valid_swims": int(len(df)),
                "swimmer_event_combinations": len(swimmer_summary),
            }
        ]
    )

    event_champions = (
        event_rankings[event_rankings["rank"] == 1]
        .copy()
        .reset_index(drop=True)
    )

    if swimmer_summary.empty:
        top_improved = swimmer_summary.copy()
    else:
        top_improved = (
            swimmer_summary.sort_values(
                ["improvement_percentage", "improvement_to_best"],
                ascending=[False, False],
            )
            .head(10)
            .reset_index(drop=True)
        )

    return overview, event_champions, top_improved


def save_coach_summary(
    overview,
    event_champions,
    top_improved,
    output_file,
):
    """Save coach summary tables into one Excel workbook."""
    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:
        overview.to_excel(
            writer,
            sheet_name="Overview",
            index=False,
        )
        event_champions.to_excel(
            writer,
            sheet_name="Event Champions",
            index=False,
        )
        top_improved.to_excel(
            writer,
            sheet_name="Top Improved",
            index=False,
        )


def create_swimmer_progress_chart(df, output_file):
    """Create a swimmer/event progress chart."""
    plt.figure(figsize=(10, 6))

    for (swimmer, event), group in df.groupby(
        ["swimmer_name", "event"]
    ):
        group = group.sort_values("meet_date")

        plt.plot(
            group["meet_date"],
            group["time_seconds"],
            marker="o",
            label=f"{swimmer} - {event}",
        )

    plt.title("Swimmer Progress Over Time")
    plt.xlabel("Meet Date")
    plt.ylabel("Time (seconds)")
    plt.gca().invert_yaxis()
    plt.xticks(rotation=45)

    if df.groupby(["swimmer_name", "event"]).ngroups <= 12:
        plt.legend()

    plt.tight_layout()
    plt.savefig(output_file)
    plt.close()


def create_event_best_times_chart(event_rankings, output_file):
    """Create a chart of the fastest time in each event."""
    best_times = (
        event_rankings.groupby("event")["best_time"]
        .min()
        .reset_index()
    )

    plt.figure(figsize=(9, 5))
    plt.bar(
        best_times["event"],
        best_times["best_time"],
    )
    plt.title("Fastest Time in Each Event")
    plt.xlabel("Event")
    plt.ylabel("Time (seconds)")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(output_file)
    plt.close()


def analyze_results(validated_file, output_folder, chart_folder):
    """
    Analyze valid swim records and generate reports, rankings, and charts.

    Returns the standard Phase 4 success/message/files/stats dictionary.
    """
    validated_file = Path(validated_file)
    output_folder = Path(output_folder)
    chart_folder = Path(chart_folder)

    try:
        df, read_error = read_validated_file(validated_file)

        if read_error:
            return {
                "success": False,
                "message": read_error,
                "files": {},
                "stats": {},
            }

        output_folder.mkdir(parents=True, exist_ok=True)
        chart_folder.mkdir(parents=True, exist_ok=True)

        swimmer_summary = create_swimmer_summary(df)
        event_rankings = create_event_rankings(df)

        overview, event_champions, top_improved = (
            create_coach_summary_tables(
                df,
                swimmer_summary,
                event_rankings,
            )
        )

        swimmer_summary_file = (
            output_folder / SWIMMER_SUMMARY_FILE_NAME
        )
        event_rankings_file = (
            output_folder / EVENT_RANKINGS_FILE_NAME
        )
        coach_summary_file = (
            output_folder / COACH_SUMMARY_FILE_NAME
        )

        swimmer_summary.to_excel(
            swimmer_summary_file,
            index=False,
        )
        event_rankings.to_excel(
            event_rankings_file,
            index=False,
        )
        save_coach_summary(
            overview,
            event_champions,
            top_improved,
            coach_summary_file,
        )

        progress_chart = (
            chart_folder / "swimmer_progress_chart.png"
        )
        event_best_chart = (
            chart_folder / "event_best_times_chart.png"
        )

        create_swimmer_progress_chart(
            df,
            progress_chart,
        )
        create_event_best_times_chart(
            event_rankings,
            event_best_chart,
        )

        chart_files = [
            progress_chart,
            event_best_chart,
        ]

        return {
            "success": True,
            "message": "Analysis completed successfully.",
            "files": {
                "swimmer_summary": swimmer_summary_file,
                "event_rankings": event_rankings_file,
                "coach_summary": coach_summary_file,
                "charts": chart_files,
            },
            "stats": {
                "swimmers_analyzed": int(
                    df["swimmer_name"].nunique()
                ),
                "events_analyzed": int(
                    df["event"].nunique()
                ),
                "charts_generated": len(chart_files),
            },
        }

    except PermissionError:
        return {
            "success": False,
            "message": (
                "Analysis output could not be saved. "
                "One of the output files may be open."
            ),
            "files": {},
            "stats": {},
        }

    except Exception as error:
        return {
            "success": False,
            "message": f"Unexpected analysis error: {error}",
            "files": {},
            "stats": {},
        }