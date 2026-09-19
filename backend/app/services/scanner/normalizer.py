"""Turn a raw OSV.dev vulnerability record into the fields we store.

Kept deliberately simple for the MVP: severity comes straight from
`database_specific.severity` when the advisory provides it (most
GHSA-sourced entries do); fixed-version resolution takes the first `fixed`
event found for the affected package rather than doing full version-range
reasoning (that belongs to the fixer module later, which needs it to be
correct, not just informative).
"""
import re

from app.services.scanner.manifest_parser import PYPI_ECOSYSTEM, ParsedDependency


def _normalize_package_name(name: str, ecosystem: str) -> str:
    if ecosystem == PYPI_ECOSYSTEM:
        # PEP 503 normalization -- OSV stores PyPI names lowercased, while
        # manifests typically use the package's PyPI display casing
        # ("PyYAML" vs "pyyaml").
        return re.sub(r"[-_.]+", "-", name).lower()
    return name.lower()


def extract_summary(vuln: dict) -> str:
    summary = vuln.get("summary")
    if summary:
        return summary[:2048]
    details = vuln.get("details") or "No summary provided by OSV.dev."
    return details[:2048]


def extract_severity(vuln: dict) -> str | None:
    database_specific = vuln.get("database_specific") or {}
    severity = database_specific.get("severity")
    if isinstance(severity, str):
        return severity.upper()
    return None


def extract_cvss_score(vuln: dict) -> float | None:
    for entry in vuln.get("severity") or []:
        score = entry.get("score")
        # CVSS entries are vector strings ("CVSS:3.1/AV:N/...") not numbers;
        # OSV doesn't provide a parsed numeric base score, and we don't
        # implement CVSS vector parsing for the MVP -- severity (above) is
        # the field actually used for prioritization.
        if isinstance(score, (int, float)):
            return float(score)
    return None


def extract_aliases(vuln: dict) -> list[str]:
    return [a for a in (vuln.get("aliases") or []) if isinstance(a, str)]


def extract_fixed_version(vuln: dict, dep: ParsedDependency) -> str | None:
    target_name = _normalize_package_name(dep.name, dep.ecosystem)
    for affected in vuln.get("affected") or []:
        package = affected.get("package") or {}
        package_name = package.get("name", "")
        if package.get("ecosystem") != dep.ecosystem or _normalize_package_name(package_name, dep.ecosystem) != target_name:
            continue
        for version_range in affected.get("ranges") or []:
            for event in version_range.get("events") or []:
                fixed = event.get("fixed")
                if fixed:
                    return fixed
    return None
