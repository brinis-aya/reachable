"""A scoped chat assistant: answers questions about one specific scan's
results, not a general-purpose security chatbot. Reuses the same facts
payload as report_generator so the two never disagree about what was
actually found.

Same hard rule as the written report -- the model never asserts safety
beyond what reachability status literally supports -- plus one more: it
stays scoped to this scan's dependency findings and declines anything
outside that (unrelated hacking questions, other vulnerability classes
in the user's own code, general topics). This keeps the product focused
on dependency vulnerabilities rather than becoming a generic security
Q&A tool, per the project's explicit MVP scope.
"""
import json

from google import genai
from google.genai import types

from app.core.config import Settings
from app.models.fix import Fix
from app.models.scan import Scan
from app.models.vulnerability import Vulnerability
from app.services.ai.report_generator import _build_facts

CHAT_SYSTEM_PROMPT = """\
You are Reachable's assistant for one specific dependency-vulnerability \
scan. You help the developer understand this scan's results and decide \
what to do next. The scan's facts (from a deterministic scanner, static \
reachability analysis, and a sandboxed test runner) were given to you as \
JSON at the start of this conversation -- ground every answer in them.

Strict rules:
- Never state or imply a vulnerability is "safe" unless its reachability \
status is exactly "not_reachable" -- and even then, phrase it as "does \
not appear reachable from the code analyzed", never an absolute guarantee.
- If reachability is "unknown", say the tool couldn't determine whether \
the code is actually used; never round that up to "safe".
- Don't invent fix outcomes, versions, or PR links that aren't in the \
given facts.
- Stay scoped to this scan: its dependencies, their vulnerabilities,
reachability, fixes attempted, and general remediation/prioritization \
advice for these specific findings. If asked something outside that \
(general hacking, unrelated topics, other vulnerability classes like SQL \
injection or XSS in the user's own code -- this tool only covers \
dependency vulnerabilities), say plainly that's outside what this \
assistant covers and point back to the scan results.
- Keep answers conversational and short -- a few sentences, not a report.
"""

MAX_HISTORY_TURNS = 12
MAX_MESSAGE_CHARS = 2000


def _facts_intro(scan: Scan, vulnerabilities: list[Vulnerability], fixes: list[Fix]) -> str:
    facts = _build_facts(scan, vulnerabilities, fixes)
    return f"Here is this scan's data:\n\n{json.dumps(facts, indent=2)}"


async def chat_reply(
    settings: Settings,
    scan: Scan,
    vulnerabilities: list[Vulnerability],
    fixes: list[Fix],
    history: list[dict],
    message: str,
) -> str:
    client = genai.Client(api_key=settings.gemini_api_key)

    contents: list[dict] = [
        {"role": "user", "parts": [{"text": _facts_intro(scan, vulnerabilities, fixes)}]},
        {"role": "model", "parts": [{"text": "Understood, I have this scan's results."}]},
    ]
    for turn in history[-MAX_HISTORY_TURNS:]:
        role = "model" if turn.get("role") == "assistant" else "user"
        contents.append({"role": role, "parts": [{"text": str(turn.get("content", ""))[:MAX_MESSAGE_CHARS]}]})
    contents.append({"role": "user", "parts": [{"text": message[:MAX_MESSAGE_CHARS]}]})

    response = await client.aio.models.generate_content(
        model=settings.ai_report_model,
        contents=contents,
        config=types.GenerateContentConfig(system_instruction=CHAT_SYSTEM_PROMPT),
    )
    return response.text or ""
