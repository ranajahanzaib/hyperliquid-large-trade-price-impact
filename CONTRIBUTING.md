# Contributing

Contributions that improve data integrity, reproducibility, accessibility, or documentation are welcome. Open an issue to discuss large changes before implementation.

## Development setup

Install the Rust, Python/uv, Node.js, and pnpm toolchains, then run:

```bash
make setup
```

Run the application locally with `make dev`. Setup and commands are documented in the [README](README.md).

## Changes and verification

- Add deterministic tests for analytical changes and label synthetic fixtures clearly.
- Preserve source identifiers, timestamp precision, and quote-currency units.
- Keep observational findings separate from causal claims; do not add fabricated market results.
- Run `make test`, `make lint`, and `make build` for changes that affect those components.
- Update user-facing documentation when commands, data handling, or result interpretation changes.

Open a pull request with a concise summary, relevant context, and the checks run. Use the GitHub issue templates for bug reports and feature proposals.
