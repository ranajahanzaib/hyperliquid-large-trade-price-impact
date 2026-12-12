FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

RUN useradd --system --create-home --home-dir /app --shell /usr/sbin/nologin app

WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY impact_observatory ./impact_observatory

RUN uv sync --locked --no-dev \
    && chown -R app:app /app

USER app

ENTRYPOINT ["uv", "run", "--no-sync", "impact"]
CMD ["--help"]
