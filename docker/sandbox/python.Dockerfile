# Sandbox image for running an untrusted repository's Python test suite.
# Built once, reused per scan; the repository contents are copied in at
# container-creation time by the sandbox orchestrator (app/services/sandbox),
# never baked into this image.
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 sandbox

USER sandbox
WORKDIR /workspace

CMD ["sleep", "infinity"]
