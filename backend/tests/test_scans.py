import base64
import io
import tarfile

import respx
from httpx import Response

from app.core.security import create_session_token, encrypt_token
from app.models.repository import Repository
from app.models.user import User
from app.services.github.oauth_client import GITHUB_API_BASE

REQUIREMENTS_TXT = "PyYAML==5.3.1\n"
PYYAML_VULN = {
    "id": "GHSA-8q59-q68h-6hv4",
    "summary": "Improper Input Validation in PyYAML",
    "database_specific": {"severity": "CRITICAL"},
    "aliases": ["CVE-2020-14343"],
    "affected": [
        {
            "package": {"name": "pyyaml", "ecosystem": "PyPI"},
            "ranges": [{"type": "ECOSYSTEM", "events": [{"introduced": "0"}, {"fixed": "5.4"}]}],
        }
    ],
}


def _b64(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


def _authed_client(client, db_session):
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


def _mock_github_contents():
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/requirements.txt").mock(
        return_value=Response(200, json={"encoding": "base64", "content": _b64(REQUIREMENTS_TXT)})
    )
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/package-lock.json").mock(return_value=Response(404))
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/package.json").mock(return_value=Response(404))


def _make_tarball(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, content in files.items():
            info = tarfile.TarInfo(name=f"octocat-demo-abc123/{name}")
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
    return buffer.getvalue()


def _mock_osv():
    respx.post("https://api.osv.dev/v1/querybatch").mock(
        return_value=Response(200, json={"results": [{"vulns": [{"id": "GHSA-8q59-q68h-6hv4"}]}]})
    )
    respx.get("https://api.osv.dev/v1/vulns/GHSA-8q59-q68h-6hv4").mock(return_value=Response(200, json=PYYAML_VULN))


@respx.mock
def test_trigger_scan_creates_vulnerability_with_unknown_reachability(client, db_session):
    repository = _authed_client(client, db_session)
    _mock_github_contents()
    _mock_osv()

    response = client.post(f"/api/v1/repositories/{repository.id}/scans")

    assert response.status_code == 201
    scan = response.json()
    assert scan["status"] == "completed"

    vulns_response = client.get(f"/api/v1/scans/{scan['id']}/vulnerabilities")
    assert vulns_response.status_code == 200
    vulns = vulns_response.json()
    assert len(vulns) == 1
    assert vulns[0]["osv_id"] == "GHSA-8q59-q68h-6hv4"
    assert vulns[0]["fixed_version"] == "5.4"
    assert vulns[0]["severity"] == "CRITICAL"
    assert vulns[0]["priority"] == "high"
    assert vulns[0]["reachability_result"]["status"] == "unknown"
    assert vulns[0]["dependency"]["name"] == "PyYAML"


@respx.mock
def test_trigger_scan_resolves_reachability_from_real_source(client, db_session):
    repository = _authed_client(client, db_session)
    _mock_github_contents()
    _mock_osv()
    archive = _make_tarball({"app.py": b"import yaml\nyaml.load(x)\n"})
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/tarball/main").mock(
        return_value=Response(200, content=archive, headers={"Content-Type": "application/gzip"})
    )

    response = client.post(f"/api/v1/repositories/{repository.id}/scans")
    scan = response.json()

    vulns = client.get(f"/api/v1/scans/{scan['id']}/vulnerabilities").json()
    assert vulns[0]["reachability_result"]["status"] == "reachable"
    assert vulns[0]["priority"] == "high"


@respx.mock
def test_trigger_scan_with_no_manifests_completes_with_no_vulnerabilities(client, db_session):
    repository = _authed_client(client, db_session)
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/requirements.txt").mock(return_value=Response(404))
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/package-lock.json").mock(return_value=Response(404))
    respx.get(f"{GITHUB_API_BASE}/repos/octocat/demo/contents/package.json").mock(return_value=Response(404))

    response = client.post(f"/api/v1/repositories/{repository.id}/scans")

    assert response.status_code == 201
    assert response.json()["status"] == "completed"

    scans = client.get(f"/api/v1/repositories/{repository.id}/scans").json()
    assert len(scans) == 1


def test_scan_endpoints_require_ownership(client, db_session):
    owner_repo = _authed_client(client, db_session)

    other_user = User(github_user_id=2, github_login="mallory", access_token_encrypted=encrypt_token("gho_xyz"))
    db_session.add(other_user)
    db_session.commit()
    db_session.refresh(other_user)

    client.cookies.set("reachable_session", create_session_token(other_user.id))

    response = client.post(f"/api/v1/repositories/{owner_repo.id}/scans")
    assert response.status_code == 404
