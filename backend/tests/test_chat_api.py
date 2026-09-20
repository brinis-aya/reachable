from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from app.core.security import create_session_token, encrypt_token
from app.models.repository import Repository
from app.models.scan import Scan, ScanStatus
from app.models.user import User


def _scanned_repo(client, db_session) -> Scan:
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

    client.cookies.set("reachable_session", create_session_token(user.id))
    return scan


def _mock_gemini(text: str):
    fake_response = MagicMock()
    fake_response.text = text
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(return_value=fake_response)
    return mock_client


def test_chat_endpoint_returns_reply(client, db_session, monkeypatch):
    scan = _scanned_repo(client, db_session)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    from app.core.config import get_settings

    get_settings.cache_clear()

    mock_client = _mock_gemini("You have no vulnerabilities in this scan.")
    with patch("app.services.ai.chat.genai.Client", return_value=mock_client):
        response = client.post(f"/api/v1/scans/{scan.id}/chat", json={"message": "Am I safe?", "history": []})

    assert response.status_code == 200
    assert response.json()["reply"] == "You have no vulnerabilities in this scan."
    get_settings.cache_clear()


def test_chat_endpoint_without_api_key_returns_503(client, db_session, monkeypatch):
    scan = _scanned_repo(client, db_session)
    monkeypatch.setenv("GEMINI_API_KEY", "")
    from app.core.config import get_settings

    get_settings.cache_clear()

    response = client.post(f"/api/v1/scans/{scan.id}/chat", json={"message": "hi", "history": []})

    assert response.status_code == 503
    get_settings.cache_clear()


def test_chat_endpoint_requires_ownership(client, db_session):
    scan = _scanned_repo(client, db_session)

    other_user = User(github_user_id=2, github_login="mallory", access_token_encrypted=encrypt_token("gho_xyz"))
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)
    client.cookies.set("reachable_session", create_session_token(other_user.id))

    response = client.post(f"/api/v1/scans/{scan.id}/chat", json={"message": "hi", "history": []})
    assert response.status_code == 404


def test_chat_endpoint_rejects_empty_message(client, db_session):
    scan = _scanned_repo(client, db_session)

    response = client.post(f"/api/v1/scans/{scan.id}/chat", json={"message": "", "history": []})
    assert response.status_code == 422
