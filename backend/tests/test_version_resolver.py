from app.services.fixer.version_resolver import resolve_target_version


def test_pypi_picks_highest_fixed_version():
    assert resolve_target_version("PyPI", ["5.4", "5.4.1", "5.3.9"]) == "5.4.1"


def test_npm_picks_highest_fixed_version():
    assert resolve_target_version("npm", ["4.17.19", "4.17.21", "4.18.0"]) == "4.18.0"


def test_returns_none_for_empty_list():
    assert resolve_target_version("PyPI", []) is None


def test_ignores_unparseable_versions():
    assert resolve_target_version("npm", ["not-a-version", "1.2.6"]) == "1.2.6"


def test_unknown_ecosystem_returns_none():
    assert resolve_target_version("RubyGems", ["1.0.0"]) is None
