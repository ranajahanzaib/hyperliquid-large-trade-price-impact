use axum::{Json, Router, extract::State, http::StatusCode, routing::get};
use serde::{Deserialize, Serialize};
use std::{
    collections::HashSet,
    env, fs, io,
    net::SocketAddr,
    path::{Path, PathBuf},
    sync::Arc,
};
use tokio::net::TcpListener;

#[derive(Clone)]
struct AppState {
    root: PathBuf,
}

#[derive(Deserialize)]
struct SourceManifest {
    source: String,
    revision: String,
    license: String,
    files: Vec<SourceFile>,
}

#[derive(Deserialize)]
struct SourceFile {
    path: String,
    size_bytes: Option<u64>,
}

#[derive(Serialize)]
struct Health {
    status: &'static str,
    service: &'static str,
    api_version: &'static str,
}

#[derive(Serialize)]
struct CoverageResponse {
    source: String,
    source_revision: String,
    license: String,
    source_file_count: usize,
    datasets: Vec<DatasetCoverage>,
}

#[derive(Serialize)]
struct DatasetCoverage {
    dataset: String,
    source_files: usize,
    source_size_bytes: u64,
    source_first_day: Option<String>,
    source_last_day: Option<String>,
    local_files: usize,
    local_size_bytes: u64,
    schema_validated_files: usize,
    local_state: &'static str,
}

#[tokio::main]
async fn main() -> io::Result<()> {
    tracing_subscriber::fmt()
        .with_env_filter(
            env::var("RUST_LOG").unwrap_or_else(|_| "impact_api=info,tower_http=info".into()),
        )
        .init();

    let root = env::var_os("IMPACT_PROJECT_ROOT")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../.."));
    let host = env::var("IMPACT_API_HOST").unwrap_or_else(|_| "127.0.0.1".to_string());
    let port = env::var("IMPACT_API_PORT")
        .ok()
        .and_then(|value| value.parse().ok())
        .unwrap_or(8787);
    let address: SocketAddr = format!("{host}:{port}").parse().map_err(io::Error::other)?;
    let state = Arc::new(AppState { root });

    let app = Router::new()
        .route("/api/v1/health", get(health))
        .route("/api/v1/coverage", get(coverage))
        .route("/api/v1/openapi.json", get(openapi))
        .with_state(state);

    let listener = TcpListener::bind(address).await?;
    tracing::info!(%address, "Impact Observatory API listening");
    axum::serve(listener, app)
        .with_graceful_shutdown(async {
            let _ = tokio::signal::ctrl_c().await;
        })
        .await
}

async fn health() -> Json<Health> {
    Json(Health {
        status: "ok",
        service: "impact-observatory-api",
        api_version: "v1",
    })
}

async fn coverage(
    State(state): State<Arc<AppState>>,
) -> Result<Json<CoverageResponse>, (StatusCode, String)> {
    let manifest_path = state.root.join("data/manifests/source-files.json");
    let content = fs::read(&manifest_path).map_err(internal_error)?;
    let manifest: SourceManifest = serde_json::from_slice(&content).map_err(internal_error)?;
    let datasets = ["fills_perp", "candles_1m", "orderbooks_perps"]
        .into_iter()
        .map(|name| {
            dataset_coverage(
                name,
                &manifest.files,
                &state.root.join("data/raw"),
                &state.root,
            )
        })
        .collect::<io::Result<Vec<_>>>()
        .map_err(internal_error)?;
    Ok(Json(CoverageResponse {
        source: manifest.source,
        source_revision: manifest.revision,
        license: manifest.license,
        source_file_count: manifest.files.len(),
        datasets,
    }))
}

async fn openapi() -> Json<serde_json::Value> {
    Json(serde_json::json!({
        "openapi": "3.1.0",
        "info": { "title": "Impact Observatory API", "version": "1.0.0" },
        "paths": {
            "/api/v1/health": { "get": { "summary": "Service health" } },
            "/api/v1/coverage": { "get": { "summary": "Source and local file coverage" } }
        }
    }))
}

