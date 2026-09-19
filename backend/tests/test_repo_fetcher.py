import io
import tarfile

from app.services.reachability.repo_fetcher import extract_source_files


def _make_tarball(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, content in files.items():
            info = tarfile.TarInfo(name=name)
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
    return buffer.getvalue()


def test_extracts_python_files_and_strips_github_prefix():
    archive = _make_tarball(
        {
            "octocat-demo-abc123/app.py": b"import yaml\n",
            "octocat-demo-abc123/README.md": b"not source\n",
        }
    )

    files = extract_source_files(archive, "PyPI")

    assert len(files) == 1
    assert files[0].path == "app.py"
    assert files[0].content == "import yaml\n"


def test_excludes_vendored_directories():
    archive = _make_tarball(
        {
            "repo-1/node_modules/lodash/index.js": b"module.exports = {};\n",
            "repo-1/venv/lib/site.py": b"x = 1\n",
            "repo-1/src/index.js": b"const x = 1;\n",
        }
    )

    js_files = extract_source_files(archive, "npm")

    assert [f.path for f in js_files] == ["src/index.js"]


def test_unsupported_ecosystem_returns_empty():
    archive = _make_tarball({"repo-1/app.rb": b"puts 1\n"})

    assert extract_source_files(archive, "RubyGems") == []
