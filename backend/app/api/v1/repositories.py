from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, get_github_client
from app.core.security import decrypt_token
from app.models.repository import Repository
from app.models.user import User
from app.schemas.repository import AvailableGitHubRepo, RepositoryConnectRequest, RepositoryRead
from app.services.github.client import GitHubClient
from app.services.github.errors import GitHubApiError

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.get("", response_model=list[RepositoryRead])
def list_connected_repositories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(Repository).filter(Repository.user_id == current_user.id).order_by(Repository.id).all()


@router.get("/{repository_id}", response_model=RepositoryRead)
def get_repository(
    repository_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repository = (
        db.query(Repository)
        .filter(Repository.id == repository_id, Repository.user_id == current_user.id)
        .one_or_none()
    )
    if repository is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Repository not found")
    return repository


@router.get("/github/available", response_model=list[AvailableGitHubRepo])
async def list_available_github_repositories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    github: GitHubClient = Depends(get_github_client),
):
    connected_ids = {
        row.github_repo_id
        for row in db.query(Repository.github_repo_id).filter(Repository.user_id == current_user.id)
    }
    try:
        access_token = decrypt_token(current_user.access_token_encrypted)
        github_repos = await github.list_repositories(access_token)
    except GitHubApiError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    return [
        AvailableGitHubRepo(
            github_repo_id=repo.github_repo_id,
            owner=repo.owner,
            name=repo.name,
            default_branch=repo.default_branch,
            private=repo.private,
            already_connected=repo.github_repo_id in connected_ids,
        )
        for repo in github_repos
    ]


@router.post("", response_model=RepositoryRead, status_code=status.HTTP_201_CREATED)
async def connect_repository(
    body: RepositoryConnectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    github: GitHubClient = Depends(get_github_client),
):
    existing = (
        db.query(Repository)
        .filter(Repository.user_id == current_user.id, Repository.github_repo_id == body.github_repo_id)
        .one_or_none()
    )
    if existing is not None:
        return existing

    try:
        access_token = decrypt_token(current_user.access_token_encrypted)
        github_repo = await github.get_repository(access_token, body.github_repo_id)
    except GitHubApiError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    repository = Repository(
        user_id=current_user.id,
        github_repo_id=github_repo.github_repo_id,
        owner=github_repo.owner,
        name=github_repo.name,
        default_branch=github_repo.default_branch,
    )
    db.add(repository)
    db.commit()
    db.refresh(repository)
    return repository


@router.delete("/{repository_id}", status_code=status.HTTP_204_NO_CONTENT)
def disconnect_repository(
    repository_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repository = (
        db.query(Repository)
        .filter(Repository.id == repository_id, Repository.user_id == current_user.id)
        .one_or_none()
    )
    if repository is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Repository not found")
    db.delete(repository)
    db.commit()
