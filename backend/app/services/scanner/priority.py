"""Compute display priority from severity + reachability.

Core product rule: a vulnerability is never hidden, only deprioritized, and
only once reachability analysis has positively determined it's
NOT_REACHABLE. Uncertainty (UNKNOWN) must never be treated as "safe" --
it's scored the same as REACHABLE so it stays visible.
"""
from app.models.reachability import ReachabilityStatus
from app.models.vulnerability import Priority

_HIGH_SEVERITIES = {"CRITICAL", "HIGH"}
_MEDIUM_SEVERITIES = {"MODERATE", "MEDIUM"}
_LOW_SEVERITIES = {"LOW"}


def compute_priority(severity: str | None, reachability: ReachabilityStatus) -> Priority:
    if reachability == ReachabilityStatus.NOT_REACHABLE:
        return Priority.LOW

    normalized = (severity or "").upper()
    if normalized in _HIGH_SEVERITIES:
        return Priority.HIGH
    if normalized in _MEDIUM_SEVERITIES:
        return Priority.MEDIUM
    if normalized in _LOW_SEVERITIES:
        return Priority.LOW
    # Unknown severity + reachable-or-unknown reachability: don't
    # under-prioritize something we simply don't have data on.
    return Priority.MEDIUM
