"""Scan orchestration: manifest discovery -> OSV lookup -> persisted results.

Runs synchronously within the request for the MVP -- these are I/O-bound
network calls (GitHub Contents API, OSV.dev) that finish in a few seconds
for a typical repo, not the minutes-long work the sandbox test runner will
need later. A background job queue is worth adding once that milestone
(Docker sandbox execution) actually needs one; building it now for this
would be speculative.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.dependency import Dependency
from app.models.reachability import ReachabilityResult, ReachabilityStatus
from app.models.repository import Repository
from app.models.scan import Scan, ScanStatus
from app.models.vulnerability import Vulnerability
from app.services.github.client import GitHubClient
from app.services.reachability.service import analyze_reachability
from app.services.scanner.manifest_parser import (
    ParsedDependency,
    parse_npm_lockfile,
    parse_package_json,
    parse_requirements_txt,
)
from app.services.scanner.normalizer import (
    extract_aliases,
    extract_cvss_score,
    extract_fixed_version,
    extract_severity,
    extract_summary,
)
from app.services.scanner.osv_client import OSVClient
from app.services.scanner.priority import compute_priority

# MVP manifest discovery: repo root only, these exact filenames. No
# recursive search, no pyproject.toml/Pipfile/poetry.lock/yarn.lock yet --
# documented scope limit, not an oversight.
PYTHON_MANIFEST = "requirements.txt"
NPM_LOCKFILE = "package-lock.json"
NPM_MANIFEST = "package.json"


async def discover_dependencies(
    github: GitHubClient, access_token: str, repository: Repository
) -> list[ParsedDependency]:
    deps: list[ParsedDependency] = []

    requirements = await github.get_file_contents(access_token, repository.owner, repository.name, PYTHON_MANIFEST)
    if requirements:
        deps.extend(parse_requirements_txt(requirements))

    npm_lock = await github.get_file_contents(access_token, repository.owner, repository.name, NPM_LOCKFILE)
    if npm_lock:
        deps.extend(parse_npm_lockfile(npm_lock))
    else:
        package_json = await github.get_file_contents(access_token, repository.owner, repository.name, NPM_MANIFEST)
        if package_json:
            deps.extend(parse_package_json(package_json))

    return deps


async def run_scan(
    db: Session,
    repository: Repository,
    access_token: str,
    github: GitHubClient,
    osv: OSVClient,
    triggered_by: str = "manual",
) -> Scan:
    scan = Scan(repository_id=repository.id, status=ScanStatus.RUNNING, triggered_by=triggered_by)
    scan.started_at = datetime.now(timezone.utc)
    db.add(scan)
    db.commit()
    db.refresh(scan)

    try:
        parsed_deps = await discover_dependencies(github, access_token, repository)

        dependency_rows: list[Dependency] = []
        for dep in parsed_deps:
            row = Dependency(
                scan_id=scan.id,
                ecosystem=dep.ecosystem,
                name=dep.name,
                version=dep.version,
                manifest_path=dep.manifest_path,
            )
            db.add(row)
            dependency_rows.append(row)
        db.flush()  # assign ids without committing yet

        vulns_by_index = await osv.find_vulnerabilities(parsed_deps) if parsed_deps else {}

        created_vulnerabilities: list[Vulnerability] = []
        for index, vulns in vulns_by_index.items():
            dep = parsed_deps[index]
            dependency_row = dependency_rows[index]
            for vuln in vulns:
                severity = extract_severity(vuln)
                placeholder_status = ReachabilityStatus.UNKNOWN  # refined below, if analysis succeeds
                vulnerability = Vulnerability(
                    scan_id=scan.id,
                    dependency_id=dependency_row.id,
                    osv_id=vuln["id"],
                    summary=extract_summary(vuln),
                    severity=severity,
                    cvss_score=extract_cvss_score(vuln),
                    aliases=extract_aliases(vuln),
                    fixed_version=extract_fixed_version(vuln, dep),
                    raw_osv_data=vuln,
                    priority=compute_priority(severity, placeholder_status),
                )
                vulnerability.reachability_result = ReachabilityResult(
                    status=placeholder_status,
                    confidence=0.0,
                    evidence={},
                    analyzed_at=datetime.now(timezone.utc),
                )
                db.add(vulnerability)
                created_vulnerabilities.append(vulnerability)
        db.flush()

        try:
            await analyze_reachability(
                db,
                created_vulnerabilities,
                access_token,
                github,
                repository.owner,
                repository.name,
                repository.default_branch,
            )
        except Exception:
            # Reachability analysis is best-effort: if it fails (archive
            # too large, empty repo, transient GitHub error, ...) the
            # vulnerabilities found are still real and stay visible at
            # UNKNOWN reachability rather than failing the whole scan.
            pass

        scan.status = ScanStatus.COMPLETED
        scan.completed_at = datetime.now(timezone.utc)
        repository.last_scanned_at = scan.completed_at
        db.commit()
    except Exception as exc:
        db.rollback()
        scan.status = ScanStatus.FAILED
        scan.error_message = str(exc)[:2048]
        scan.completed_at = datetime.now(timezone.utc)
        db.commit()

    db.refresh(scan)
    return scan
