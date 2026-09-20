import base64
from datetime import datetime, timezone

import respx
from httpx import Response

from app.core.security import create_session_token, encrypt_token
from app.models.dependency import Dependency
from app.models.reachability import ReachabilityResult, ReachabilityStatus
from app.models.repository import Repository
from app.models.scan import Scan, ScanStatus
from app.models.user import User
from app.models.vulnerability import Priority, Vulnerability
from app.models.test_run import TestRunStatus
from app.services.github.oauth_client import GITHUB_API_BASE
from app.services.sandbox import service as sandbox_service
from app.services.sandbox.docker_runner import SandboxResult


def _b64(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


def _setup_scanned_repo(client, db_session):
    user = User(github_user_id=1, github_login="octocat", access_token_encrypted=encrypt_token("gho_abc"))
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    repository = Repository(user_id=user.id, github_repo_id=100, owner="octocat", name="demo", default_branch="main")
    db_session.add(repository)
    db_session.commit()
    db_session.refresh(repository)

    scan = Scan(repository_id=repository.id, status=ScanStatus.COMPLETED, triggered_by="manual")
    db_session.add(scan)
    db_session.commit()
    db_session.refresh(scan)

    dependency = Dependency(
        scan_id=scan.id, ecosystem="PyPI", name="PyYAML", version="5.3.1", manifest_path="requirements.txt"
    )
    db_session.add(dependency)
    db_session.commit()
    db_session.refresh(dependency)

    vulnerability = Vulnerability(
        scan_id=scan.id,
        dependency_id=dependency.id,
        osv_id="GHSA-8q59-q68h-6hv4",
        summary="Improper Input Validation in PyYAML",
        severity="CRITICAL",
        fixed_version="5.4",
        raw_osv_data={},
        priority=Priority.HIGH,
    )
    db_session.add(vulnerability)
    db_session.commit()
    db_session.refresh(vulnerability)

    db_session.add(
        ReachabilityResult(
            vulnerability_id=vulnerability.id,
            status=ReachabilityStatus.REACHABLE,
            confidence=0.6,
            evidence={},
            analyzed_at=datetime.now(timezone.utc),
        )
    )
    db_session.commit()

    client.cookies.set("reachable_session", create_session_token(user.id))
    return vulnerability, scan, repository


@respx.mock
def test_trigger_fix_creates_branch_commits_and_opens_pr_on_passing_sandbox(client, db_session, monkeypatch):
    vulnerability, scan, repository = _setup_scanned_repo(client, db_session)
    monkeypatch.setattr(
        sandbox_service,
        "run_sandboxed_test",
        lambda settings, ecosystem, archive: SandboxResult(TestRunStatus.PASSED, "1 passed"),
    )

    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/git/ref/heads/main").mock(
        return_value=Response(200, json={"object": {"sha": "basesha"}})
    )
    respx.post(f"{GITHUB_API_BASE}/repos/octocat/demo/git/refs").mock(return_value=Response(201))
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/requirements.txt").mock(
        return_value=Response(200, json={"encoding": "base64", "content": _b64("PyYAML==5.3.1\n")})
    )
    commit_route = respx.put(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/requirements.txt").mock(
        return_value=Response(200)
    )
    branch_name = f"reachable/fix-pypi-pyyaml-{scan.id}"
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/tarball/{branch_name}").mock(
        return_value=Response(200, content=b"fake-archive")
    )
    respx.post(f"{GITHUB_API_BASE}/repos/octocat/demo/pulls").mock(
        return_value=Response(201, json={"number": 1, "html_url": "https://github.com/octocat/demo/pull/1"})
    )

    response = client.post(f"/api/v1/vulnerabilities/{vulnerability.id}/fix")

    assert response.status_code == 201
    fix = response.json()
    assert fix["status"] == "pr_created"
    assert fix["from_version"] == "5.3.1"
    assert fix["to_version"] == "5.4"
    assert fix["branch_name"] == branch_name

    import json

    committed_body = json.loads(commit_route.calls[0].request.content)
    assert base64.b64decode(committed_body["content"]).decode() == "PyYAML==5.4\n"

    test_run_response = client.get(f"/api/v1/fixes/{fix['id']}/test-run")
    assert test_run_response.status_code == 200
    assert test_run_response.json()["status"] == "passed"

    history_response = client.get(f"/api/v1/repositories/{repository.id}/fixes")
    assert history_response.status_code == 200
    history = history_response.json()
    assert len(history) == 1
    assert history[0]["dependency_name"] == "PyYAML"
    assert history[0]["osv_id"] == vulnerability.osv_id
    assert history[0]["status"] == "pr_created"
    assert history[0]["pull_request"]["github_pr_number"] == 1


