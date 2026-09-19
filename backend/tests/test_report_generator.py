from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from app.core.config import Settings
from app.models.dependency import Dependency
from app.models.reachability import ReachabilityResult, ReachabilityStatus
from app.models.scan import Scan
from app.models.vulnerability import Priority, Vulnerability
from app.services.ai.report_generator import _build_facts, generate_report


def _vuln(reachability_status: ReachabilityStatus) -> Vulnerability:
    dependency = Dependency(ecosystem="PyPI", name="PyYAML", version="5.3.1", manifest_path="requirements.txt")
    vuln = Vulnerability(
        osv_id="GHSA-8q59-q68h-6hv4",
        summary="Improper Input Validation in PyYAML",
        severity="CRITICAL",
        priority=Priority.HIGH,
        fixed_version="5.4",
        aliases=[],
        raw_osv_data={},
    )
    vuln.dependency = dependency
    vuln.reachability_result = ReachabilityResult(
        status=reachability_status, confidence=0.6, evidence={}, analyzed_at=datetime.now(timezone.utc)
    )
    return vuln


def test_build_facts_never_labels_unknown_as_safe():
    vuln = _vuln(ReachabilityStatus.UNKNOWN)
    scan = Scan(completed_at=datetime.now(timezone.utc))

    facts = _build_facts(scan, [vuln], [])

    assert facts["vulnerabilities"][0]["reachability_status"] == "unknown"
    assert facts["vulnerabilities"][0]["fix_attempted"] is None


def test_build_facts_includes_fix_outcome_when_present():
    vuln = _vuln(ReachabilityStatus.REACHABLE)
    vuln.id = 1
    scan = Scan(completed_at=datetime.now(timezone.utc))

    from app.models.fix import Fix, FixStatus

    fix = Fix(vulnerability_id=1, branch_name="reachable/fix-1", from_version="5.3.1", to_version="5.4", status=FixStatus.PR_CREATED)
    fix.test_run = None
    fix.pull_request = None

    facts = _build_facts(scan, [vuln], [fix])

    assert facts["vulnerabilities"][0]["fix_attempted"]["status"] == "pr_created"
    assert facts["vulnerabilities"][0]["fix_attempted"]["to_version"] == "5.4"


async def test_generate_report_calls_anthropic_with_facts_and_no_hardcoded_safety_claim():
    vuln = _vuln(ReachabilityStatus.NOT_REACHABLE)
    scan = Scan(completed_at=datetime.now(timezone.utc))
    settings = Settings(anthropic_api_key="sk-test", ai_report_model="claude-sonnet-5")

    fake_response = MagicMock()
    fake_text_block = MagicMock()
    fake_text_block.type = "text"
    fake_text_block.text = "# Report\n\nPyYAML does not appear to be reachable from the code we could analyze."
    fake_response.content = [fake_text_block]

    with patch("app.services.ai.report_generator.AsyncAnthropic") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=fake_response)
        mock_client_cls.return_value = mock_client

        content = await generate_report(settings, scan, [vuln], [])

    assert "does not appear to be reachable" in content
    call_kwargs = mock_client.messages.create.call_args.kwargs
    assert call_kwargs["model"] == "claude-sonnet-5"
    assert "not_reachable" in call_kwargs["messages"][0]["content"]
    assert "Never state or imply a vulnerability is" in call_kwargs["system"]
