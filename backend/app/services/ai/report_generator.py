"""Turns a scan's already-established facts into a plain-language report.

Hard rule, enforced by the system prompt and the facts payload itself:
the AI never decides whether anything is safe. It only explains what the
deterministic scanner, reachability analysis, and sandbox test runner
already concluded. If reachability is `unknown`, the report must say the
tool couldn't determine usage -- never round that up to "safe" for
readability.
"""
import json

from anthropic import AsyncAnthropic

from app.core.config import Settings
from app.models.fix import Fix
from app.models.scan import Scan
from app.models.vulnerability import Vulnerability

SYSTEM_PROMPT = """\
You write short, plain-language security reports for solo developers and \
small teams who are not security experts. You are given a JSON payload of \
facts that a deterministic scanner, static reachability analysis, and an \
isolated sandbox test runner already established. You do not add new \
security judgments of your own -- you explain the given facts clearly.

Strict rules:
- Never state or imply a vulnerability is "safe" unless its reachability \
status is exactly "not_reachable" -- and even then, phrase it as "does not \
appear to be reachable from the code we could analyze", never as an \
absolute guarantee.
- If reachability status is "unknown", say plainly that the tool could not \
determine whether the vulnerable code is actually used, and that the \
finding is preserved rather than dismissed. Never round "unknown" up to \
"safe" or down to "vulnerable".
- Only describe fixes/tests/PRs using the status values given -- do not \
invent outcomes, versions, or PR links that are not in the payload.
- Use Markdown with short headings. Keep it skimmable: a short overview, \
then vulnerabilities grouped by priority, then fixes attempted and their \
outcomes, then a brief "what to do next" section.
- Do not use the word "safe" to describe anything unless directly quoting \
the reachability rule above.
"""


def _build_facts(scan: Scan, vulnerabilities: list[Vulnerability], fixes: list[Fix]) -> dict:
    fixes_by_vuln_id = {fix.vulnerability_id: fix for fix in fixes}

    return {
        "repository_scanned_at": scan.completed_at.isoformat() if scan.completed_at else None,
        "vulnerability_count": len(vulnerabilities),
        "vulnerabilities": [
            {
                "dependency": vuln.dependency.name,
                "ecosystem": vuln.dependency.ecosystem,
                "installed_version": vuln.dependency.version,
                "osv_id": vuln.osv_id,
                "summary": vuln.summary,
                "severity": vuln.severity,
                "priority": vuln.priority.value,
                "reachability_status": (
                    vuln.reachability_result.status.value if vuln.reachability_result else "unknown"
                ),
                "fixed_version_available": vuln.fixed_version,
                "fix_attempted": _fix_summary(fixes_by_vuln_id.get(vuln.id)),
            }
            for vuln in vulnerabilities
        ],
    }


def _fix_summary(fix: Fix | None) -> dict | None:
    if fix is None:
        return None
    return {
        "status": fix.status.value,
        "from_version": fix.from_version,
        "to_version": fix.to_version,
        "branch_name": fix.branch_name,
        "test_result": fix.test_run.status.value if fix.test_run else None,
        "pull_request_url": fix.pull_request.url if fix.pull_request else None,
        "failure_reason": fix.failure_reason,
    }


async def generate_report(
    settings: Settings, scan: Scan, vulnerabilities: list[Vulnerability], fixes: list[Fix]
) -> str:
    facts = _build_facts(scan, vulnerabilities, fixes)
    client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    response = await client.messages.create(
        model=settings.ai_report_model,
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Generate the report from this scan data:\n\n{json.dumps(facts, indent=2)}",
            }
        ],
    )
    return "".join(block.text for block in response.content if block.type == "text")
