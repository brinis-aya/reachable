"""Runs an untrusted repository's test suite inside an isolated,
resource-limited container. See docs/security-model.md for the full
threat model and accepted tradeoffs; the key points enforced here:

- Orchestration only through the Docker SDK -- never subprocess with an
  interpolated shell string -- so command injection isn't a class of bug
  that can happen here.
- Non-root user (baked into the sandbox images), all capabilities
  dropped, no-new-privileges, hard memory/CPU/pids limits.
- Read-only root filesystem; the only writable paths are the working
  directory -- a disposable per-run host temp directory bind-mounted in
  (Docker's `put_archive` API refuses to write into a read-only
  container even onto a tmpfs target, so the repo has to arrive via a
  mount made at container-creation time instead) -- and a tmpfs at the
  sandbox user's home (installs need somewhere to write their cache).
  The bind-mounted directory is host-local scratch space this process
  creates and deletes for this run only, never a path with any other
  significance -- not the "bind-mount the real repo" pattern the project
  otherwise avoids.
- Two-phase network policy: the install step has network access (a
  package registry is unreachable otherwise); the test-execution step
  runs with the container fully disconnected from all networks. A
  malicious postinstall script still has network access during install --
  a documented, accepted MVP tradeoff (see docs/security-model.md).
- Container is always force-removed, on every exit path.
"""
import concurrent.futures
import shutil
import tempfile
from dataclasses import dataclass

import docker
from docker.errors import DockerException

from app.core.config import Settings
from app.models.test_run import TestRunStatus
from app.services.sandbox.archive import safe_extract_to_dir
from app.services.scanner.manifest_parser import NPM_ECOSYSTEM, PYPI_ECOSYSTEM

WORKDIR = "/workspace"

INSTALL_COMMANDS = {
    PYPI_ECOSYSTEM: ["sh", "-c", "pip install --user --no-warn-script-location -r requirements.txt"],
    NPM_ECOSYSTEM: ["sh", "-c", "npm install"],
}
TEST_COMMANDS = {
    PYPI_ECOSYSTEM: ["sh", "-c", "python -m pytest"],
    NPM_ECOSYSTEM: ["sh", "-c", "npm test"],
}
HOME_DIR = {
    PYPI_ECOSYSTEM: "/home/sandbox",
    NPM_ECOSYSTEM: "/home/node",
}


@dataclass(frozen=True)
class SandboxResult:
    status: TestRunStatus
    logs: str


def run_sandboxed_test(settings: Settings, ecosystem: str, archive_bytes: bytes) -> SandboxResult:
    image = _image_for(settings, ecosystem)
    if image is None:
        return SandboxResult(TestRunStatus.ERROR, f"Unsupported ecosystem for sandbox: {ecosystem}")

    try:
        client = docker.from_env()
    except DockerException as exc:
        return SandboxResult(TestRunStatus.ERROR, f"Could not connect to Docker: {exc}")

    tmp_dir = tempfile.mkdtemp(prefix="reachable-sandbox-")
    try:
        safe_extract_to_dir(archive_bytes, tmp_dir)
    except Exception as exc:  # noqa: BLE001 -- untrusted archive content, never let this crash the request
        shutil.rmtree(tmp_dir, ignore_errors=True)
        return SandboxResult(TestRunStatus.ERROR, f"Failed to prepare repository archive: {exc}")

    container = None
    try:
        container = client.containers.create(
            image,
            command=["sleep", str(settings.sandbox_timeout_seconds + 30)],
            working_dir=WORKDIR,
            mem_limit=settings.sandbox_memory_limit,
            nano_cpus=int(settings.sandbox_cpu_limit * 1_000_000_000),
            pids_limit=256,
            cap_drop=["ALL"],
            security_opt=["no-new-privileges"],
            read_only=True,
            volumes={tmp_dir: {"bind": WORKDIR, "mode": "rw"}},
            # uid/gid=1000 so the non-root sandbox user actually owns these
            # tmpfs mounts -- without it they default to root-owned and
            # pip/npm's cache writes fail with a permissions error.
            tmpfs={  # nosec B108 -- "/tmp" here is a mount point inside the sandboxed container, not a host path
                HOME_DIR[ecosystem]: "size=512m,uid=1000,gid=1000",
                "/tmp": "size=256m,uid=1000,gid=1000",
            },
            detach=True,
        )
        container.start()

        install_exit, install_log = _exec_with_timeout(
            container, INSTALL_COMMANDS[ecosystem], settings.sandbox_timeout_seconds
        )
        logs = f"$ install\n{install_log}\n"
        if install_exit is None:
            return SandboxResult(TestRunStatus.TIMEOUT, logs + "\n(install step timed out)")
        if install_exit != 0:
            return SandboxResult(TestRunStatus.FAILED, logs + "\n(install step failed)")

        _disconnect_all_networks(client, container)

        test_exit, test_log = _exec_with_timeout(container, TEST_COMMANDS[ecosystem], settings.sandbox_timeout_seconds)
        logs += f"\n$ test\n{test_log}\n"

        if test_exit is None:
            return SandboxResult(TestRunStatus.TIMEOUT, logs)
        if test_exit == 0:
            return SandboxResult(TestRunStatus.PASSED, logs)
        return SandboxResult(TestRunStatus.FAILED, logs)
    except DockerException as exc:
        return SandboxResult(TestRunStatus.ERROR, f"Sandbox execution error: {exc}")
    finally:
        if container is not None:
            try:
                container.remove(force=True)
            except DockerException:
                pass
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _image_for(settings: Settings, ecosystem: str) -> str | None:
    if ecosystem == PYPI_ECOSYSTEM:
        return settings.sandbox_image_python
    if ecosystem == NPM_ECOSYSTEM:
        return settings.sandbox_image_node
    return None


def _exec_with_timeout(container, cmd: list[str], timeout_seconds: int) -> tuple[int | None, str]:
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = executor.submit(container.exec_run, cmd)
    try:
        result = future.result(timeout=timeout_seconds)
        output = result.output.decode("utf-8", errors="replace") if result.output else ""
        return result.exit_code, output
    except concurrent.futures.TimeoutError:
        return None, "(command timed out)"
    finally:
        # Don't block waiting for the (possibly still-running) exec thread;
        # the caller force-removes the container right after, which ends it.
        executor.shutdown(wait=False)


def _disconnect_all_networks(client: docker.DockerClient, container) -> None:
    container.reload()
    networks = (container.attrs.get("NetworkSettings", {}) or {}).get("Networks", {}) or {}
    for network_name in list(networks.keys()):
        try:
            client.networks.get(network_name).disconnect(container, force=True)
        except DockerException:
            pass
