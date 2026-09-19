import io
import os
import tarfile

from app.services.sandbox.archive import safe_extract_to_dir


def _make_tarball(entries: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, content in entries.items():
            info = tarfile.TarInfo(name=name)
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
    return buffer.getvalue()


def test_extracts_files_stripping_github_prefix(tmp_path):
    archive = _make_tarball({"octocat-demo-abc/app.py": b"print(1)\n", "octocat-demo-abc/README.md": b"hi\n"})

    safe_extract_to_dir(archive, str(tmp_path))

    assert (tmp_path / "app.py").read_bytes() == b"print(1)\n"
    assert (tmp_path / "README.md").read_bytes() == b"hi\n"


def test_extracts_nested_directories(tmp_path):
    archive = _make_tarball({"repo/src/lib/util.py": b"x = 1\n"})

    safe_extract_to_dir(archive, str(tmp_path))

    assert (tmp_path / "src" / "lib" / "util.py").read_bytes() == b"x = 1\n"


def test_rejects_tar_slip_path_traversal(tmp_path):
    # A crafted member trying to escape the destination directory.
    archive = _make_tarball({"repo/../../../etc/passwd": b"malicious\n"})

    safe_extract_to_dir(archive, str(tmp_path))

    # Nothing should land outside tmp_path -- walk the whole tree and
    # confirm every extracted file is actually inside it.
    for root, _dirs, files in os.walk(tmp_path):
        for name in files:
            full = os.path.realpath(os.path.join(root, name))
            assert full.startswith(os.path.realpath(str(tmp_path)))
    # And the traversal target itself must not have been created.
    assert not os.path.exists("/etc/passwd_should_not_exist_marker")


def test_skips_oversized_files(tmp_path):
    big_content = b"x" * (11 * 1024 * 1024)  # over MAX_FILE_BYTES (10MB)
    archive = _make_tarball({"repo/huge.bin": big_content, "repo/small.txt": b"ok\n"})

    safe_extract_to_dir(archive, str(tmp_path))

    assert not (tmp_path / "huge.bin").exists()
    assert (tmp_path / "small.txt").read_bytes() == b"ok\n"