fn dataset_coverage(
    name: &str,
    files: &[SourceFile],
    raw_root: &Path,
    project_root: &Path,
) -> io::Result<DatasetCoverage> {
    let source: Vec<_> = files
        .iter()
        .filter(|file| file.path.starts_with(&format!("{name}/")))
        .collect();
    let mut days: Vec<_> = source
        .iter()
        .filter_map(|file| date_from_path(&file.path))
        .collect();
    days.sort();
    let local_root = raw_root.join(name);
    let (local_files, local_size_bytes) = scan_files(&local_root)?;
    let schema_validated_files = validated_files(name, project_root)?;
    Ok(DatasetCoverage {
        dataset: name.to_string(),
        source_files: source.len(),
        source_size_bytes: source.iter().filter_map(|file| file.size_bytes).sum(),
        source_first_day: days.first().cloned(),
        source_last_day: days.last().cloned(),
        local_files,
        local_size_bytes,
        schema_validated_files,
        local_state: match (local_files, schema_validated_files) {
            (0, _) => "not_downloaded",
            (local, validated) if validated >= local => "schema_validated",
            _ => "downloaded_unvalidated",
        },
    })
}

fn validated_files(dataset: &str, project_root: &Path) -> io::Result<usize> {
    let log = project_root.join("data/manifests/ingestion-runs.jsonl");
    if !log.is_file() {
        return Ok(0);
    }
    let prefix = format!("data/raw/{dataset}/");
    let mut paths = HashSet::new();
    for line in fs::read_to_string(log)?
        .lines()
        .filter(|line| !line.trim().is_empty())
    {
        let Ok(value) = serde_json::from_str::<serde_json::Value>(line) else {
            continue;
        };
        let valid = value
            .get("schema_valid")
            .and_then(serde_json::Value::as_bool)
            == Some(true);
        let local_path = value.get("local_path").and_then(serde_json::Value::as_str);
        if valid && let Some(path) = local_path.filter(|path| path.starts_with(&prefix)) {
            paths.insert(path.to_string());
        }
    }
    Ok(paths.len())
}

fn scan_files(path: &Path) -> io::Result<(usize, u64)> {
    if !path.exists() {
        return Ok((0, 0));
    }
    let mut count = 0;
    let mut size = 0;
    for entry in fs::read_dir(path)? {
        let entry = entry?;
        let metadata = entry.metadata()?;
        if metadata.is_dir() {
            let (child_count, child_size) = scan_files(&entry.path())?;
            count += child_count;
            size += child_size;
        } else if entry
            .path()
            .extension()
            .is_some_and(|extension| extension == "parquet")
        {
            count += 1;
            size += metadata.len();
        }
    }
    Ok((count, size))
}

fn date_from_path(path: &str) -> Option<String> {
    path.as_bytes().windows(10).find_map(|bytes| {
        let value = std::str::from_utf8(bytes).ok()?;
        if value.as_bytes().get(4) != Some(&b'-') || value.as_bytes().get(7) != Some(&b'-') {
            return None;
        }
        let date = value.replace('-', "");
        (date.len() == 8 && date.bytes().all(|byte| byte.is_ascii_digit()))
            .then(|| value.to_string())
    })
}

fn internal_error(error: impl std::fmt::Display) -> (StatusCode, String) {
    tracing::error!(%error, "coverage request failed");
    (
        StatusCode::INTERNAL_SERVER_ERROR,
        "Coverage metadata is unavailable".to_string(),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn date_parser_extracts_iso_partition_dates() {
        assert_eq!(
            date_from_path("candles_1m/data_2026-11-17.parquet"),
            Some("2026-11-17".into())
        );
        assert_eq!(date_from_path("candles_1m/no-date.parquet"), None);
    }

    #[test]
    fn file_scan_reports_only_parquet_files() {
        let path = std::env::temp_dir().join(format!("impact-api-test-{}", std::process::id()));
        fs::create_dir_all(&path).unwrap();
        fs::write(path.join("sample.parquet"), b"abc").unwrap();
        fs::write(path.join("ignored.txt"), b"not parquet").unwrap();
        assert_eq!(scan_files(&path).unwrap(), (1, 3));
        fs::remove_dir_all(path).unwrap();
    }
}
