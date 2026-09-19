from app.services.scanner.manifest_parser import ParsedDependency
from app.services.scanner.normalizer import (
    extract_aliases,
    extract_fixed_version,
    extract_severity,
    extract_summary,
)


def test_extract_fixed_version_matches_lowercased_pypi_name():
    # Regression test: OSV stores PyPI package names PEP-503-normalized
    # (lowercase), while requirements.txt typically uses PyPI's display
    # casing ("PyYAML"). A naive exact-string match silently finds nothing.
    dep = ParsedDependency("PyPI", "PyYAML", "5.3.1", "requirements.txt")
    vuln = {
        "affected": [
            {
                "package": {"name": "pyyaml", "ecosystem": "PyPI"},
                "ranges": [{"type": "ECOSYSTEM", "events": [{"introduced": "0"}, {"fixed": "5.4"}]}],
            }
        ]
    }

    assert extract_fixed_version(vuln, dep) == "5.4"


def test_extract_fixed_version_returns_none_for_unrelated_package():
    dep = ParsedDependency("npm", "lodash", "4.17.15", "package-lock.json")
    vuln = {"affected": [{"package": {"name": "minimist", "ecosystem": "npm"}, "ranges": []}]}

    assert extract_fixed_version(vuln, dep) is None


def test_extract_severity_prefers_database_specific():
    vuln = {"database_specific": {"severity": "critical"}}
    assert extract_severity(vuln) == "CRITICAL"
    assert extract_severity({}) is None


def test_extract_summary_falls_back_to_details():
    assert extract_summary({"summary": "Short summary"}) == "Short summary"
    assert extract_summary({"details": "Longer details text"}) == "Longer details text"
    assert extract_summary({}) == "No summary provided by OSV.dev."


def test_extract_aliases_filters_non_strings():
    assert extract_aliases({"aliases": ["CVE-2020-1", 123, None]}) == ["CVE-2020-1"]
