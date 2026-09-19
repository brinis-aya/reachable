from app.models.reachability import ReachabilityStatus
from app.models.vulnerability import Priority
from app.services.scanner.priority import compute_priority


def test_not_reachable_is_always_low_regardless_of_severity():
    assert compute_priority("CRITICAL", ReachabilityStatus.NOT_REACHABLE) == Priority.LOW


def test_reachable_high_severity_is_high_priority():
    assert compute_priority("HIGH", ReachabilityStatus.REACHABLE) == Priority.HIGH


def test_unknown_reachability_is_not_downgraded():
    assert compute_priority("CRITICAL", ReachabilityStatus.UNKNOWN) == Priority.HIGH


def test_unknown_severity_defaults_to_medium_not_low():
    # Uncertainty should never look like "safe" -- an unscored vulnerability
    # with reachable/unknown status stays visible at medium, not low.
    assert compute_priority(None, ReachabilityStatus.UNKNOWN) == Priority.MEDIUM
    assert compute_priority(None, ReachabilityStatus.REACHABLE) == Priority.MEDIUM
