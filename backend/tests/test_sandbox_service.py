from datetime import datetime, timezone

import pytest
import respx
from httpx import Response

from app.core.config import Settings
from app.models.fix import Fix, FixStatus
from app.models.repository import Repository
from app.models.test_run import TestRunStatus
from app.services.github.oauth_client import GITHUB_API_BASE, OAuthGitHubClient
from app.services.sandbox import service as sandbox_service
from app.services.sandbox.docker_runner import SandboxResult


def _fix(db_session) -> tuple[Fix, Repository]:
    repository = Repository(user_id=1, github_repo_id=1, owner="octocat", name="demo", default_branch="main")
    db_session.add(repository)
    db_session.commit()
    db_session.refresh(repository)

    fix = Fix(
        vulnerability_id=1,
        scan_id=1,
        branch_name="reachable/fix-pypi-pyyaml-1",
        from_version="5.3.1",
        to_version="5.4",
        status=FixStatus.PENDING,
    )
    db_session.add(fix)
    db_session.commit()
    db_session.refresh(fix)
    return fix, repository


def _github() -> OAuthGitHubClient:
    return OAuthGitHubClient(Settings(github_oauth_client_id="x", github_oauth_client_secret="y"))


@respx.mock
async def test_passed_test_run_opens_pull_request(db_session, monkeypatch):
    fix, repository = _fix(db_session)
    monkeypatch.setattr(
        sandbox_service,
        "run_sandboxed_test",
        lambda settings, ecosystem, archive: SandboxResult(TestRunStatus.PASSED, "all good"),
    )
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/tarball/{fix.branch_name}").mock(
        return_value=Response(200, content=b"fake-archive")
    )
    respx.post(f"{GITHUB_API_BASE}/repos/octocat/demo/pulls").mock(
        return_value=Response(201, json={"number": 7, "html_url": "https://github.com/octocat/demo/pull/7"})
    )

    result = await sandbox_service.validate_and_finalize_fix(
        db_session, fix, "PyPI", repository, "gho_abc", _github(), Settings()
    )

    assert result.status == FixStatus.PR_CREATED
    assert result.pull_request.github_pr_number == 7
    assert result.test_run.status == TestRunStatus.PASSED


@respx.mock
async def test_failed_test_run_reverts_branch(db_session, monkeypatch):
    fix, repository = _fix(db_session)
    monkeypatch.setattr(
        sandbox_service,
        "run_sandboxed_test",
        lambda settings, ecosystem, archive: SandboxResult(TestRunStatus.FAILED, "pytest: 1 failed"),
    )
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/tarball/{fix.branch_name}").mock(
        return_value=Response(200, content=b"fake-archive")
    )
    delete_route = respx.delete(f"{GITHUB_API_BASE}/repos/octocat/demo/git/refs/heads/{fix.branch_name}").mock(
        return_value=Response(204)
    )

    result = await sandbox_service.validate_and_finalize_fix(
        db_session, fix, "PyPI", repository, "gho_abc", _github(), Settings()
    )

    assert result.status == FixStatus.REVERTED
    assert "pytest: 1 failed" in result.failure_reason
    assert delete_route.called


@respx.mock
async def test_pr_creation_failure_leaves_fix_passed_not_reverted(db_session, monkeypatch):
    # Tests passed -- the fix branch is genuinely good. A GitHub hiccup
    # opening the PR shouldn't make us pretend the fix failed.
    fix, repository = _fix(db_session)
    monkeypatch.setattr(
        sandbox_service,
        "run_sandboxed_test",
        lambda settings, ecosystem, archive: SandboxResult(TestRunStatus.PASSED, "all good"),
    )
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/tarball/{fix.branch_name}").mock(
        return_value=Response(200, content=b"fake-archive")
    )
    respx.post(f"{GITHUB_API_BASE}/repos/octocat/demo/pulls").mock(return_value=Response(422))

    result = await sandbox_service.validate_and_finalize_fix(
        db_session, fix, "PyPI", repository, "gho_abc", _github(), Settings()
    )

    assert result.status == FixStatus.PASSED
    assert "pull request" in result.failure_reason.lower()
