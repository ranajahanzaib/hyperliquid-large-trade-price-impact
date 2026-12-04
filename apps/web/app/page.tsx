"use client";

import { useEffect, useState } from "react";

const nav = [
  "Overview",
  "Trade Explorer",
  "Event Study",
  "Impact Curves",
  "Liquidity Response",
  "Persistence",
  "Venue Comparison",
  "Research Lab",
  "Data Coverage",
  "Methodology",
];
const initialParam = (key: string, fallback: string) =>
  typeof window === "undefined"
    ? fallback
    : new URLSearchParams(window.location.search).get(key) || fallback;

function Icon({ name }: { name: string }) {
  const paths: Record<string, string> = {
    grid: "M3 3h7v7H3z M14 3h7v7h-7z M14 14h7v7h-7z M3 14h7v7H3z",
    search: "m20 20-4.5-4.5 M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0Z",
    chart: "M3 3v18h18 M8 15l4-4 4 3 5-7",
    book: "M4 4.5A2.5 2.5 0 0 1 6.5 2H20v18H6.5A2.5 2.5 0 0 1 4 17.5z M4 17h16 M8 6h8 M8 10h6",
    wave: "M2 12h4l3-9 5 18 3-9h5",
    clock: "M12 8v4l3 2 M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0",
    layers: "m12 2 9 5-9 5-9-5 9-5z M3 12l9 5 9-5 M3 17l9 5 9-5",
    flask:
      "M9 3h6 M10 3v6l-5.5 9.5A2 2 0 0 0 6.2 21h11.6a2 2 0 0 0 1.7-2.5L14 9V3 M8 15h8",
    database:
      "M12 3c5 0 9 1.3 9 3s-4 3-9 3-9-1.3-9-3 4-3 9-3z M3 6v12c0 1.7 4 3 9 3s9-1.3 9-3V6 M3 12c0 1.7 4 3 9 3s9-1.3 9-3",
    info: "M12 11v6 M12 7h.01 M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0Z",
  };
  return (
    <svg
      width="17"
      height="17"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d={paths[name] || paths.grid} />
    </svg>
  );
}

