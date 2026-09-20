from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, get_github_client
from app.core.config import Settings, get_settings
from app.core.security import decrypt_token
from app.models.fix import Fix
from app.models.repository import Repository
from app.models.scan import Scan
from app.models.test_run import TestRun
from app.models.user import User
from app.models.vulnerability import Vulnerability
from app.schemas.fix import FixHistoryEntry, FixRead
from app.schemas.test_run import TestRunRead
from app.services.fixer.service import FixerError, create_fix
from app.services.github.client import GitHubClient
from app.services.github.errors import GitHubApiError
from app.services.sandbox.service import validate_and_finalize_fix

router = APIRouter(tags=["fixes"])


def _get_owned_vulnerability(db: Session, current_user: User, vulnerability_id: int) -> tuple[Vulnerability, Scan, Repository]:
    row = (
        db.query(Vulnerability, Scan, Repository)
        .join(Scan, Vulnerability.scan_id == Scan.id)
        .join(Repository, Scan.repository_id == Repository.id)
        .filter(Vulnerability.id == vulnerability_id, Repository.user_id == current_user.id)
        .one_or_none()
    )
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vulnerability not found")
    return row


def _get_owned_repository(db: Session, current_user: User, repository_id: int) -> Repository:
    repository = (
        db.query(Repository)
        .filter(Repository.id == repository_id, Repository.user_id == current_user.id)
        .one_or_none()
    )
    if repository is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Repository not found")
    return repository


def _get_owned_fix(db: Session, current_user: User, fix_id: int) -> Fix:
    fix = (
        db.query(Fix)
        .join(Scan, Fix.scan_id == Scan.id)
        .join(Repository, Scan.repository_id == Repository.id)
        .filter(Fix.id == fix_id, Repository.user_id == current_user.id)
        .one_or_none()
    )
    if fix is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Fix not found")
    return fix


@router.post("/vulnerabilities/{vulnerability_id}/fix", response_model=FixRead, status_code=status.HTTP_201_CREATED)
async def trigger_fix(
    vulnerability_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    github: GitHubClient = Depends(get_github_client),
    settings: Settings = Depends(get_settings),
):
    vulnerability, scan, repository = _get_owned_vulnerability(db, current_user, vulnerability_id)
    access_token = decrypt_token(current_user.access_token_encrypted)
    ecosystem = vulnerability.dependency.ecosystem

    try:
        fix = await create_fix(db, vulnerability, scan, repository, access_token, github)
    except FixerError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    except GitHubApiError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    # Validate in the sandbox before this call returns: a Fix without a
    # test result attached to it yet isn't the actual product behavior,
    # it's just an intermediate state on the way there. A sandbox failure
    # here still returns 201 -- the Fix was created, its status (REVERTED/
    # FAILED) and failure_reason just reflect what happened next.
    fix = await validate_and_finalize_fix(db, fix, ecosystem, repository, access_token, github, settings)
    return fix


@router.get("/fixes/{fix_id}", response_model=FixRead)
def get_fix(
    fix_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_owned_fix(db, current_user, fix_id)


@router.get("/fixes/{fix_id}/test-run", response_model=TestRunRead)
def get_fix_test_run(
    fix_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fix = _get_owned_fix(db, current_user, fix_id)
    test_run = db.query(TestRun).filter(TestRun.fix_id == fix.id).one_or_none()
    if test_run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No test run yet for this fix")
    return test_run


@router.get("/repositories/{repository_id}/fixes", response_model=list[FixHistoryEntry])
def list_repository_fixes(
    repository_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repository = _get_owned_repository(db, current_user, repository_id)
    fixes = (
        db.query(Fix)
        .join(Scan, Fix.scan_id == Scan.id)
        .filter(Scan.repository_id == repository.id)
        .order_by(Fix.id.desc())
        .all()
    )
    for fix in fixes:
        fix.dependency_name = fix.vulnerability.dependency.name
        fix.osv_id = fix.vulnerability.osv_id
    return fixes
