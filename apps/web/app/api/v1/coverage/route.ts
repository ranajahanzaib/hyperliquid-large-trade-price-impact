type CoveragePayload = {
  source_file_count: number;
  source_revision: string;
  datasets: Array<{
    dataset: string;
    source_files: number;
    local_files: number;
    local_size_bytes: number;
    local_state: string;
    source_first_day: string | null;
    source_last_day: string | null;
  }>;
};

export async function GET(request: Request) {
  // Reading the request URL makes this a request-time proxy; coverage can change after ingestion.
  void request.url;
  const apiRoot = process.env.IMPACT_API_URL ?? "http://127.0.0.1:8787";
  try {
    const response = await fetch(`${apiRoot}/api/v1/coverage`, {
      cache: "no-store",
      signal: AbortSignal.timeout(2500),
    });
    const payload = (await response.json()) as
      | CoveragePayload
      | { error: string };
    return Response.json(payload, {
      status: response.status,
      headers: { "Cache-Control": "no-store" },
    });
  } catch {
    return Response.json(
      {
        error:
          "Research API is unavailable. Start the workspace with `make dev`.",
      },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }
}
