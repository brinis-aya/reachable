from unittest.mock import AsyncMock, MagicMock, patch

from app.services.ai.chat import chat_reply


def _mock_gemini(text: str):
    fake_response = MagicMock()
    fake_response.text = text
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(return_value=fake_response)
    return mock_client


async def test_chat_reply_grounds_in_facts_and_history():
    from datetime import datetime, timezone

    from app.core.config import Settings
    from app.models.dependency import Dependency
    from app.models.reachability import ReachabilityResult, ReachabilityStatus
    from app.models.scan import Scan
    from app.models.vulnerability import Priority, Vulnerability

    dep = Dependency(ecosystem="PyPI", name="PyYAML", version="5.3.1", manifest_path="requirements.txt")
    vuln = Vulnerability(
        osv_id="GHSA-8q59-q68h-6hv4",
        summary="Improper Input Validation in PyYAML",
        severity="CRITICAL",
        priority=Priority.HIGH,
        fixed_version="5.4",
        aliases=["CVE-2020-14343"],
        raw_osv_data={},
    )
    vuln.dependency = dep
    vuln.reachability_result = ReachabilityResult(
        status=ReachabilityStatus.REACHABLE, confidence=0.6, evidence={}, analyzed_at=datetime.now(timezone.utc)
    )
    scan = Scan(completed_at=datetime.now(timezone.utc))
    settings = Settings(gemini_api_key="test-key")

    mock_client = _mock_gemini("Upgrade PyYAML first, it's reachable and critical.")
    with patch("app.services.ai.chat.genai.Client", return_value=mock_client):
        reply = await chat_reply(
            settings,
            scan,
            [vuln],
            [],
            history=[{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}],
            message="What should I fix first?",
        )

    assert "Upgrade PyYAML" in reply
    call_kwargs = mock_client.aio.models.generate_content.call_args.kwargs
    contents = call_kwargs["contents"]
    # First turn carries the facts payload, grounding the whole conversation.
    assert "reachable" in contents[0]["parts"][0]["text"]
    assert contents[-1]["parts"][0]["text"] == "What should I fix first?"
    assert "stay scoped to this scan" in call_kwargs["config"].system_instruction.lower()


async def test_chat_reply_truncates_long_history():
    from datetime import datetime, timezone

    from app.core.config import Settings
    from app.models.scan import Scan

    scan = Scan(completed_at=datetime.now(timezone.utc))
    settings = Settings(gemini_api_key="test-key")
    long_history = [{"role": "user", "content": f"msg {i}"} for i in range(30)]

    mock_client = _mock_gemini("ok")
    with patch("app.services.ai.chat.genai.Client", return_value=mock_client):
        await chat_reply(settings, scan, [], [], history=long_history, message="latest")

    call_kwargs = mock_client.aio.models.generate_content.call_args.kwargs
    # 2 facts-intro turns + at most MAX_HISTORY_TURNS history + 1 new message
    assert len(call_kwargs["contents"]) <= 2 + 12 + 1