@respx.mock
def test_trigger_fix_reverts_branch_when_sandbox_fails(client, db_session, monkeypatch):
    vulnerability, scan, repository = _setup_scanned_repo(client, db_session)
    monkeypatch.setattr(
        sandbox_service,
        "run_sandboxed_test",
        lambda settings, ecosystem, archive: SandboxResult(TestRunStatus.FAILED, "1 failed"),
    )

    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/git/ref/heads/main").mock(
        return_value=Response(200, json={"object": {"sha": "basesha"}})
    )
    respx.post(f"{GITHUB_API_BASE}/repos/octocat/demo/git/refs").mock(return_value=Response(201))
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/requirements.txt").mock(
        return_value=Response(200, json={"encoding": "base64", "content": _b64("PyYAML==5.3.1\n")})
    )
    respx.put(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/requirements.txt").mock(return_value=Response(200))
    branch_name = f"reachable/fix-pypi-pyyaml-{scan.id}"
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/tarball/{branch_name}").mock(
        return_value=Response(200, content=b"fake-archive")
    )
    delete_route = respx.delete(f"{GITHUB_API_BASE}/repos/octocat/demo/git/refs/heads/{branch_name}").mock(
        return_value=Response(204)
    )

    response = client.post(f"/api/v1/vulnerabilities/{vulnerability.id}/fix")

    assert response.status_code == 201
    fix = response.json()
    assert fix["status"] == "reverted"
    assert "1 failed" in fix["failure_reason"]
    assert delete_route.called


@respx.mock
def test_trigger_fix_fails_cleanly_when_package_not_in_manifest(client, db_session):
    vulnerability, scan, repository = _setup_scanned_repo(client, db_session)

    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/git/ref/heads/main").mock(
        return_value=Response(200, json={"object": {"sha": "basesha"}})
    )
    respx.post(f"{GITHUB_API_BASE}/repos/octocat/demo/git/refs").mock(return_value=Response(201))
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/requirements.txt").mock(
        return_value=Response(200, json={"encoding": "base64", "content": _b64("requests==2.0\n")})
    )

    response = client.post(f"/api/v1/vulnerabilities/{vulnerability.id}/fix")

    assert response.status_code == 422


def test_trigger_fix_requires_ownership(client, db_session):
    vulnerability, _scan, _repo = _setup_scanned_repo(client, db_session)

    other_user = User(github_user_id=2, github_login="mallory", access_token_encrypted=encrypt_token("gho_xyz"))
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)
    client.cookies.set("reachable_session", create_session_token(other_user.id))

    response = client.post(f"/api/v1/vulnerabilities/{vulnerability.id}/fix")
    assert response.status_code == 404


def test_repository_fix_history_requires_ownership(client, db_session):
    _vulnerability, _scan, repository = _setup_scanned_repo(client, db_session)

    other_user = User(github_user_id=2, github_login="mallory", access_token_encrypted=encrypt_token("gho_xyz"))
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)
    client.cookies.set("reachable_session", create_session_token(other_user.id))

    response = client.get(f"/api/v1/repositories/{repository.id}/fixes")
    assert response.status_code == 404


def test_repository_fix_history_empty_when_no_fixes(client, db_session):
    _vulnerability, _scan, repository = _setup_scanned_repo(client, db_session)

    response = client.get(f"/api/v1/repositories/{repository.id}/fixes")

    assert response.status_code == 200
    assert response.json() == []
