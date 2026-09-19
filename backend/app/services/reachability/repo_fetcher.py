"""Extract source files from a repository tarball for reachability analysis.

The repo is untrusted content. Members are read via `extractfile()` into
memory -- never `extractall()` to disk -- so a crafted path (`../../etc/...`)
can't write anywhere; combined with hard caps on file count/size/total
bytes as a defense against zip-bomb-style resource exhaustion.
"""
import io
import tarfile
from dataclasses import dataclass

MAX_FILES = 5000
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 100 * 1024 * 1024

SOURCE_EXTENSIONS = {
    "PyPI": (".py",),
    "npm": (".js", ".mjs", ".cjs"),
}

EXCLUDED_DIR_PARTS = {
    "node_modules",
    ".git",
    "venv",
    ".venv",
    "__pycache__",
    "site-packages",
    "dist",
    "build",
    ".tox",
    "vendor",
}


@dataclass(frozen=True)
class SourceFile:
    path: str
    content: str


def extract_source_files(archive_bytes: bytes, ecosystem: str) -> list[SourceFile]:
    extensions = SOURCE_EXTENSIONS.get(ecosystem)
    if not extensions:
        return []

    files: list[SourceFile] = []
    total_bytes = 0

    with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as tar:
        for count, member in enumerate(tar):
            if count >= MAX_FILES or total_bytes >= MAX_TOTAL_BYTES:
                break
            if not member.isfile() or member.size > MAX_FILE_BYTES:
                continue

            # Strip the leading "<owner>-<repo>-<sha>/" component GitHub adds.
            parts = member.name.split("/", 1)
            relative_path = parts[1] if len(parts) > 1 else parts[0]
            if not relative_path.endswith(extensions):
                continue
            if set(relative_path.split("/")) & EXCLUDED_DIR_PARTS:
                continue

            extracted = tar.extractfile(member)
            if extracted is None:
                continue
            content_bytes = extracted.read()
            total_bytes += len(content_bytes)
            files.append(SourceFile(relative_path, content_bytes.decode("utf-8", errors="replace")))

    return files
