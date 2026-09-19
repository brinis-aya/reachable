from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from app.core.security import create_session_token, encrypt_token
from app.models.dependency import Dependency
from app.models.reachability import ReachabilityResult, ReachabilityStatus
from app.models.repository import Repository
from app.models.scan import Scan, ScanStatus
from app.models.user import User
from app.models.vulnerability import Priority, Vulnerability


def _scanned_repo_with_vuln(client, db_session):
    user = User(github_user_id=1, github_login="octocat", access_token_encrypted=encrypt_token("gho_abc"))
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    repository = Repository(user_id=user.id, github_repo_id=100, owner="octocat", name="demo", default_branch="main")
    db_session.add(repository)
    db_session.commit()
    db_session.refresh(repository)

    scan = Scan(repository_id=repository.id, status=ScanStatus.COMPLETED, triggered_by="manual")
    scan.completed_at = datetime.now(timezone.utc)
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
    return scan


def _mock_anthropic(text: str):
    fake_response = MagicMock()
    fake_block = MagicMock()
    fake_block.type = "text"
    fake_block.text = text
    fake_response.content = [fake_block]

    mock_client = MagicMock()
    mock_client.messages.create = AsyncMock(return_value=fake_response)
    return mock_client


def test_get_report_generates_and_caches(client, db_session, monkeypatch):
    scan = _scanned_repo_with_vuln(client, db_session)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    from app.core.config import get_settings

    get_settings.cache_clear()

    mock_client = _mock_anthropic("# Report\n\nOne high priority issue found.")
    with patch("app.services.ai.report_generator.AsyncAnthropic", return_value=mock_client):
        response = client.get(f"/api/v1/scans/{scan.id}/report")

    assert response.status_code == 200
    body = response.json()
    assert "One high priority issue found" in body["content"]
    assert body["model_used"]

    # Second call should hit the cached row, not call Anthropic again.
    with patch("app.services.ai.report_generator.AsyncAnthropic", return_value=mock_client):
        second_response = client.get(f"/api/v1/scans/{scan.id}/report")
    assert second_response.status_code == 200
    assert mock_client.messages.create.call_count == 1

    get_settings.cache_clear()


def test_get_report_without_api_key_returns_503(client, db_session, monkeypatch):
    scan = _scanned_repo_with_vuln(client, db_session)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    from app.core.config import get_settings

    get_settings.cache_clear()

    response = client.get(f"/api/v1/scans/{scan.id}/report")

    assert response.status_code == 503
    get_settings.cache_clear()


def test_get_report_requires_ownership(client, db_session):
    scan = _scanned_repo_with_vuln(client, db_session)

    other_user = User(github_user_id=2, github_login="mallory", access_token_encrypted=encrypt_token("gho_xyz"))
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)
    client.cookies.set("reachable_session", create_session_token(other_user.id))

    response = client.get(f"/api/v1/scans/{scan.id}/report")
    assert response.status_code == 404
