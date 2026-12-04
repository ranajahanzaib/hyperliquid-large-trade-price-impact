# Deployment

Run `make build` from the repository root to create the web production build. The application does not require exchange credentials or a live market connection. The current API exposes health and coverage metadata only; it does not expose research results or data-download operations. Any public deployment that adds downloads or research jobs should include explicit resource limits and access controls.
