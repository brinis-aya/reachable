from app.services.scanner.manifest_parser import (
    parse_npm_lockfile,
    parse_package_json,
    parse_requirements_txt,
)


def test_parse_requirements_txt_handles_pins_comments_and_extras():
    content = """
# a comment
PyYAML==5.3.1
Pillow==8.1.0
-r other.txt
requests>=2.0  # not pinned, should be skipped
flask[async]==2.0.1
"""
    deps = parse_requirements_txt(content)

    assert {(d.name, d.version) for d in deps} == {
        ("PyYAML", "5.3.1"),
        ("Pillow", "8.1.0"),
        ("flask", "2.0.1"),
    }
    assert all(d.ecosystem == "PyPI" for d in deps)


def test_parse_npm_lockfile_v3_packages_format():
    content = """
{
  "lockfileVersion": 3,
  "packages": {
    "": {"name": "demo"},
    "node_modules/lodash": {"version": "4.17.15"},
    "node_modules/minimist": {"version": "0.0.8"}
  }
}
"""
    deps = parse_npm_lockfile(content)

    assert {(d.name, d.version) for d in deps} == {
        ("lodash", "4.17.15"),
        ("minimist", "0.0.8"),
    }
    assert all(d.ecosystem == "npm" for d in deps)


def test_parse_package_json_fallback_strips_range_operators():
    content = """
{
  "dependencies": {"lodash": "^4.17.15", "left-pad": "*"},
  "devDependencies": {"minimist": "0.0.8"}
}
"""
    deps = parse_package_json(content)

    names_versions = {(d.name, d.version) for d in deps}
    assert ("lodash", "4.17.15") in names_versions
    assert ("minimist", "0.0.8") in names_versions
    assert not any(d.name == "left-pad" for d in deps)
