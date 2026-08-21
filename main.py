from analyzer import analyze_results
from configs import (
    INPUT_FOLDER,
    STANDARDIZED_OUTPUT_FOLDER,
    VALIDATION_OUTPUT_FOLDER,
    ANALYSIS_OUTPUT_FOLDER,
    CHART_OUTPUT_FOLDER,
    LOG_OUTPUT_FOLDER,
    AUDIT_FILE_NAME,
    VALID_FILE_NAME,
)
from logger_setup import setup_logger
from standardizer import standardize_files
from utils import create_required_folders, print_section_header
from validator import validate_file


def display_main_menu():
    """Display the main application menu."""
    print()
    print("=" * 50)
    print("              SWIM DATA PIPELINE")
    print("=" * 50)
    print()
    print("1. Standardize coach files")
    print("2. Validate standardized data")
    print("3. Analyze validated data")
    print("4. Run complete pipeline")
    print("5. View output locations")
    print("6. Exit")


def get_menu_choice():
    """Ask until the user enters a valid menu choice."""
    while True:
        choice = input("Enter your choice: ").strip()

        if choice in {"1", "2", "3", "4", "5", "6"}:
            return choice

        print("Invalid choice. Please enter a number from 1 to 6.")


def print_standardizer_summary(result):
    """Display a standardization result summary."""
    print()
    print(result["message"])

    if not result["success"]:
        return

    stats = result["stats"]
    files = result["files"]

    print(f"Files processed : {stats['files_processed']}")
    print(f"Rows processed  : {stats['rows_processed']}")
    print(f"Warnings        : {stats['warnings']}")
    print()
    print(f"Standardized file: {files['standardized_file']}")
    print(f"Audit file       : {files['audit_file']}")
    print(f"Warning file     : {files['warning_file']}")


def print_validator_summary(result):
    """Display a validation result summary."""
    print()
    print(result["message"])

    if not result["success"]:
        return

    stats = result["stats"]
    files = result["files"]

    print(f"Rows checked  : {stats['rows_checked']}")
    print(f"Valid rows    : {stats['valid_rows']}")
    print(f"Invalid rows  : {stats['invalid_rows']}")
    print(f"Warnings      : {stats['warnings']}")
    print()
    print(f"Valid file        : {files['valid_file']}")
    print(f"Invalid file      : {files['invalid_file']}")
    print(f"Validation report : {files['validation_report']}")


def print_analyzer_summary(result):
    """Display an analysis result summary."""
    print()
    print(result["message"])

    if not result["success"]:
        return

    stats = result["stats"]
    files = result["files"]

    print(f"Swimmers analyzed : {stats['swimmers_analyzed']}")
    print(f"Events analyzed   : {stats['events_analyzed']}")
    print(f"Charts generated  : {stats['charts_generated']}")
    print()
    print(f"Swimmer summary : {files['swimmer_summary']}")
    print(f"Event rankings  : {files['event_rankings']}")
    print(f"Coach summary   : {files['coach_summary']}")
    print(f"Charts folder   : {CHART_OUTPUT_FOLDER}")


def run_standardizer(logger):
    """Run the Standardizer as a standalone menu operation."""
    print_section_header("Standardizing Coach Files")
    logger.info("Standardization started")

    result = standardize_files(
        INPUT_FOLDER,
        STANDARDIZED_OUTPUT_FOLDER,
    )

    print_standardizer_summary(result)

    if result["success"]:
        stats = result["stats"]
        logger.info("Standardization completed")
        logger.info("Files processed: %s", stats["files_processed"])
        logger.info("Rows processed: %s", stats["rows_processed"])
        logger.info("Standardization warnings: %s", stats["warnings"])
    else:
        logger.error("Standardization failed: %s", result["message"])

    return result


def run_validator(logger, input_file=None):
    """
    Run the Validator as a standalone menu operation.

    If input_file is not supplied, use the expected Standardizer audit file.
    """
    print_section_header("Validating Standardized Data")
    logger.info("Validation started")

    if input_file is None:
        input_file = (
            STANDARDIZED_OUTPUT_FOLDER
            / AUDIT_FILE_NAME
            )

    result = validate_file(
        input_file,
        VALIDATION_OUTPUT_FOLDER,
    )

    print_validator_summary(result)

    if result["success"]:
        stats = result["stats"]
        logger.info("Validation completed")
        logger.info("Rows checked: %s", stats["rows_checked"])
        logger.info("Valid rows: %s", stats["valid_rows"])
        logger.info("Invalid rows: %s", stats["invalid_rows"])
        logger.info("Validation warnings: %s", stats["warnings"])
    else:
        logger.error("Validation failed: %s", result["message"])

    return result


def run_analyzer(logger, validated_file=None):
    """
    Run the Analyzer as a standalone menu operation.

    If validated_file is not supplied, use the expected Validator valid file.
    """
    print_section_header("Analyzing Validated Data")
    logger.info("Analysis started")

    if validated_file is None:
        validated_file = (
            VALIDATION_OUTPUT_FOLDER
            / VALID_FILE_NAME
        )

    result = analyze_results(
        validated_file,
        ANALYSIS_OUTPUT_FOLDER,
        CHART_OUTPUT_FOLDER,
    )

    print_analyzer_summary(result)

    if result["success"]:
        stats = result["stats"]
        logger.info("Analysis completed")
        logger.info(
            "Swimmers analyzed: %s",
            stats["swimmers_analyzed"],
        )
        logger.info(
            "Events analyzed: %s",
            stats["events_analyzed"],
        )
        logger.info(
            "Charts generated: %s",
            stats["charts_generated"],
        )
    else:
        logger.error("Analysis failed: %s", result["message"])

    return result


