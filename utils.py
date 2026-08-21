from pathlib import Path
from datetime import datetime


def create_required_folders(*folders):
    """Create project folders if they do not already exist."""
    for folder in folders:
        Path(folder).mkdir(parents=True, exist_ok=True)


def check_file_exists(file_path):
    """Return True if a file exists and is actually a file."""
    path = Path(file_path)
    return path.exists() and path.is_file()


def generate_timestamp():
    """Return a timestamp string for filenames and logs."""
    return datetime.now().strftime("%Y-%m-%d_%H%M%S")


def print_section_header(title):
    """Print a formatted section title in the terminal."""
    print()
    print("=" * 50)
    print(title.upper())
    print("=" * 50)