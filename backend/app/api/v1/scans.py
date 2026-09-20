from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, get_github_client, get_osv_client
from app.core.config import Settings, get_settings
from app.core.security import decrypt_token
from app.models.fix import Fix
from app.models.repository import Repository
from app.models.report import Report
from app.models.scan import Scan
from app.models.user import User
from app.models.vulnerability import Priority, Vulnerability
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.report import ReportRead
from app.schemas.scan import ScanRead
from app.schemas.vulnerability import VulnerabilityRead
from app.services.ai.chat import chat_reply
from app.services.ai.report_generator import generate_report
from app.services.github.client import GitHubClient
from app.services.github.errors import GitHubApiError
from app.services.scanner.osv_client import OSVClient
from app.services.scanner.service import run_scan

router = APIRouter(tags=["scans"])


def _get_owned_repository(db: Session, current_user: User, repository_id: int) -> Repository:
    repository = (
        db.query(Repository)
        .filter(Repository.id == repository_id, Repository.user_id == current_user.id)
        .one_or_none()
    )
    if repository is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Repository not found")
    return repository


def _get_owned_scan(db: Session, current_user: User, scan_id: int) -> Scan:
    scan = (
        db.query(Scan)
        .join(Repository, Scan.repository_id == Repository.id)
        .filter(Scan.id == scan_id, Repository.user_id == current_user.id)
        .one_or_none()
    )
    if scan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found")
    return scan


@router.post("/repositories/{repository_id}/scans", response_model=ScanRead, status_code=status.HTTP_201_CREATED)
async def trigger_scan(
    repository_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    github: GitHubClient = Depends(get_github_client),
    osv: OSVClient = Depends(get_osv_client),
):
    repository = _get_owned_repository(db, current_user, repository_id)
    try:
        access_token = decrypt_token(current_user.access_token_encrypted)
        scan = await run_scan(db, repository, access_token, github, osv)
    except GitHubApiError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
    return scan


@router.get("/repositories/{repository_id}/scans", response_model=list[ScanRead])
def list_scans(
    repository_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repository = _get_owned_repository(db, current_user, repository_id)
    return db.query(Scan).filter(Scan.repository_id == repository.id).order_by(Scan.id.desc()).all()


@router.get("/scans/{scan_id}", response_model=ScanRead)
def get_scan(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _get_owned_scan(db, current_user, scan_id)


@router.get("/scans/{scan_id}/vulnerabilities", response_model=list[VulnerabilityRead])
def list_vulnerabilities(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scan = _get_owned_scan(db, current_user, scan_id)
    vulnerabilities = db.query(Vulnerability).filter(Vulnerability.scan_id == scan.id).order_by(Vulnerability.id).all()

    priority_rank = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}
    return sorted(vulnerabilities, key=lambda v: priority_rank[v.priority])


@router.get("/scans/{scan_id}/report", response_model=ReportRead)
async def get_report(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    scan = _get_owned_scan(db, current_user, scan_id)

    existing = db.query(Report).filter(Report.scan_id == scan.id).one_or_none()
    if existing is not None:
        return existing

    if not settings.gemini_api_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "AI report generation is not configured")

    vulnerabilities = db.query(Vulnerability).filter(Vulnerability.scan_id == scan.id).all()
    fixes = db.query(Fix).filter(Fix.scan_id == scan.id).all()

    try:
        content = await generate_report(settings, scan, vulnerabilities, fixes)
    except Exception as exc:  # noqa: BLE001 -- surface as a clean 502, not a stack trace
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Report generation failed: {exc}") from exc

    report = Report(
        scan_id=scan.id,
        content=content,
        generated_at=datetime.now(timezone.utc),
        model_used=settings.ai_report_model,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


@router.post("/scans/{scan_id}/chat", response_model=ChatResponse)
async def chat_about_scan(
    scan_id: int,
    body: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    scan = _get_owned_scan(db, current_user, scan_id)

    if not settings.gemini_api_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "AI chat is not configured")

    vulnerabilities = db.query(Vulnerability).filter(Vulnerability.scan_id == scan.id).all()
    fixes = db.query(Fix).filter(Fix.scan_id == scan.id).all()

    try:
        reply = await chat_reply(
            settings, scan, vulnerabilities, fixes, [m.model_dump() for m in body.history], body.message
        )
    except Exception as exc:  # noqa: BLE001 -- surface as a clean 502, not a stack trace
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Chat failed: {exc}") from exc

    return ChatResponse(reply=reply)
