"""Pick a target version that resolves every given vulnerability for a
dependency. MVP scope: take the highest `fixed_version` among them (a
version satisfying the strictest requirement satisfies the looser ones
too, for the simple "fixed at X" ranges OSV reports) -- no dependency
-resolution, no compatibility/breaking-change analysis. That's a real,
documented limitation: bumping straight to the fix version can break the
project, which is exactly what the sandbox test run (a later milestone)
exists to catch before anything is kept.
"""
from packaging.version import InvalidVersion, Version
from semver import Version as SemVerVersion

from app.services.scanner.manifest_parser import NPM_ECOSYSTEM, PYPI_ECOSYSTEM


def resolve_target_version(ecosystem: str, fixed_versions: list[str]) -> str | None:
    """Returns the version string to upgrade to, or None if no usable
    fixed version was found or versions couldn't be compared."""
    candidates = [v for v in fixed_versions if v]
    if not candidates:
        return None

    if ecosystem == PYPI_ECOSYSTEM:
        return _max_pep440(candidates)
    if ecosystem == NPM_ECOSYSTEM:
        return _max_semver(candidates)
    return None


def _max_pep440(versions: list[str]) -> str | None:
    parsed: list[tuple[Version, str]] = []
    for raw in versions:
        try:
            parsed.append((Version(raw), raw))
        except InvalidVersion:
            continue
    if not parsed:
        return None
    return max(parsed, key=lambda item: item[0])[1]


def _max_semver(versions: list[str]) -> str | None:
    parsed: list[tuple[SemVerVersion, str]] = []
    for raw in versions:
        try:
            parsed.append((SemVerVersion.parse(raw, optional_minor_and_patch=True), raw))
        except ValueError:
            continue
    if not parsed:
        return None
    return max(parsed, key=lambda item: item[0])[1]
