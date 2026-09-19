"""Parse dependency manifests into a normalized (ecosystem, name, version) form.

MVP scope, documented deliberately: requirements.txt (exact `==` pins only)
and npm's package-lock.json (or package.json as a fallback when no lock
file is present). No pyproject.toml/Pipfile/poetry.lock, no transitive
resolution beyond what the lock file already recorded. A dependency line
Reachable can't confidently resolve to one version is skipped rather than
guessed at -- OSV lookups need a specific version to be meaningful.
"""
import json
import re
from dataclasses import dataclass

PYPI_ECOSYSTEM = "PyPI"
NPM_ECOSYSTEM = "npm"

_REQUIREMENT_LINE_RE = re.compile(
    r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*==\s*([A-Za-z0-9.+!_-]+)\s*(?:;.*)?$"
)


@dataclass(frozen=True)
class ParsedDependency:
    ecosystem: str
    name: str
    version: str
    manifest_path: str


def parse_requirements_txt(content: str, manifest_path: str = "requirements.txt") -> list[ParsedDependency]:
    deps: list[ParsedDependency] = []
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        match = _REQUIREMENT_LINE_RE.match(line)
        if not match:
            continue
        name, version = match.group(1), match.group(2)
        deps.append(ParsedDependency(PYPI_ECOSYSTEM, name, version, manifest_path))
    return deps


def parse_npm_lockfile(content: str, manifest_path: str = "package-lock.json") -> list[ParsedDependency]:
    data = json.loads(content)
    deps: list[ParsedDependency] = []

    packages = data.get("packages")
    if isinstance(packages, dict):
        # npm lockfileVersion 2/3: keys are "" (the project itself) or
        # "node_modules/<name>" (possibly nested, e.g. node_modules/a/node_modules/b).
        for key, info in packages.items():
            if not key or not isinstance(info, dict):
                continue
            name = key.rsplit("node_modules/", 1)[-1]
            version = info.get("version")
            if name and version:
                deps.append(ParsedDependency(NPM_ECOSYSTEM, name, version, manifest_path))
        if deps:
            return _dedupe(deps)

    # lockfileVersion 1 fallback: flat "dependencies" map.
    dependencies = data.get("dependencies")
    if isinstance(dependencies, dict):
        for name, info in dependencies.items():
            version = info.get("version") if isinstance(info, dict) else None
            if name and version:
                deps.append(ParsedDependency(NPM_ECOSYSTEM, name, version, manifest_path))

    return _dedupe(deps)


def parse_package_json(content: str, manifest_path: str = "package.json") -> list[ParsedDependency]:
    """Fallback when there's no lock file. Versions may be ranges (^, ~, etc.);
    the leading range operator is stripped and the base version used as a
    best-effort approximation of what's actually installed."""
    data = json.loads(content)
    deps: list[ParsedDependency] = []
    for field in ("dependencies", "devDependencies"):
        section = data.get(field)
        if not isinstance(section, dict):
            continue
        for name, version_range in section.items():
            version = _strip_range_operators(version_range)
            if name and version:
                deps.append(ParsedDependency(NPM_ECOSYSTEM, name, version, manifest_path))
    return _dedupe(deps)


def _strip_range_operators(version_range: str) -> str | None:
    if not isinstance(version_range, str):
        return None
    cleaned = version_range.strip().lstrip("^~<>=v ")
    # Not a resolvable single version (e.g. a git URL, "*", a range with a space).
    if not cleaned or " " in cleaned or not re.match(r"^\d", cleaned):
        return None
    return cleaned


def _dedupe(deps: list[ParsedDependency]) -> list[ParsedDependency]:
    seen: dict[tuple[str, str, str], ParsedDependency] = {}
    for dep in deps:
        seen[(dep.ecosystem, dep.name, dep.version)] = dep
    return list(seen.values())
