"""Safely materialize a repository tarball on disk for the sandbox.

Unlike reachability's in-memory-only extraction, the sandbox genuinely
needs files on disk to bind-mount into the container. Every member's
resolved path is checked to stay inside the destination directory before
it's written -- the untrusted-content tar-slip concern applies here even
more directly than in reachability/repo_fetcher.py, since this data ends
up inside a container's filesystem.
"""
import io
import os
import tarfile

MAX_FILES = 20000
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_TOTAL_BYTES = 300 * 1024 * 1024


def safe_extract_to_dir(archive_bytes: bytes, dest_dir: str) -> None:
    dest_root = os.path.realpath(dest_dir)
    total_bytes = 0

    with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as tar:
        for count, member in enumerate(tar):
            if count >= MAX_FILES or total_bytes >= MAX_TOTAL_BYTES:
                break
            if not (member.isfile() or member.isdir()):
                continue  # skip symlinks/devices/etc. from an untrusted archive

            parts = member.name.split("/", 1)
            relative_path = parts[1] if len(parts) > 1 else parts[0]
            if not relative_path:
                continue

            target = os.path.realpath(os.path.join(dest_root, relative_path))
            if target != dest_root and not target.startswith(dest_root + os.sep):
                continue  # tar-slip attempt ("../../..."), silently skip

            if member.isdir():
                os.makedirs(target, exist_ok=True)
                continue
            if member.size > MAX_FILE_BYTES:
                continue

            extracted = tar.extractfile(member)
            if extracted is None:
                continue
            data = extracted.read()
            total_bytes += len(data)

            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as f:
                f.write(data)
