# Security model (MVP)

Reachable executes code and test suites from repositories it does not
control. This document tracks the specific decisions made to contain that
risk, and the tradeoffs accepted for the MVP.

## Untrusted code execution

- Repository test suites run only inside the Docker sandbox
  (`backend/app/services/sandbox`), never on the API/worker host.
- Sandbox containers are created from the fixed images in
  `docker/sandbox/*.Dockerfile`. The repository arrives via a bind mount of
  a disposable, per-run host temp directory this process creates and
  deletes for that run only (`archive.py` extracts the repo's tarball into
  it with tar-slip protection) — not a persistent or otherwise-meaningful
  host path, and never mounted read/write back out to anywhere durable.
  Docker's `put_archive` API was tried first but refuses to write into a
  read-only container even onto a tmpfs target, which is why the bind
  mount exists at all.
- Resource limits (memory, CPU, pids), `--cap-drop=ALL`,
  `--security-opt no-new-privileges`, a **read-only root filesystem**, and a
  non-root user are enforced on every sandbox container. The only writable
  paths are that bind-mounted working directory and a `tmpfs` at the
  sandbox user's home (owned by uid/gid 1000, not root — otherwise
  pip/npm's own cache writes fail with a permission error even under the
  correct user).
- All Docker operations go through the official `docker` Python SDK, never
  `subprocess` with an interpolated shell string, to remove command
  injection as an attack class.
- A hard wall-clock timeout (`sandbox_timeout_seconds`, default 300s)
  applies independently to the install step and the test step, enforced by
  running each `exec` in a worker thread and bounding it with
  `Future.result(timeout=...)` — the container is force-removed regardless
  of which step it was on, so a hung install can't hold resources
  indefinitely.
- All of the above — including the two-phase network split below — was
  verified against real containers, not just read from the code: the
  install phase reaching the network while genuinely resource-capped, the
  test phase running with `--network` disconnected, a hung/uninstallable
  dependency correctly producing `TIMEOUT`/`FAILED` rather than hanging
  forever, and a real passing test suite correctly producing `PASSED`, for
  both the Python and Node sandbox images.

## Network policy tradeoff (accepted for MVP)

Running `pip install` / `npm install` requires registry access, but test
execution should not have arbitrary network access. MVP splits sandbox
execution into two phases: install (network on) and test run
(`--network none`). This is a known compromise — a malicious `postinstall`
script still has network access during the install phase. Documented future
hardening: route installs through an allowlisted registry proxy, or run
installs in a stricter (e.g. gVisor/Kata) runtime.

## Docker socket access

The sandbox currently runs synchronously inside the API process
(`docker.from_env()` in `docker_runner.py`) rather than a separate worker —
consistent with the rest of the MVP's "no background job queue until
something actually needs one" approach (see scanner/service.py). Docker
socket access is inherently equivalent to host root, so this matters: when
this moves into its own container (the docker-compose `api` service has a
commented-out, not-on-by-default socket mount for exactly this), the
socket should go to a dedicated worker process, not the API process
itself. Post-MVP hardening: rootless Docker, a gVisor/Kata runtime class
for the sandbox containers, or moving sandbox execution to a dedicated,
network-isolated host.

## Secrets

- GitHub OAuth tokens are encrypted at rest (Fernet,
  `app/core/security.py`) and are never included in any API response body.
- The `ANTHROPIC_API_KEY`, `TOKEN_ENCRYPTION_KEY`, `SESSION_SECRET_KEY` and
  GitHub OAuth client secret live only in backend environment variables —
  the frontend never receives them.

## Path handling

Manifest discovery and any file-copy operations reject `../` traversal and
symlinks that resolve outside the cloned repository's workspace directory.

## What this MVP does not yet do

- No stronger-than-namespaces sandbox runtime (gVisor/Kata) — accepted MVP
  risk given Docker default isolation, revisit before handling more
  adversarial or high-value repositories.
- No egress allowlisting for the install phase — a malicious `postinstall`
  script (npm) or build-time hook (pip) still has full network access
  during that phase, which is the one documented, deliberate gap in the
  network policy above.
- No per-tenant resource quotas beyond per-container limits.
- The Python sandbox image bakes in `pytest` (most real repos don't
  declare their test runner in `requirements.txt` at all — it's assumed
  to already be installed), so the MVP is implicitly pytest-only for
  Python; a repo using a different runner (nose, unittest via a custom
  entrypoint, etc.) won't have it available. The Node image makes no such
  assumption — `npm test` runs whatever script the repo itself defines.
