# Sandbox image for running an untrusted repository's Node/npm test suite.
# Built once, reused per scan; the repository contents are copied in at
# container-creation time by the sandbox orchestrator (app/services/sandbox),
# never baked into this image.
FROM node:20-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# node:20-slim already ships a non-root "node" user at uid 1000; reuse it
# instead of creating a conflicting one.
USER node
WORKDIR /workspace

CMD ["sleep", "infinity"]
