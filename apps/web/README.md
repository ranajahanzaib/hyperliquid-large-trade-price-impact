# Web application

This Next.js application is the user interface for Impact Observatory. It reads source and local-file coverage through the same-origin `/api/v1/coverage` route; the route proxies requests to the local Axum API.

From the repository root, use `make dev` to start the API and web development server. Use `make build` to create a production build. See the [root README](../../README.md) for setup, data commands, and research limitations.
