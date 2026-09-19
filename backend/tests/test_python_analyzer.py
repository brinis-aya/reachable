from app.models.reachability import ReachabilityStatus
from app.services.reachability.python_analyzer import analyze_python_usage
from app.services.reachability.repo_fetcher import SourceFile


def test_reachable_when_imported_and_called():
    files = [SourceFile("app.py", "import yaml\n\nyaml.load(x)\n")]
    finding = analyze_python_usage(files, "PyYAML")

    assert finding.status == ReachabilityStatus.REACHABLE
    assert finding.evidence["imported_in"] == ["app.py"]
    assert finding.evidence["called_in"] == ["app.py"]


def test_unknown_when_imported_but_not_called():
    files = [SourceFile("app.py", "import yaml\n")]
    finding = analyze_python_usage(files, "PyYAML")

    assert finding.status == ReachabilityStatus.UNKNOWN
    assert finding.evidence["imported_in"] == ["app.py"]
    assert finding.evidence["called_in"] == []


def test_not_reachable_when_never_imported_with_confident_name():
    files = [SourceFile("app.py", "print('hello')\n")]
    finding = analyze_python_usage(files, "requests")

    assert finding.status == ReachabilityStatus.NOT_REACHABLE
    assert finding.confidence > 0


def test_unknown_not_not_reachable_for_low_confidence_name_guess():
    # "django-rest-framework" isn't in the override table and its
    # hyphen-to-underscore guess is very unlikely to be the real import
    # name -- a miss here must not be reported as a confident negative.
    files = [SourceFile("app.py", "print('hello')\n")]
    finding = analyze_python_usage(files, "django-rest-framework")

    assert finding.status == ReachabilityStatus.UNKNOWN
    assert finding.evidence["import_name_confident"] is False


def test_handles_aliased_import():
    files = [SourceFile("app.py", "import yaml as y\n\ny.safe_load(x)\n")]
    finding = analyze_python_usage(files, "PyYAML")

    assert finding.status == ReachabilityStatus.REACHABLE


def test_handles_from_import():
    files = [SourceFile("app.py", "from yaml import load\n\nload(x)\n")]
    finding = analyze_python_usage(files, "PyYAML")

    assert finding.status == ReachabilityStatus.REACHABLE


def test_syntax_error_file_is_skipped_not_crashed():
    files = [SourceFile("broken.py", "def f(:\n"), SourceFile("app.py", "import yaml\nyaml.load(x)\n")]
    finding = analyze_python_usage(files, "PyYAML")

    assert finding.status == ReachabilityStatus.REACHABLE
