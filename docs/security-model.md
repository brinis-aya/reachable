# Security model (MVP)

Reachable executes code and test suites from repositories it does not
control. This document tracks the specific decisions made to contain that
risk, and the tradeoffs accepted for the MVP.

## Untrusted code execution

- Repository test suites run only inside the Docker sandbox
  (`backend/app/services/sandbox`), never on the API/worker host.
- Sandbox containers are created from the fixed images in
  `docker/sandbox/*.Dockerfile`; repo contents are copied in, never baked
  into the image or bind-mounted read/write from the host.
- Resource limits (memory, CPU, pids), `--cap-drop=ALL`,
  `--security-opt no-new-privileges`, read-only root filesystem, and a
  non-root user are enforced on every sandbox container.
- All Docker operations go through the official `docker` Python SDK, never
  `subprocess` with an interpolated shell string, to remove command
  injection as an attack class.

## Network policy tradeoff (accepted for MVP)

Running `pip install` / `npm install` requires registry access, but test
execution should not have arbitrary network access. MVP splits sandbox
execution into two phases: install (network on) and test run
(`--network none`). This is a known compromise — a malicious `postinstall`
script still has network access during the install phase. Documented future
hardening: route installs through an allowlisted registry proxy, or run
installs in a stricter (e.g. gVisor/Kata) runtime.

## Docker socket access

The worker process needs access to the Docker daemon to create sandbox
containers. Docker socket access is inherently equivalent to host root, so
it is never granted to the main API process — only to the worker, and the
compose file requires it to be uncommented explicitly rather than being on
by default. Post-MVP hardening: rootless Docker, or a gVisor/Kata runtime
class for the sandbox containers, or moving sandbox execution to a
dedicated, network-isolated host.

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
- No egress allowlisting for the install phase.
- No per-tenant resource quotas beyond per-container limits.