export default function Home() {
  const [active, setActive] = useState(
    () =>
      nav.find(
        (item) =>
          item.toLowerCase().replaceAll(" ", "-") ===
          initialParam("view", "overview"),
      ) || "Overview",
  );
  const [market, setMarket] = useState(() =>
    initialParam("market", "All markets"),
  );
  const [side, setSide] = useState(() => initialParam("side", "Both sides"));
  const [minimum, setMinimum] = useState(() =>
    initialParam("minimum", "100000").replace(/[^0-9]/g, ""),
  );
  const [responseMode, setResponseMode] = useState("Direction-adjusted");
  const [period, setPeriod] = useState(() =>
    initialParam("period", "Available coverage"),
  );
  const [notice, setNotice] = useState("");
  const [localFiles, setLocalFiles] = useState<number | null>(null);
  const [localCoverage, setLocalCoverage] = useState<Record<string, number>>(
    {},
  );
  const [sourceFileCount, setSourceFileCount] = useState<number | null>(null);
  const [apiUnavailable, setApiUnavailable] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/v1/coverage", { cache: "no-store", signal: controller.signal })
      .then(async (response) => {
        const payload = await response.json();
        if (!response.ok) throw new Error("coverage unavailable");
        setSourceFileCount(payload.source_file_count);
        setLocalFiles(
          payload.datasets.reduce(
            (total: number, dataset: { local_files: number }) =>
              total + dataset.local_files,
            0,
          ),
        );
        setLocalCoverage(
          Object.fromEntries(
            payload.datasets.map(
              (dataset: { dataset: string; local_files: number }) => [
                dataset.dataset,
                dataset.local_files,
              ],
            ),
          ),
        );
      })
      .catch(() => {
        if (!controller.signal.aborted) setApiUnavailable(true);
      });
    return () => controller.abort();
  }, []);
  useEffect(() => {
    const params = new URLSearchParams({
      view: active.toLowerCase().replaceAll(" ", "-"),
      market,
      side,
      minimum,
      period,
    });
    history.replaceState(null, "", `?${params.toString()}`);
  }, [active, market, side, minimum, period]);
  const pageCopy: Record<string, [string, string]> = {
    Overview: [
      "Market response overview",
      "Historical event study · Hyperliquid perpetuals",
    ],
    "Trade Explorer": [
      "Trade explorer",
      "Inspect source fills after selecting a locally ingested period.",
    ],
    "Event Study": [
      "Event study",
      "Compare observed responses by aggressor direction and horizon.",
    ],
    "Impact Curves": [
      "Trade size response",
      "Estimate conditional size response from observed events.",
    ],
    "Liquidity Response": [
      "Liquidity disruption & recovery",
      "Minute sampled order-book evidence · snapshots begin 15 Dec 2025.",
    ],
    Persistence: [
      "Observed response persistence",
      "Track retained movement and reversal across supported horizons.",
    ],
    "Venue Comparison": [
      "Venue comparison",
      "Compare only instruments with supportable coverage and sample sizes.",
    ],
    "Research Lab": [
      "Research lab",
      "Configure a reproducible study against locally processed observations.",
    ],
    "Data Coverage": [
      "Data coverage & quality",
      "Source coverage is distinct from data downloaded and processed locally.",
    ],
    Methodology: [
      "Research methodology",
      "Definitions, alignment rules, uncertainty, and limits of inference.",
    ],
  };
  const [title, subtitle] = pageCopy[active];

  return (
    <div className="shell">
      <aside className="sidebar">
        <a className="brand" href="#overview">
          <span className="brandMark">IO</span>
          <span>
            <b>Impact Observatory</b>
            <small>RESEARCH PLATFORM</small>
          </span>
        </a>
        <div className="workspace">
          <span className="liveDot" /> HISTORICAL RESEARCH{" "}
          <span className="chevron">⌄</span>
        </div>
        <div className="navLabel">WORKSPACE</div>
        <nav aria-label="Research sections">
          {nav.map((item, i) => (
            <button
              key={item}
              className={`navItem ${active === item ? "selected" : ""}`}
              aria-current={active === item ? "page" : undefined}
              onClick={() => setActive(item)}
            >
              <Icon
                name={
                  [
                    "grid",
                    "search",
                    "chart",
                    "chart",
                    "wave",
                    "clock",
                    "layers",
                    "flask",
                    "database",
                    "info",
                  ][i]
                }
              />
              <span>{item}</span>
              {item === "Data Coverage" && <i className="navBadge">!</i>}
            </button>
          ))}
        </nav>
        <div className="sidebarBottom">
          <div className="coverageMini">
            <div className="miniHead">
              <Icon name="database" />
              <span>DATASET STATUS</span>
            </div>
            <strong>
              {apiUnavailable
                ? "API unavailable"
                : localFiles === null
                  ? "Checking local data"
                  : localFiles === 0
                    ? "Not ingested"
                    : `${localFiles} source file${localFiles === 1 ? "" : "s"}`}
            </strong>
            <p>
              {apiUnavailable
                ? "Start the local API to inspect coverage."
                : sourceFileCount === null
                  ? "Reading the discovered source manifest."
                  : `${sourceFileCount.toLocaleString()} source file${sourceFileCount === 1 ? "" : "s"} · ${localFiles ?? 0} local file${localFiles === 1 ? "" : "s"}.`}
            </p>
            <button onClick={() => setActive("Data Coverage")}>
              View coverage <span>→</span>
            </button>
          </div>
          <div className="userRow">
            <div className="avatar">R</div>
            <div>
              <b>Research workspace</b>
              <small>Local analysis</small>
            </div>
            <span className="dots">···</span>
          </div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="crumb">
            Research <span>/</span> <b>{active}</b>
          </div>
          <div className="topActions">
            <span className="utc">
              <span className="liveDot" /> HISTORICAL DATA
            </span>
            <button
              className="iconButton"
              title="Methodology"
              onClick={() => setActive("Methodology")}
            >
              <Icon name="info" />
            </button>
            <button
              className="exportButton"
              onClick={() =>
                setNotice(
                  "Exports become available when locally ingested observations match these filters.",
                )
              }
            >
              Export <span>⌄</span>
            </button>
          </div>
        </header>
        <div className="content" id="overview">
          <section className="pageIntro">
            <div>
              <div className="eyebrow">
                <span className="accentLine" />
                LARGE TRADE & MARKET RESPONSE INTELLIGENCE
              </div>
              <h1>{title}</h1>
              <p>{subtitle}</p>
            </div>
            <button
              className="methodButton"
              onClick={() => setActive("Methodology")}
            >
              <Icon name="book" /> Methodology <span>↗</span>
            </button>
          </section>

          <section className="filterBar" aria-label="Research filters">
            <div className="filterTitle">
              <span className="filterGlyph">☷</span>
              <b>Research filters</b>
              <span className="filterDivider" />
            </div>
            <label>
              PERIOD{" "}
              <select
                aria-label="Period"
                value={period}
                onChange={(e) => setPeriod(e.target.value)}
              >
                <option>Available coverage</option>
                <option>Last 30 days</option>
                <option>Custom range</option>
              </select>
            </label>
            <label>
              MARKET{" "}
              <select
                aria-label="Market"
                value={market}
                onChange={(e) => setMarket(e.target.value)}
              >
                <option>All markets</option>
                <option>BTC</option>
                <option>ETH</option>
              </select>
            </label>
            <label>
              AGGRESSOR{" "}
              <select
                aria-label="Aggressor side"
                value={side}
                onChange={(e) => setSide(e.target.value)}
              >
                <option>Both sides</option>
                <option>Buy</option>
                <option>Sell</option>
              </select>
            </label>
            <label>
              MIN. QUOTE NOTIONAL{" "}
              <div className="numberInput">
                <input
                  aria-label="Minimum quote notional"
                  inputMode="numeric"
                  value={minimum}
                  onChange={(e) =>
                    setMinimum(e.target.value.replace(/[^0-9]/g, ""))
                  }
                />
              </div>
            </label>
            <button
              className="resetButton"
              onClick={() => {
                setMarket("All markets");
                setSide("Both sides");
                setMinimum("100000");
                setPeriod("Available coverage");
                setNotice("Filters reset.");
              }}
            >
              Reset
            </button>
          </section>

          {notice && (
            <div className="notice" role="status">
              {notice}
              <button onClick={() => setNotice("")} aria-label="Dismiss">
                ×
              </button>
            </div>
          )}
          {active === "Overview" ? (
            <>
              <section className="statusBanner">
                <span className="statusIcon">
                  <Icon name="database" />
                </span>
                <div>
                  <b>
                    {apiUnavailable
                      ? "Local research API is unavailable"
                      : localFiles
                        ? `${localFiles} local source file${localFiles === 1 ? "" : "s"} found`
                        : "No local research data yet"}
                  </b>
                  <p>
                    {apiUnavailable
                      ? "Start the API and web app with make dev to load local coverage."
                      : sourceFileCount === null
                        ? "Reading source and local coverage…"
                        : `${sourceFileCount.toLocaleString()} source file${sourceFileCount === 1 ? "" : "s"} discovered at the pinned revision. ${localFiles ?? 0} local Parquet file${localFiles === 1 ? "" : "s"}; analytical outputs are not yet materialized.`}
                  </p>
                </div>
                <button onClick={() => setActive("Data Coverage")}>
                  View coverage <span>→</span>
                </button>
              </section>

              <section className="kpiGrid" aria-label="Research metrics">
                <Metric
                  label="QUALIFYING EVENTS"
                  value="—"
                  note="No local observations"
                  icon="layers"
                />
                <Metric
                  label="QUALIFYING NOTIONAL"
                  value="—"
                  note="USD normalization pending"
                  icon="database"
                />
                <Metric
                  label="MEDIAN DIRECTION-ADJUSTED"
                  value="—"
                  unit="bps"
                  note="Requires eligible events"
                  icon="wave"
                />
                <Metric
                  label="MEDIAN ABNORMAL RESPONSE"
                  value="—"
                  unit="bps"
                  note="Benchmark coverage pending"
                  icon="chart"
                />
              </section>

              <section className="primaryGrid">
                <article className="panel responsePanel">
                  <div className="panelHeading">
                    <div>
                      <div className="sectionKicker">EVENT-TIME RESPONSE</div>
                      <h2>Observed price response</h2>
                      <p>
                        Pre-event baseline to subsequent eligible observations
                      </p>
                    </div>
                    <div className="chartControls">
                      {["Direction-adjusted", "Raw", "Abnormal"].map((mode) => (
                        <button
                          key={mode}
                          className={responseMode === mode ? "activePill" : ""}
                          aria-pressed={responseMode === mode}
                          onClick={() => setResponseMode(mode)}
                        >
                          {mode}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="chartLegend">
                    <span>
                      <i className="dot teal" />
                      Aggressive buys
                    </span>
                    <span>
                      <i className="dot rose" />
                      Aggressive sells
                    </span>
                    <span className="qualityTag">95% CI · unavailable</span>
                  </div>
                  <div className="emptyChart">
                    <div className="chartGridLines">
                      <i />
                      <i />
                      <i />
                      <i />
                    </div>
                    <div className="chartZero">
                      <span>0 bps</span>
                    </div>
                    <div className="chartEmptyMessage">
                      <div className="chartIcon">
                        <Icon name="chart" />
                      </div>
                      <b>{responseMode} response unavailable</b>
                      <span>
                        Ingest historical fills and candles to calculate
                        observed responses.
                      </span>
                      <button onClick={() => setActive("Data Coverage")}>
                        Review data coverage <span>→</span>
                      </button>
                    </div>
                    <div className="xTicks">
                      <span>−30m</span>
                      <span>−15m</span>
                      <span>0</span>
                      <span>+15m</span>
                      <span>+30m</span>
                    </div>
                  </div>
                  <div className="chartFooter">
                    <span>Baseline: last eligible pre-event trade</span>
                    <span>Sampling: completed 1m candle close</span>
                    <span>Results are observational</span>
                  </div>
                </article>
                <article className="panel coveragePanel">
                  <div className="panelHeading">
                    <div>
                      <div className="sectionKicker">SOURCE COVERAGE</div>
                      <h2>Available data</h2>
                      <p>Hugging Face snapshot · CC BY 4.0</p>
                    </div>
                    <button
                      className="moreButton"
                      aria-label="Coverage options"
                      onClick={() => setActive("Data Coverage")}
                    >
                      ···
                    </button>
                  </div>
                  <div className="coverageRange">
                    <div className="rangeTop">
                      <span>Perpetual fills</span>
                      <b>18 Nov 2025 — 17 Nov 2026</b>
                    </div>
                    <div className="rangeLine">
                      <i style={{ left: "0%", width: "100%" }} />
                      <span className="rangeStart" />
                      <span className="rangeEnd" />
                    </div>
                    <div className="rangeLabels">
                      <span>Nov ’25</span>
                      <span>Mar ’26</span>
                      <span>Jul ’26</span>
                      <span>Nov ’26</span>
                    </div>
                  </div>
                  <div className="coverageRange">
                    <div className="rangeTop">
                      <span>1-minute candles</span>
                      <b>18 Nov 2025 — 17 Nov 2026</b>
                    </div>
                    <div className="rangeLine">
                      <i style={{ left: "0%", width: "100%" }} />
                      <span className="rangeStart" />
                      <span className="rangeEnd" />
                    </div>
                    <div className="rangeLabels">
                      <span>Nov ’25</span>
                      <span>Mar ’26</span>
                      <span>Jul ’26</span>
                      <span>Nov ’26</span>
                    </div>
                  </div>
                  <div className="coverageRange">
                    <div className="rangeTop">
                      <span>Perpetual order books</span>
                      <b>15 Dec 2025 — 17 Nov 2026</b>
                    </div>
                    <div className="rangeLine">
                      <i style={{ left: "8%", width: "92%" }} />
                      <span className="rangeStart" style={{ left: "8%" }} />
                      <span className="rangeEnd" />
                    </div>
                    <div className="rangeLabels">
                      <span>Nov ’25</span>
                      <span>Mar ’26</span>
                      <span>Jul ’26</span>
                      <span>Nov ’26</span>
                    </div>
                  </div>
                  <div className="coverageFoot">
                    <span>
                      <i className="dot blue" />
                      Source available
                    </span>
                    <span>
                      <i className="dot gray" />
                      Not downloaded locally
                    </span>
                  </div>
                </article>
              </section>

              <section className="secondaryGrid">
                <article className="panel smallPanel">
                  <div className="panelHeading">
                    <div>
                      <div className="sectionKicker">SIZE RESPONSE</div>
                      <h2>Trade size vs. response</h2>
                    </div>
                    <span className="unavailablePill">No observations</span>
                  </div>
                  <div className="scatterEmpty">
                    <div className="scatterAxes">
                      <span>Response (bps)</span>
                      <i />
                      <b>Trade notional · logarithmic scale</b>
                    </div>
                    <div>
                      <strong>Waiting for eligible events</strong>
                      <small>
                        Observed executions only · no fitted curve yet
                      </small>
                    </div>
                  </div>
                </article>
                <article className="panel smallPanel">
                  <div className="panelHeading">
                    <div>
                      <div className="sectionKicker">RECENT EVENTS</div>
                      <h2>Largest qualifying trades</h2>
                    </div>
                    <button
                      className="textLink"
                      onClick={() => setActive("Trade Explorer")}
                    >
                      Open explorer →
                    </button>
                  </div>
                  <div className="tableWrap">
                    <table>
                      <thead>
                        <tr>
                          <th>TIME (UTC)</th>
                          <th>MARKET</th>
                          <th>SIDE</th>
                          <th>NOTIONAL</th>
                          <th>RESPONSE</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <td colSpan={5}>
                            <div className="tableEmpty">
                              <Icon name="search" />
                              <span>No qualifying events in local data</span>
                            </div>
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </article>
              </section>

              <footer className="disclaimer">
                <span>
                  <Icon name="info" />
                </span>
                <p>
                  <b>Interpretation:</b> Event studies describe observed
                  associations in historical data. They do not identify causal
                  market impact. Minute-sampled order books cannot resolve
                  sub-minute liquidity changes. Missing observations are not
                  interpolated.
                </p>
                <button onClick={() => setActive("Methodology")}>
                  Read methodology →
                </button>
              </footer>
              <div className="bottomMeta">
                <span>
                  Impact Observatory <i /> Research workspace
                </span>
                <span>
                  Source snapshot: Hugging Face · 17 Nov 2026 <i />{" "}
                  <button onClick={() => setActive("Data Coverage")}>
                    Coverage details
                  </button>
                </span>
              </div>
            </>
          ) : (
            <ResearchSection
              name={active}
              setActive={setActive}
              onExport={() => setNotice("Configuration exported as JSON.")}
              localCoverage={localCoverage}
            />
          )}
        </div>
      </main>
    </div>
  );
}

function Metric({
  label,
  value,
  unit,
  note,
  icon,
}: {
  label: string;
  value: string;
  unit?: string;
  note: string;
  icon: string;
}) {
  return (
    <article className="metric">
      <div className="metricTop">
        <span>{label}</span>
        <Icon name={icon} />
      </div>
      <div className="metricValue">
        {value}
        <small>{unit}</small>
      </div>
      <div className="metricNote">
        <i /> {note}
      </div>
    </article>
  );
}

function ResearchSection({
  name,
  setActive,
  onExport,
  localCoverage,
}: {
  name: string;
  setActive: (name: string) => void;
  onExport: () => void;
  localCoverage: Record<string, number>;
}) {
  if (name === "Methodology")
    return (
      <section className="panel methodologyPage">
        <div className="sectionKicker">RESEARCH FRAMEWORK</div>
        <h2>How to read an event study</h2>
        <p className="methodLead">
          The analysis measures what happened around historical executions. It
          does not establish that a trade caused subsequent market movement.
        </p>
        <div className="methodGrid">
          <article>
            <span>01</span>
            <h3>Economic execution</h3>
            <p>
              Ordinary duplicated fills are reduced to the `crossed = true`
              aggressor-side record. Liquidation, ADL, TWAP and other
              exceptional mechanisms require separate event classifications.
            </p>
          </article>
          <article>
            <span>02</span>
            <h3>Pre-event baseline</h3>
            <p>
              Use the last eligible observation before the execution or a
              pre-event VWAP. Record timestamp, observation age and source.
              Never use the event execution itself as the default baseline.
            </p>
          </article>
          <article>
            <span>03</span>
            <h3>Observed response</h3>
            <p>
              Raw response is 10,000 × ln(Pt / P0) in basis points.
              Direction-adjusted response multiplies by +1 for buys and −1 for
              sells. These are separate from execution displacement.
            </p>
          </article>
          <article>
            <span>04</span>
            <h3>Sampling limits</h3>
            <p>
              One-minute candle closes are available only at interval
              completion. Order-book snapshots are approximately one minute
              apart and cannot resolve sub-minute liquidity recovery.
            </p>
          </article>
          <article>
            <span>05</span>
            <h3>Market adjustment</h3>
            <p>
              Benchmark-adjusted returns require a compatible instrument and
              interval. Any fitted coefficients must use pre-event observations
              only. Missing benchmark coverage remains missing.
            </p>
          </article>
          <article>
            <span>06</span>
            <h3>Inference</h3>
            <p>
              Overlapping events create dependence. Confidence intervals need
              cluster-aware methods and clear sample counts. Matched comparisons
              remain observational, not definitive causal estimates.
            </p>
          </article>
        </div>
        <div className="methodCallout">
          <Icon name="info" />
          <span>
            No estimates are currently available: local source files have not
            been ingested and validated.
          </span>
        </div>
      </section>
    );
  if (name === "Data Coverage")
    return (
      <section className="panel coveragePage">
        <div className="sectionKicker">SOURCE AND LOCAL COVERAGE</div>
        <h2>Dataset availability</h2>
        <p className="methodLead">
          The source inventory was discovered programmatically at revision
          6b40203b4363771c26d4b1ecfda7dca92263e3d4. Local files are counted from
          the workspace; a downloaded file is not necessarily a processed
          analytical partition.
        </p>
        <div className="coverageTable">
          <div className="coverageRow header">
            <span>DATASET</span>
            <span>SOURCE COVERAGE</span>
            <span>LOCAL FILES</span>
            <span>EXAMPLE LATEST FILE</span>
            <span>SIZE</span>
          </div>
          <div className="coverageRow">
            <b>Perpetual fills</b>
            <span>18 Nov 2025 — 17 Nov 2026</span>
            <span>{localCoverage.fills_perp ?? 0}</span>
            <span>fills_perp/hyperliquid/…</span>
            <span>354.7 MB</span>
          </div>
          <div className="coverageRow">
            <b>1-minute candles</b>
            <span>18 Nov 2025 — 17 Nov 2026</span>
            <span>{localCoverage.candles_1m ?? 0}</span>
            <span>candles_1m_2026-11-17</span>
            <span>7.6 MB</span>
          </div>
          <div className="coverageRow">
            <b>Perpetual order books</b>
            <span>15 Dec 2025 — 17 Nov 2026</span>
            <span>{localCoverage.orderbooks_perps ?? 0}</span>
            <span>orderbooks_perps_2026-11-17</span>
            <span>76.6 MB</span>
          </div>
        </div>
        <div className="methodCallout">
          <Icon name="database" />
          <span>
            Run <code>uv run impact discover --refresh</code> to refresh the
            file inventory. Inspect `impact plan` before choosing a file. The
            default retrieval ceiling is 50 MB per file.
          </span>
        </div>
        <div className="methodCallout">
          <Icon name="info" />
          <span>
            Hugging Face source snapshot is CC BY 4.0. The source dates are not
            local processed coverage. Latest sample file sizes are measured from
            source metadata.
          </span>
        </div>
      </section>
    );
  if (name === "Research Lab") return <ResearchConfig onExport={onExport} />;
  const descriptions: Record<string, string> = {
    "Trade Explorer":
      "Historical fills, execution markers, event table, and event-level integrity checks require locally ingested and normalized fills.",
    "Event Study":
      "Cohort response curves, confidence intervals, placebo checks and sample attrition require validated event-time observations.",
    "Impact Curves":
      "Size-response curves require eligible event observations, verified quote units and chronological model evaluation.",
    "Liquidity Response":
      "Spread and displayed-depth response require minute order-book snapshots. Recovery is only observable at snapshot resolution.",
    Persistence:
      "Retained response, retracement and censoring analysis require complete price follow-up and a predeclared reference horizon.",
    "Venue Comparison":
      "Venue comparisons require dynamic source venue discovery, compatible market definitions and matched sample conditions.",
  };
  return (
    <section className="panel sectionEmpty">
      <div className="sectionKicker">{name.toUpperCase()}</div>
      <h2>{name} research workspace</h2>
      <p>{descriptions[name]}</p>
      <div className="emptyResearch">
        <div className="chartIcon">
          <Icon name="database" />
        </div>
        <b>Insufficient local observations</b>
        <span>
          The source has metadata coverage, but no source files are currently
          downloaded and processed in this workspace.
        </span>
        <button onClick={() => setActive("Data Coverage")}>
          Review data coverage →
        </button>
      </div>
      <div className="methodCallout">
        <Icon name="info" />
        <span>
          Estimates will remain suppressed until the required observations,
          event definitions and provenance are available.
        </span>
      </div>
    </section>
  );
}

function ResearchConfig({ onExport }: { onExport: () => void }) {
  const [config, setConfig] = useState({
    schema_version: 1,
    event_definition: "individual crossed perp fills",
    market: "all",
    period: "available_source_coverage",
    minimum_notional_quote: "100000",
    baseline: "last eligible pre-event trade",
    horizons: "1, 5, 15, 30, 60 minutes",
    overlap_policy: "all events, show diagnostics",
    benchmark: "unadjusted response",
    confidence_level: "95%",
    seed: 20261204,
  });
  const update = (key: string, value: string) =>
    setConfig((current) => ({ ...current, [key]: value }));
  const download = () => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob([JSON.stringify(config, null, 2)], { type: "application/json" }),
    );
    link.download = "impact-observatory-research-config.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    onExport();
  };
  return (
    <section className="panel researchLab">
      <div className="sectionKicker">REPRODUCIBLE CONFIGURATION</div>
      <h2>Research run setup</h2>
      <p className="methodLead">
        The configuration can be saved now. Run execution will be available
        after the validated study pipeline is connected.
      </p>
      <div className="configGrid">
        <label>
          Event definition
          <select
            value={config.event_definition}
            onChange={(e) => update("event_definition", e.target.value)}
          >
            <option>individual crossed perp fills</option>
            <option>same-direction trade bursts</option>
            <option>historical percentile threshold</option>
          </select>
        </label>
        <label>
          Universe
          <select
            value={config.market}
            onChange={(e) => update("market", e.target.value)}
          >
            <option value="all">All discovered markets</option>
            <option value="BTC">BTC</option>
            <option value="ETH">ETH</option>
          </select>
        </label>
        <label>
          Minimum quote notional
          <input
            value={config.minimum_notional_quote}
            onChange={(e) =>
              update(
                "minimum_notional_quote",
                e.target.value.replace(/[^0-9]/g, ""),
              )
            }
            inputMode="numeric"
          />
        </label>
        <label>
          Overlap policy
          <select
            value={config.overlap_policy}
            onChange={(e) => update("overlap_policy", e.target.value)}
          >
            <option>all events, show diagnostics</option>
            <option>isolated events</option>
            <option>first-event clusters</option>
          </select>
        </label>
        <label>
          Baseline
          <select
            value={config.baseline}
            onChange={(e) => update("baseline", e.target.value)}
          >
            <option>last eligible pre-event trade</option>
            <option>pre-event short-window VWAP</option>
            <option>sampled pre-event midprice</option>
          </select>
        </label>
        <label>
          Response horizons
          <select
            value={config.horizons}
            onChange={(e) => update("horizons", e.target.value)}
          >
            <option>1, 5, 15, 30, 60 minutes</option>
            <option>1, 2, 5, 10, 15 minutes</option>
            <option>5, 15, 30, 60 minutes</option>
          </select>
        </label>
        <label>
          Benchmark
          <select
            value={config.benchmark}
            onChange={(e) => update("benchmark", e.target.value)}
          >
            <option>unadjusted response</option>
            <option>BTC benchmark</option>
            <option>ETH benchmark</option>
          </select>
        </label>
        <label>
          Confidence level
          <select
            value={config.confidence_level}
            onChange={(e) => update("confidence_level", e.target.value)}
          >
            <option>95%</option>
            <option>90%</option>
            <option>99%</option>
          </select>
        </label>
      </div>
      <div className="labActions">
        <button className="exportButton" onClick={download}>
          Download configuration (.json)
        </button>
        <span>Run unavailable · no local observations</span>
      </div>
    </section>
  );
}
