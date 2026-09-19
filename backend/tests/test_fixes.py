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
from app.services.github.oauth_client import GITHUB_API_BASE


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
def test_trigger_fix_creates_branch_and_commits_patched_manifest(client, db_session):
    vulnerability, scan, repository = _setup_scanned_repo(client, db_session)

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

    response = client.post(f"/api/v1/vulnerabilities/{vulnerability.id}/fix")

    assert response.status_code == 201
    fix = response.json()
    assert fix["status"] == "pending"
    assert fix["from_version"] == "5.3.1"
    assert fix["to_version"] == "5.4"
    assert fix["branch_name"] == f"reachable/fix-pypi-pyyaml-{scan.id}"

    import json

    committed_body = json.loads(commit_route.calls[0].request.content)
    assert base64.b64decode(committed_body["content"]).decode() == "PyYAML==5.4\n"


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
