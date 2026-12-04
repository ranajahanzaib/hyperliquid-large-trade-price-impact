.PHONY: setup discover plan ingest dev build test lint

setup:
	uv sync
	cd apps/web && pnpm install --frozen-lockfile

discover:
	uv run impact discover --refresh

plan:
	uv run impact plan --dataset fills_perp --venue hyperliquid

ingest:
	uv run impact ingest --dataset fills_perp --venue hyperliquid --day $(DAY)

dev:
	./scripts/dev.sh

build:
	cd apps/web && ./node_modules/.bin/next build

test:
	cargo test --workspace
	uv run pytest

lint:
	cargo fmt --all --check
	cd apps/web && ./node_modules/.bin/eslint
