import logging
from pathlib import Path

from utils import generate_timestamp


def setup_logger(log_folder):
    """
    Configure and return the application logger.

    Creates a timestamped log file inside the provided log folder and
    records INFO-level and higher messages to both the file and terminal.
    """
    log_folder = Path(log_folder)
    log_folder.mkdir(parents=True, exist_ok=True)

    log_file = log_folder / f"pipeline_{generate_timestamp()}.log"

    logger = logging.getLogger("swim_data_pipeline")
    logger.setLevel(logging.INFO)

    # Prevent duplicate log messages if setup_logger() is called again.
    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s"
    )

    file_handler = logging.FileHandler(
        log_file,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    logger.propagate = False

    logger.info("Swim Data Pipeline logger initialized")

    return logger, log_file