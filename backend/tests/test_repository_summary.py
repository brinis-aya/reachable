from app.core.security import create_session_token, encrypt_token
from app.models.dependency import Dependency
from app.models.repository import Repository
from app.models.scan import Scan, ScanStatus
from app.models.user import User
from app.models.vulnerability import Priority, Vulnerability


def _authed_repo_with_scan(client, db_session):
    user = User(github_user_id=1, github_login="octocat", access_token_encrypted=encrypt_token("gho_abc"))
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    repository = Repository(user_id=user.id, github_repo_id=100, owner="octocat", name="demo", default_branch="main")
    db_session.add(repository)
    db_session.commit()
    db_session.refresh(repository)

    client.cookies.set("reachable_session", create_session_token(user.id))
    return repository


def _add_scan_with_vulns(db_session, repository, priorities: list[Priority]) -> Scan:
    scan = Scan(repository_id=repository.id, status=ScanStatus.COMPLETED, triggered_by="manual")
    db_session.add(scan)
    db_session.commit()
    db_session.refresh(scan)

    for i, priority in enumerate(priorities):
        dependency = Dependency(scan_id=scan.id, ecosystem="PyPI", name=f"pkg{i}", version="1.0", manifest_path="requirements.txt")
        db_session.add(dependency)
        db_session.commit()
        db_session.refresh(dependency)

        db_session.add(
            Vulnerability(
                scan_id=scan.id,
                dependency_id=dependency.id,
                osv_id=f"GHSA-{i}",
                summary="x",
                priority=priority,
                aliases=[],
                raw_osv_data={},
            )
        )
    db_session.commit()
    return scan


def test_repository_list_includes_latest_scan_vulnerability_summary(client, db_session):
    repository = _authed_repo_with_scan(client, db_session)
    _add_scan_with_vulns(db_session, repository, [Priority.HIGH, Priority.HIGH, Priority.MEDIUM, Priority.LOW])

    response = client.get("/api/v1/repositories")

    assert response.status_code == 200
    body = response.json()[0]
    assert body["vulnerability_summary"] == {"high": 2, "medium": 1, "low": 1}
    assert body["latest_scan_id"] is not None


def test_repository_summary_uses_latest_scan_not_first(client, db_session):
    repository = _authed_repo_with_scan(client, db_session)
    _add_scan_with_vulns(db_session, repository, [Priority.HIGH])
    latest_scan = _add_scan_with_vulns(db_session, repository, [Priority.LOW, Priority.LOW])

    response = client.get(f"/api/v1/repositories/{repository.id}")

    body = response.json()
    assert body["latest_scan_id"] == latest_scan.id
    assert body["vulnerability_summary"] == {"high": 0, "medium": 0, "low": 2}


def test_repository_with_no_scans_has_null_summary(client, db_session):
    _authed_repo_with_scan(client, db_session)

    response = client.get("/api/v1/repositories")

    body = response.json()[0]
    assert body["vulnerability_summary"] is None
    assert body["latest_scan_id"] is None
