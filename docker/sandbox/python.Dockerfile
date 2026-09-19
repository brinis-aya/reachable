# Sandbox image for running an untrusted repository's Python test suite.
# Built once, reused per scan; the repository contents are copied in at
# container-creation time by the sandbox orchestrator (app/services/sandbox),
# never baked into this image.
FROM python:3.12-slim

# pytest is the de facto standard Python test runner and most real repos
# don't declare it in requirements.txt (it's a dev-only tool, often just
# assumed to be installed separately) -- baking it in here is what makes
# `python -m pytest` actually available for the test-execution step.
# Installed system-wide (as root, before creating/switching to the
# sandbox user) rather than with --user: the runtime container mounts a
# tmpfs over the sandbox user's home directory, which would shadow
# anything installed under it at build time.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir --no-warn-script-location pytest \
    && useradd --create-home --uid 1000 sandbox

USER sandbox
WORKDIR /workspace

CMD ["sleep", "infinity"]
