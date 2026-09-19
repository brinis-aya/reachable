"""Validates a Fix's branch by actually running the project's test suite
in the sandbox, then keeps or reverts it -- this is the step that makes
Reachable different from a plain auto-updater: nothing is kept, and no PR
is opened, without a real test run backing that decision.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.fix import Fix, FixStatus
from app.models.pull_request import PullRequest
from app.models.repository import Repository
from app.models.test_run import TestRun, TestRunStatus
from app.services.github.client import GitHubClient
from app.services.github.errors import GitHubApiError
from app.services.sandbox.docker_runner import run_sandboxed_test

MAX_STORED_LOG_CHARS = 100_000
MAX_FAILURE_REASON_CHARS = 2000


async def validate_and_finalize_fix(
    db: Session,
    fix: Fix,
    ecosystem: str,
    repository: Repository,
    access_token: str,
    github: GitHubClient,
    settings: Settings,
) -> Fix:
    fix.status = FixStatus.TESTING
    db.commit()

    started_at = datetime.now(timezone.utc)
    try:
        archive_bytes = await github.download_repository_archive(
            access_token, repository.owner, repository.name, fix.branch_name
        )
        result = run_sandboxed_test(settings, ecosystem, archive_bytes)
    except GitHubApiError as exc:
        result_status, result_logs = TestRunStatus.ERROR, f"Could not fetch branch for testing: {exc}"
    else:
        result_status, result_logs = result.status, result.logs

    test_run = TestRun(
        fix_id=fix.id,
        status=result_status,
        logs=result_logs[:MAX_STORED_LOG_CHARS],
        started_at=started_at,
        completed_at=datetime.now(timezone.utc),
    )
    db.add(test_run)

    if result_status == TestRunStatus.PASSED:
        await _keep_and_open_pr(db, fix, repository, access_token, github)
    else:
        await _revert(db, fix, repository, access_token, github, result_logs)

    db.commit()
    db.refresh(fix)
    return fix


async def _keep_and_open_pr(
    db: Session, fix: Fix, repository: Repository, access_token: str, github: GitHubClient
) -> None:
    body = (
        f"Bumps `{fix.from_version}` to `{fix.to_version}`.\n\n"
        "This fix was validated by running the project's own test suite in an "
        "isolated sandbox before this PR was opened -- see the linked scan for "
        "which vulnerabilities this addresses and why they were considered "
        "reachable."
    )
    try:
        pr = await github.create_pull_request(
            access_token,
            repository.owner,
            repository.name,
            title=f"Bump dependency: {fix.from_version} -> {fix.to_version}",
            body=body,
            head_branch=fix.branch_name,
            base_branch=repository.default_branch,
        )
    except GitHubApiError as exc:
        fix.status = FixStatus.PASSED
        fix.failure_reason = f"Tests passed but opening the pull request failed: {exc}"[:MAX_FAILURE_REASON_CHARS]
        return

    db.add(PullRequest(fix_id=fix.id, github_pr_number=pr.number, url=pr.url, status="open"))
    fix.status = FixStatus.PR_CREATED


async def _revert(
    db: Session, fix: Fix, repository: Repository, access_token: str, github: GitHubClient, logs: str
) -> None:
    try:
        await github.delete_branch(access_token, repository.owner, repository.name, fix.branch_name)
        fix.status = FixStatus.REVERTED
    except GitHubApiError as exc:
        # Tests already failed; the branch just couldn't be cleaned up too.
        # Leave it for manual inspection rather than hiding the failure.
        fix.status = FixStatus.FAILED
        logs = f"{logs}\n\n(also failed to delete the branch: {exc})"
    fix.failure_reason = logs[-MAX_FAILURE_REASON_CHARS:]