def run_complete_pipeline(logger):
    """Run Standardizer → Validator → Analyzer with fail-fast behavior."""
    print_section_header("Running Complete Pipeline")
    logger.info("Complete pipeline started")

    print("Step 1 of 3: Standardizing coach files...")
    standardizer_result = standardize_files(
        INPUT_FOLDER,
        STANDARDIZED_OUTPUT_FOLDER,
    )

    if not standardizer_result["success"]:
        print()
        print(standardizer_result["message"])
        print("The pipeline has stopped.")
        logger.error(
            "Pipeline stopped during Standardizer: %s",
            standardizer_result["message"],
        )
        return {
            "success": False,
            "stage": "standardizer",
            "message": standardizer_result["message"],
        }

    print("Standardization completed successfully.")
    logger.info("Standardization completed successfully")

    print()
    print("Step 2 of 3: Validating standardized data...")
    validator_result = validate_file(
        standardizer_result["files"]["audit_file"],
        VALIDATION_OUTPUT_FOLDER,
    )

    if not validator_result["success"]:
        print()
        print(validator_result["message"])
        print("The pipeline has stopped.")
        logger.error(
            "Pipeline stopped during Validator: %s",
            validator_result["message"],
        )
        return {
            "success": False,
            "stage": "validator",
            "message": validator_result["message"],
        }

    print("Validation completed successfully.")
    logger.info("Validation completed successfully")

    if validator_result["stats"]["valid_rows"] == 0:
        message = (
            "Validation completed, but no valid records are "
            "available for analysis."
        )
        print()
        print(message)
        print("The analysis stage was skipped.")
        logger.warning(
            "Pipeline stopped after validation because valid_rows = 0"
        )
        return {
            "success": False,
            "stage": "validation_no_valid_rows",
            "message": message,
        }

    print()
    print("Step 3 of 3: Analyzing valid data...")
    analyzer_result = analyze_results(
        validator_result["files"]["valid_file"],
        ANALYSIS_OUTPUT_FOLDER,
        CHART_OUTPUT_FOLDER,
    )

    if not analyzer_result["success"]:
        print()
        print(analyzer_result["message"])
        print(
            "Standardizer and Validator outputs were kept, "
            "but analysis failed."
        )
        logger.error(
            "Analyzer failed: %s",
            analyzer_result["message"],
        )
        return {
            "success": False,
            "stage": "analyzer",
            "message": analyzer_result["message"],
        }

    print("Analysis completed successfully.")
    logger.info("Analysis completed successfully")

    standardizer_stats = standardizer_result["stats"]
    validator_stats = validator_result["stats"]
    analyzer_stats = analyzer_result["stats"]

    print()
    print("=" * 50)
    print("          PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 50)
    print()
    print(
        f"Files processed     : "
        f"{standardizer_stats['files_processed']}"
    )
    print(
        f"Rows standardized   : "
        f"{standardizer_stats['rows_processed']}"
    )
    print(
        f"Valid rows          : "
        f"{validator_stats['valid_rows']}"
    )
    print(
        f"Invalid rows        : "
        f"{validator_stats['invalid_rows']}"
    )
    print(
        f"Warnings generated  : "
        f"{standardizer_stats['warnings'] + validator_stats['warnings']}"
    )
    print(
        f"Swimmers analyzed   : "
        f"{analyzer_stats['swimmers_analyzed']}"
    )
    print(
        f"Events analyzed     : "
        f"{analyzer_stats['events_analyzed']}"
    )
    print(
        f"Charts generated    : "
        f"{analyzer_stats['charts_generated']}"
    )

    logger.info("Complete pipeline finished successfully")

    return {
        "success": True,
        "stage": "complete",
        "standardizer": standardizer_result,
        "validator": validator_result,
        "analyzer": analyzer_result,
    }


def view_output_locations():
    """Display the main project output folders."""
    print_section_header("Output Locations")

    print(f"Standardized outputs : {STANDARDIZED_OUTPUT_FOLDER}")
    print(f"Validation outputs   : {VALIDATION_OUTPUT_FOLDER}")
    print(f"Analysis outputs     : {ANALYSIS_OUTPUT_FOLDER}")
    print(f"Charts               : {CHART_OUTPUT_FOLDER}")
    print(f"Logs                 : {LOG_OUTPUT_FOLDER}")


def main():
    """Run the Swim Data Pipeline application."""
    create_required_folders(
        INPUT_FOLDER,
        STANDARDIZED_OUTPUT_FOLDER,
        VALIDATION_OUTPUT_FOLDER,
        ANALYSIS_OUTPUT_FOLDER,
        CHART_OUTPUT_FOLDER,
        LOG_OUTPUT_FOLDER,
    )

    logger, log_file = setup_logger(LOG_OUTPUT_FOLDER)
    logger.info("Swim Data Pipeline started")

    while True:
        display_main_menu()
        choice = get_menu_choice()

        if choice == "1":
            run_standardizer(logger)

        elif choice == "2":
            run_validator(logger)

        elif choice == "3":
            run_analyzer(logger)

        elif choice == "4":
            run_complete_pipeline(logger)

        elif choice == "5":
            view_output_locations()

        elif choice == "6":
            print()
            print("Thank you for using the Swim Data Pipeline.")
            print("Program closed.")
            logger.info("Swim Data Pipeline closed normally")
            print(f"Log file: {log_file}")
            break


if __name__ == "__main__":
    main()