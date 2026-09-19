from dataclasses import dataclass, field

from app.models.reachability import ReachabilityStatus


@dataclass(frozen=True)
class ReachabilityFinding:
    status: ReachabilityStatus
    confidence: float
    evidence: dict = field(default_factory=dict)
