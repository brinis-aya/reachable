"""Fix orchestration: resolve a target version, create a branch, patch the
manifest, commit. Always leaves the Fix at PENDING here -- sandbox
validation and the keep/revert/PR decision are a separate step
(app/services/sandbox/service.validate_and_finalize_fix), called right
after this one by the API layer. Kept as two functions because they're
genuinely two concerns (create a candidate vs. decide whether to keep
it), even though the caller always runs them back to back.
"""
import re

from sqlalchemy.orm import Session

from app.models.fix import Fix, FixStatus
from app.models.repository import Repository
from app.models.scan import Scan
from app.models.vulnerability import Vulnerability
from app.services.fixer.manifest_patcher import patch_manifest
from app.services.fixer.version_resolver import resolve_target_version
from app.services.github.client import GitHubClient
from app.services.scanner.manifest_parser import NPM_ECOSYSTEM, PYPI_ECOSYSTEM

# The fix always targets the manifest a developer actually edits, even
# though scanning prefers package-lock.json (for accurate resolved
# versions) when one is present.
PYTHON_FIX_TARGET_MANIFEST = "requirements.txt"
NPM_FIX_TARGET_MANIFEST = "package.json"


class FixerError(Exception):
    pass


def _target_manifest_path(ecosystem: str) -> str:
    if ecosystem == PYPI_ECOSYSTEM:
        return PYTHON_FIX_TARGET_MANIFEST
    if ecosystem == NPM_ECOSYSTEM:
        return NPM_FIX_TARGET_MANIFEST
    raise FixerError(f"Unsupported ecosystem for fixing: {ecosystem}")


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


async def create_fix(
    db: Session,
    vulnerability: Vulnerability,
    scan: Scan,
    repository: Repository,
    access_token: str,
    github: GitHubClient,
) -> Fix:
    dependency = vulnerability.dependency

    sibling_vulnerabilities = (
        db.query(Vulnerability)
        .filter(Vulnerability.scan_id == scan.id, Vulnerability.dependency_id == dependency.id)
        .all()
    )
    fixed_versions = [v.fixed_version for v in sibling_vulnerabilities if v.fixed_version]
    target_version = resolve_target_version(dependency.ecosystem, fixed_versions)
    if target_version is None:
        raise FixerError(f"No known fixed version for {dependency.name} ({dependency.ecosystem})")

    manifest_path = _target_manifest_path(dependency.ecosystem)
    branch_name = f"reachable/fix-{_slugify(dependency.ecosystem)}-{_slugify(dependency.name)}-{scan.id}"

    await github.create_branch(access_token, repository.owner, repository.name, repository.default_branch, branch_name)

    current_content = await github.get_file_contents(access_token, repository.owner, repository.name, manifest_path)
    if current_content is None:
        raise FixerError(f"{manifest_path} not found in {repository.owner}/{repository.name}")

    new_content = patch_manifest(dependency.ecosystem, current_content, dependency.name, target_version)
    if new_content is None:
        raise FixerError(f"Could not locate {dependency.name} in {manifest_path} to patch")

    osv_ids = ", ".join(sorted({v.osv_id for v in sibling_vulnerabilities}))
    commit_message = f"Bump {dependency.name} to {target_version}\n\nFixes: {osv_ids}"
    await github.create_or_update_file(
        access_token, repository.owner, repository.name, branch_name, manifest_path, new_content, commit_message
    )

    fix = Fix(
        vulnerability_id=vulnerability.id,
        scan_id=scan.id,
        branch_name=branch_name,
        from_version=dependency.version,
        to_version=target_version,
        status=FixStatus.PENDING,
    )
    db.add(fix)
    db.commit()
    db.refresh(fix)
    return fix
