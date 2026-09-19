"""Orchestrates reachability analysis for a scan's vulnerabilities.

Downloads the repository archive once, extracts source files once per
ecosystem, then reuses one finding per (ecosystem, package) across every
vulnerability that shares that dependency -- most repos have several
advisories against the same package, and there's no reason to re-parse
the same source tree for each one.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.vulnerability import Vulnerability
from app.services.github.client import GitHubClient
from app.services.reachability.finding import ReachabilityFinding
from app.services.reachability.node_analyzer import analyze_node_usage
from app.services.reachability.python_analyzer import analyze_python_usage
from app.services.reachability.repo_fetcher import extract_source_files
from app.services.scanner.manifest_parser import NPM_ECOSYSTEM, PYPI_ECOSYSTEM
from app.services.scanner.priority import compute_priority


async def analyze_reachability(
    db: Session,
    vulnerabilities: list[Vulnerability],
    access_token: str,
    github: GitHubClient,
    owner: str,
    repo: str,
    ref: str,
) -> None:
    if not vulnerabilities:
        return

    archive_bytes = await github.download_repository_archive(access_token, owner, repo, ref)
    py_files = extract_source_files(archive_bytes, PYPI_ECOSYSTEM)
    js_files = extract_source_files(archive_bytes, NPM_ECOSYSTEM)

    findings_cache: dict[tuple[str, str], ReachabilityFinding] = {}
    now = datetime.now(timezone.utc)

    for vulnerability in vulnerabilities:
        dependency = vulnerability.dependency
        cache_key = (dependency.ecosystem, dependency.name)

        if cache_key not in findings_cache:
            if dependency.ecosystem == PYPI_ECOSYSTEM:
                findings_cache[cache_key] = analyze_python_usage(py_files, dependency.name)
            elif dependency.ecosystem == NPM_ECOSYSTEM:
                findings_cache[cache_key] = analyze_node_usage(js_files, dependency.name)
            else:
                findings_cache[cache_key] = ReachabilityFinding(
                    status=vulnerability.reachability_result.status, confidence=0.0, evidence={}
                )

        finding = findings_cache[cache_key]
        result = vulnerability.reachability_result
        result.status = finding.status
        result.confidence = finding.confidence
        result.evidence = finding.evidence
        result.analyzed_at = now
        vulnerability.priority = compute_priority(vulnerability.severity, finding.status)
