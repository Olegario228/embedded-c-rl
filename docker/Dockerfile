# Minimal image for grading: gcc + libc headers + coreutils (for `timeout`). No network at run time.
FROM debian:bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends gcc libc6-dev libubsan1 coreutils \
 && rm -rf /var/lib/apt/lists/*
