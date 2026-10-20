"""Phase 5E: Test Analyzer failure handling without modifying the application.

Place this file in tests/ and run:
    python -m pytest tests/test_phase5e_analyzer_failure.py -v

The tests execute the actual Analyzer-handling block extracted from app.py,
using a simulated Analyzer result. No real output files are changed.
"""

import ast
from pathlib import Path
from unittest.mock import Mock


APP_FILE = Path(__file__).resolve().parents[1] / "app.py"


def load_analyzer_handling_block():
    """Find and compile the Analyzer block guarded by successful validation."""
    source = APP_FILE.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(APP_FILE))

    matches = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.If):
            continue

        condition = ast.unparse(node.test)
        if not (
            "validator_result['success']" in condition
            and "validator_result['stats']['valid_rows'] > 0" in condition
        ):
            continue

        if any(
            isinstance(child, ast.Call)
            and isinstance(child.func, ast.Name)
            and child.func.id == "analyze_results"
            for statement in node.body
            for child in ast.walk(statement)
        ):
            matches.append(node)

    assert len(matches) == 1, (
        "Expected exactly one Analyzer block guarded by valid rows. "
        "Check app.py for duplicated or misplaced Analyzer code."
    )

    isolated = ast.Module(body=[matches[0]], type_ignores=[])
    ast.fix_missing_locations(isolated)
    return compile(isolated, str(APP_FILE), "exec")


def run_with_fake_validator(*, valid_rows, validator_success, analyzer_result):
    analyzer = Mock(return_value=analyzer_result)
    st = Mock()
    st.session_state = {}

    context = {
        "validator_result": {
            "success": validator_success,
            "stats": {"valid_rows": valid_rows},
            "files": {"valid_file": Path("fake_valid_swim_data.xlsx")},
        },
        "valid_file": Path("fake_valid_swim_data.xlsx"),
        "run_folder": Path("fake_run_folder"),
        "analyze_results": analyzer,
        "st": st,
    }

    exec(load_analyzer_handling_block(), context)
    return analyzer, st


def test_analyzer_failure_shows_error_without_dashboard_results():
    analyzer, st = run_with_fake_validator(
        valid_rows=1,
        validator_success=True,
        analyzer_result={
            "success": False,
            "message": "Simulated Analyzer failure",
            "files": {},
            "stats": {},
        },
    )

    analyzer.assert_called_once_with(
        Path("fake_valid_swim_data.xlsx"),
        Path("fake_run_folder") / "analysis",
        Path("fake_run_folder") / "charts",
    )
    st.error.assert_called_once_with("Simulated Analyzer failure")
    st.success.assert_not_called()
    assert "swimmer_summary" not in st.session_state
    assert "valid_records" not in st.session_state


def test_all_invalid_records_skip_analyzer():
    analyzer, st = run_with_fake_validator(
        valid_rows=0,
        validator_success=True,
        analyzer_result={"success": False, "message": "Unused"},
    )

    analyzer.assert_not_called()
    st.error.assert_not_called()
    assert "swimmer_summary" not in st.session_state


def test_validator_failure_skips_analyzer():
    analyzer, st = run_with_fake_validator(
        valid_rows=0,
        validator_success=False,
        analyzer_result={"success": False, "message": "Unused"},
    )

    analyzer.assert_not_called()
    st.error.assert_not_called()
    assert "swimmer_summary" not in st.session_state


def test_analyzer_success_check_is_guarded_and_not_duplicated():
    """Prevent the unguarded analyzer_result NameError from returning."""
    tree = ast.parse(APP_FILE.read_text(encoding="utf-8"))
    checks = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.If)
        and ast.unparse(node.test) == "analyzer_result['success']"
    ]
    assert len(checks) == 1, "Analyzer success must be checked exactly once."

    guards = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.If)
        and "validator_result['success']" in ast.unparse(node.test)
        and "validator_result['stats']['valid_rows'] > 0"
        in ast.unparse(node.test)
    ]
    assert len(guards) == 1
    assert any(
        descendant is checks[0]
        for statement in guards[0].body
        for descendant in ast.walk(statement)
    ), "The Analyzer success check must be inside the valid-records guard."
