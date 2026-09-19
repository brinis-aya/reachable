from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, get_github_client
from app.core.security import decrypt_token
from app.models.fix import Fix
from app.models.repository import Repository
from app.models.scan import Scan
from app.models.user import User
from app.models.vulnerability import Vulnerability
from app.schemas.fix import FixRead
from app.services.fixer.service import FixerError, create_fix
from app.services.github.client import GitHubClient
from app.services.github.errors import GitHubApiError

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


@router.post("/vulnerabilities/{vulnerability_id}/fix", response_model=FixRead, status_code=status.HTTP_201_CREATED)
async def trigger_fix(
    vulnerability_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    github: GitHubClient = Depends(get_github_client),
):
    vulnerability, scan, repository = _get_owned_vulnerability(db, current_user, vulnerability_id)
    access_token = decrypt_token(current_user.access_token_encrypted)
    try:
        return await create_fix(db, vulnerability, scan, repository, access_token, github)
    except FixerError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    except GitHubApiError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc


@router.get("/fixes/{fix_id}", response_model=FixRead)
def get_fix(
    fix_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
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
