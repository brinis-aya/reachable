"""Rewrite a single dependency's pinned version in a manifest's text.

Text-level substitution, not a full manifest rewrite -- keeps every other
line untouched (formatting, comments, ordering), which matters for a
minimal, reviewable diff in the resulting PR. Returns None if the
dependency line couldn't be confidently located, rather than guessing.
"""
import json
import re

from app.services.scanner.manifest_parser import NPM_ECOSYSTEM, PYPI_ECOSYSTEM


def patch_requirements_txt(content: str, package_name: str, new_version: str) -> str | None:
    pattern = re.compile(
        rf"^(\s*{re.escape(package_name)}\s*(?:\[[^\]]*\])?\s*==\s*)[A-Za-z0-9.+!_-]+(\s*(?:;.*)?)$",
        re.IGNORECASE | re.MULTILINE,
    )
    new_content, count = pattern.subn(rf"\g<1>{new_version}\g<2>", content)
    if count == 0:
        return None
    return new_content


def patch_package_json(content: str, package_name: str, new_version: str) -> str | None:
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return None

    changed = False
    for field in ("dependencies", "devDependencies"):
        section = data.get(field)
        if not isinstance(section, dict) or package_name not in section:
            continue
        current = section[package_name]
        prefix_match = re.match(r"^[\^~<>=v]*", current) if isinstance(current, str) else None
        prefix = prefix_match.group(0) if prefix_match else ""
        section[package_name] = f"{prefix}{new_version}"
        changed = True

    if not changed:
        return None
    # json.dumps with indent=2 is a reasonable, common npm-ecosystem default;
    # exact original formatting (trailing newline, key order edge cases) may
    # shift slightly, which is an accepted MVP tradeoff for a working patch.
    return json.dumps(data, indent=2) + "\n"


def patch_manifest(ecosystem: str, content: str, package_name: str, new_version: str) -> str | None:
    if ecosystem == PYPI_ECOSYSTEM:
        return patch_requirements_txt(content, package_name, new_version)
    if ecosystem == NPM_ECOSYSTEM:
        return patch_package_json(content, package_name, new_version)
    return None
