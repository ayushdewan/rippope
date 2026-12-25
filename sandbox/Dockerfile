FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    RIPPOPE_DEBUG_DIR=/opt/rippope/debug \
    BLOOD_CC=/usr/bin/clang

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    clang \
    libc++-dev \
    libc++abi-dev \
    libclang-dev \
    lld \
    python3 \
    rustc \
    util-linux \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /opt/rippope/debug /run/rippope && chmod 700 /run/rippope
COPY resources/debug/ /opt/rippope/debug/
COPY sandbox/runner.py /opt/rippope/runner.py
RUN chmod 755 /opt/rippope/runner.py

WORKDIR /tmp
