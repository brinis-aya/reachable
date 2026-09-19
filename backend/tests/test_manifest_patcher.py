import json

from app.services.fixer.manifest_patcher import patch_package_json, patch_requirements_txt


def test_patch_requirements_txt_updates_only_the_matching_line():
    content = "PyYAML==5.3.1\nPillow==8.1.0\n"
    result = patch_requirements_txt(content, "PyYAML", "5.4")

    assert result == "PyYAML==5.4\nPillow==8.1.0\n"


def test_patch_requirements_txt_is_case_insensitive_and_preserves_extras():
    content = "flask[async]==2.0.1\n"
    result = patch_requirements_txt(content, "Flask", "2.0.2")

    assert result == "flask[async]==2.0.2\n"


def test_patch_requirements_txt_returns_none_when_not_found():
    assert patch_requirements_txt("requests==2.0\n", "PyYAML", "5.4") is None


def test_patch_package_json_preserves_range_prefix():
    content = json.dumps({"dependencies": {"lodash": "^4.17.15"}})
    result = patch_package_json(content, "lodash", "4.17.21")

    assert json.loads(result)["dependencies"]["lodash"] == "^4.17.21"


def test_patch_package_json_handles_exact_pin_and_dev_dependencies():
    content = json.dumps({"devDependencies": {"minimist": "0.0.8"}})
    result = patch_package_json(content, "minimist", "1.2.6")

    assert json.loads(result)["devDependencies"]["minimist"] == "1.2.6"


def test_patch_package_json_returns_none_when_package_absent():
    content = json.dumps({"dependencies": {"lodash": "4.17.15"}})
    assert patch_package_json(content, "axios", "1.0.0") is None


def test_patch_package_json_returns_none_for_invalid_json():
    assert patch_package_json("not json", "lodash", "4.17.21") is None
