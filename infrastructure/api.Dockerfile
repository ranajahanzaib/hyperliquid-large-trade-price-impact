FROM rust:1-slim-bookworm AS builder

WORKDIR /build
COPY Cargo.toml Cargo.lock ./
COPY crates ./crates

RUN cargo build --release --locked -p impact-api

FROM debian:bookworm-slim AS runtime

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --create-home --home-dir /app --shell /usr/sbin/nologin app

WORKDIR /app
COPY --from=builder /build/target/release/impact-api /usr/local/bin/impact-api

ENV IMPACT_PROJECT_ROOT=/app \
    IMPACT_API_HOST=0.0.0.0 \
    IMPACT_API_PORT=8787 \
    RUST_LOG=impact_api=info,tower_http=info

USER app
EXPOSE 8787

HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8787/api/v1/health || exit 1

CMD ["impact-api"]
