FROM debian:trixie-slim

ENV DEBIAN_FRONTEND=noninteractive \
    RUSTUP_HOME=/usr/local/rustup \
    CARGO_HOME=/usr/local/cargo \
    BLOOD_HOME=/opt/blood \
    RIPPOPE_DEBUG_DIR=/opt/rippope/debug \
    BLOOD_CC=/usr/bin/clang \
    PATH=/usr/local/cargo/bin:/opt/blood/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    clang \
    g++ \
    libclang1 \
    libclang-dev \
    lld \
    python3 \
    util-linux \
    && rm -rf /var/lib/apt/lists/*

RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain stable --no-modify-path \
    && chmod -R a+rX /usr/local/rustup /usr/local/cargo

RUN curl -fsSL -o /tmp/blood-install.sh https://github.com/anomalyco/blood/raw/v0.0.19/tools/install/install.sh \
    && sh /tmp/blood-install.sh --version 0.0.19 --root /opt/blood \
    && rm -f /tmp/blood-install.sh \
    && chmod -R a+rX /opt/blood

RUN mkdir -p /opt/rippope/debug /tmp/rippope && chmod 755 /opt/rippope/debug /tmp/rippope
COPY resources/debug/ /opt/rippope/debug/
COPY sandbox/runner.py /opt/rippope/runner.py
RUN chmod 755 /opt/rippope/runner.py

WORKDIR /tmp
