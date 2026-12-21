
import { useCallback, useEffect, useMemo, useState } from "react";
import "./style.css";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const NAV = [
  { id: "overview", label: "Overview", icon: "◫" },
  { id: "loads", label: "Data loads", icon: "▤" },
  { id: "incidents", label: "Incidents", icon: "⚑" },
  { id: "approvals", label: "Approvals", icon: "✓" },
  { id: "assistant", label: "AI assistant", icon: "✧" },
];

function readToken(token) {
  try {
    return JSON.parse(
      atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))
    );
  } catch {
    return {};
  }
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "—"
    : date.toLocaleString("en-IN", {
        dateStyle: "medium",
        timeStyle: "short",
      });
}

function statusClass(status) {
  const value = String(status || "").toLowerCase();

  if (
    ["passed", "pass", "success", "approved", "completed", "healthy"].includes(value)
  ) return "success";

  if (["failed", "fail", "rejected", "error"].includes(value)) return "danger";

  if (["pending", "running", "draft", "in_progress"].includes(value)) {
    return "warning";
  }

  return "neutral";
}

function Status({ value }) {
  return (
    <span className={`status-pill ${statusClass(value)}`}>
      {value || "Unknown"}
    </span>
  );
}

function MetricCard({ label, value, detail, icon, tone = "blue" }) {
  return (
    <article className="metric-card">
      <div className="metric-top">
        <span className="metric-label">{label}</span>
        <span className={`metric-icon ${tone}`}>{icon}</span>
      </div>
      <div className="metric-value">{value}</div>
      <div className="metric-detail">{detail}</div>
    </article>
  );
}

function QualityChart({ loads, checks }) {
  const points = [...loads]
    .filter((load) => load.month)
    .sort((a, b) => String(a.month).localeCompare(String(b.month)))
    .slice(-12);

  if (!points.length) {
    return (
      <div className="chart-empty">
        Quality trend will appear when load data is available.
      </div>
    );
  }

  // Calculate monthly quality scores from actual quality checks.
  // PASS and FAIL are evaluated. SKIP is excluded.
  const values = points.map((load) => {
    const loadChecks = checks.filter(
      (check) => String(check.load_id) === String(load.id)
    );

    const passed = loadChecks.filter((check) =>
      ["pass", "passed", "success"].includes(
        String(check.status || "").toLowerCase()
      )
    ).length;

    const failed = loadChecks.filter((check) =>
      ["fail", "failed", "error"].includes(
        String(check.status || "").toLowerCase()
      )
    ).length;

    const evaluated = passed + failed;

    if (evaluated === 0) return null;

    return Number(((passed / evaluated) * 100).toFixed(2));
  });

  const width = 660;
  const height = 210;
  const left = 34;
  const right = 14;
  const top = 16;
  const bottom = 34;

  const plotW = width - left - right;
  const plotH = height - top - bottom;

  const coords = values.map((value, index) => ({
    x:
      left +
      (points.length === 1
        ? plotW / 2
        : (index / (points.length - 1)) * plotW),
    y:
      value === null
        ? null
        : top + plotH - (value / 100) * plotH,
  }));

  // Break the line when a month has no evaluated checks.
  const lineSegments = [];
  let currentSegment = [];

  coords.forEach((point) => {
    if (point.y === null) {
      if (currentSegment.length) {
        lineSegments.push(currentSegment);
        currentSegment = [];
      }
    } else {
      currentSegment.push(`${point.x},${point.y}`);
    }
  });

  if (currentSegment.length) {
    lineSegments.push(currentSegment);
  }

  return (
    <div className="chart-wrap">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Monthly quality score trend"
      >
        {[0, 25, 50, 75, 100].map((tick) => {
          const y = top + plotH - (tick / 100) * plotH;

          return (
            <g key={tick}>
              <line
                x1={left}
                x2={width - right}
                y1={y}
                y2={y}
                className="chart-grid"
              />

              <text
                x={left - 9}
                y={y + 4}
                textAnchor="end"
                className="chart-axis"
              >
                {tick}
              </text>
            </g>
          );
        })}

        {lineSegments.map((segment, index) => (
          <polyline
            key={index}
            points={segment.join(" ")}
            className="chart-line"
          />
        ))}

        {coords.map((point, index) => (
          <g key={`${points[index].id}-${index}`}>
            {point.y !== null && (
              <>
                <circle
                  cx={point.x}
                  cy={point.y}
                  r="4.5"
                  className="chart-dot"
                >
                  <title>
                    {`${points[index].month}: ${values[index]}%`}
                  </title>
                </circle>

                <text
                  x={point.x}
                  y={point.y - 12}
                  textAnchor="middle"
                  className="chart-axis"
                >
                  {values[index]}%
                </text>
              </>
            )}

            <text
              x={point.x}
              y={height - 10}
              textAnchor="middle"
              className="chart-axis"
            >
              {String(points[index].month).slice(-2)}
            </text>
          </g>
        ))}
      </svg>

      <div className="chart-legend">
        <span /> Quality score (%)
      </div>
    </div>
  );
}

export default function App() {
  const [token, setToken] = useState(
    () => localStorage.getItem("datapulse_token") || ""
  );
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("");
  const [page, setPage] = useState("overview");
  const [loads, setLoads] = useState([]);
  const [checks, setChecks] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [loginError, setLoginError] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [selectedLoad, setSelectedLoad] = useState(null);
  const [selectedIncident, setSelectedIncident] = useState(null);
  const [question, setQuestion] = useState("");
  const [assistantMode, setAssistantMode] = useState("rag");
  const [answer, setAnswer] = useState(null);
  const [agentResult, setAgentResult] = useState(null);
  const [assistantLoading, setAssistantLoading] = useState(false);

  const claims = useMemo(() => readToken(token), [token]);

  const currentRole = role || claims.role || claims.user_role || "";

  const isApprover = ["admin", "data_engineer"].includes(
    String(currentRole).toLowerCase()
  );

  const request = useCallback(
    async (path, options = {}) => {
      const response = await fetch(`${API}${path}`, {
        ...options,
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
          ...(options.headers || {}),
        },
      });

      const responseText = await response.text();

      let data = {};

      try {
        data = responseText ? JSON.parse(responseText) : {};
      } catch {
        data = { detail: responseText };
      }

      if (!response.ok) {
        const message =
          data.detail || data.message || `Request failed (${response.status})`;

        throw new Error(
          typeof message === "string" ? message : JSON.stringify(message)
        );
      }

      return data;
    },
    [token]
  );

  const loadData = useCallback(async () => {
    if (!token) return;

    setLoading(true);
    setError("");

    try {
      const results = await Promise.allSettled([
        request("/api/data-loads/"),
        request("/api/quality-checks/"),
        request("/api/incidents/"),
      ]);

      const [loadResult, checkResult, incidentResult] = results;

      if (loadResult.status === "fulfilled") {
        const data = loadResult.value;
        setLoads(Array.isArray(data) ? data : data.items || data.loads || []);
      } else {
        throw loadResult.reason;
      }

      if (checkResult.status === "fulfilled") {
        const data = checkResult.value;
        setChecks(
          Array.isArray(data) ? data : data.items || data.checks || []
        );
      } else {
        setChecks([]);
      }

      if (incidentResult.status === "fulfilled") {
        const data = incidentResult.value;
        setIncidents(
          Array.isArray(data)
            ? data
            : data.items || data.incidents || []
        );
      } else {
        setIncidents([]);
      }

      if (String(currentRole).toLowerCase() === "admin") {
        try {
          const logs = await request("/api/audit-logs/");
          setAuditLogs(Array.isArray(logs) ? logs : logs.items || []);
        } catch {
          setAuditLogs([]);
        }
      }
    } catch (err) {
      setError(err.message || "Unable to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, [token, request, currentRole]);

  useEffect(() => {
    if (token) loadData();
  }, [token, loadData]);

  // OAuth2 login using form data.
  async function handleLogin(event) {
    event.preventDefault();
    setLoginError("");

    try {
      const formData = new URLSearchParams();
      formData.append("username", username);
      formData.append("password", password);

      const response = await fetch(`${API}/api/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
        },
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Login failed");
      }

      const accessToken = data.access_token || data.token;

      if (!accessToken) {
        throw new Error(
          "The login response did not contain an access token."
        );
      }

      localStorage.setItem("datapulse_token", accessToken);

      setRole(data.role || data.user?.role || "");
      setToken(accessToken);
      setPassword("");
    } catch (err) {
      setLoginError(err.message || "Unable to sign in.");
    }
  }

  function logout() {
    localStorage.removeItem("datapulse_token");
    setToken("");
    setRole("");
    setLoads([]);
    setChecks([]);
    setIncidents([]);
    setAuditLogs([]);
    setPage("overview");
  }

  // Overall quality metrics: only evaluated PASS and FAIL checks count.
  const passedChecks = checks.filter((check) =>
    ["pass", "passed", "success"].includes(
      String(check.status || "").toLowerCase()
    )
  );

  const failedChecks = checks.filter((check) =>
    ["fail", "failed", "error"].includes(
      String(check.status || "").toLowerCase()
    )
  );

  const skippedChecks = checks.filter((check) =>
    ["skip", "skipped"].includes(
      String(check.status || "").toLowerCase()
    )
  );

  const evaluatedChecksCount =
    passedChecks.length + failedChecks.length;

  const qualityScore = evaluatedChecksCount
    ? Math.round(
        (passedChecks.length / evaluatedChecksCount) * 100
      )
    : 0;

  const pendingIncidents = incidents.filter((item) =>
    ["pending", "draft"].includes(String(item.status || "").toLowerCase())
  );

  const filteredLoads = loads.filter((load) => {
    const query = search.toLowerCase();

    const matchesSearch = `${load.month || ""} ${load.status || ""} ${load.id || ""}`
      .toLowerCase()
      .includes(query);

    const matchesStatus =
      statusFilter === "all" ||
      String(load.status || "").toLowerCase() === statusFilter;

    return matchesSearch && matchesStatus;
  });

  const filteredIncidents = incidents.filter((incident) =>
    `${incident.title || ""} ${incident.description || ""} ${incident.status || ""}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  async function approveIncident(id, decision) {
    setNotice("");

    try {
      await request(`/api/incidents/${id}/approve`, {
        method: "PATCH",
        body: JSON.stringify({ status: decision }),
      });

      setNotice(`Incident ${decision}.`);
      setSelectedIncident(null);

      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function askAssistant(event) {
    event.preventDefault();

    if (!question.trim()) return;

    setAssistantLoading(true);
    setAnswer(null);
    setAgentResult(null);
    setError("");

    try {
      if (assistantMode === "rag") {
        const result = await request("/api/knowledge/ask", {
          method: "POST",
          body: JSON.stringify({ question }),
        });

        setAnswer(result);
      } else {
        const result = await request("/api/agent/run", {
          method: "POST",
          body: JSON.stringify({ question }),
        });

        setAgentResult(result);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setAssistantLoading(false);
    }
  }

  if (!token) {
    return (
      <main className="login-screen">
        <div className="login-brand">
          <div className="brand-mark">D</div>
          <span>DataPulse</span>
        </div>

        <section className="login-card">
          <div className="eyebrow">DATA PLATFORM MONITORING</div>

          <h1>Welcome back</h1>

          <p className="muted">
            Sign in to monitor data quality and investigate pipeline issues.
          </p>

          <form onSubmit={handleLogin} className="login-form">
            <label>
              Username
              <input
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                autoComplete="username"
                required
              />
            </label>

            <label>
              Password
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
              />
            </label>

            {loginError && (
              <div className="inline-error">{loginError}</div>
            )}

            <button className="primary-button full-button" type="submit">
              Sign in <span>→</span>
            </button>
          </form>

          <div className="login-foot">
            Secure access · Data quality operations
          </div>
        </section>

        <div className="login-decoration decoration-one" />
        <div className="login-decoration decoration-two" />
      </main>
    );
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">D</div>

          <div>
            <strong>DataPulse</strong>
            <small>DATA QUALITY PLATFORM</small>
          </div>
        </div>

        <div className="nav-caption">WORKSPACE</div>

        <nav className="navigation">
          {NAV.map((item) => (
            <button
              key={item.id}
              className={`nav-item ${page === item.id ? "active" : ""}`}
              onClick={() => {
                setPage(item.id);
                setSearch("");
              }}
            >
              <span className="nav-icon">{item.icon}</span>
              {item.label}

              {item.id === "approvals" &&
                pendingIncidents.length > 0 && (
                  <span className="nav-count">
                    {pendingIncidents.length}
                  </span>
                )}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="system-status">
            <span className="pulse-dot" /> API workspace
          </div>

          <div className="profile">
            <div className="avatar">
              {(username || claims.sub || "U").slice(0, 1).toUpperCase()}
            </div>

            <div className="profile-info">
              <strong>{username || claims.sub || "Signed in"}</strong>
              <small>{currentRole || "Authenticated user"}</small>
            </div>

            <button
              className="logout-button"
              onClick={logout}
              title="Sign out"
            >
              ↗
            </button>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span>{" "}
            <strong>{NAV.find((item) => item.id === page)?.label}</strong>
          </div>

          <div className="top-actions">
            <span className="live-label">
              <span className="pulse-dot" /> Connected
            </span>

            <button
              className="icon-button"
              onClick={loadData}
              title="Refresh data"
            >
              ↻
            </button>
          </div>
        </header>

        <div className="page-content">
          {error && (
            <div className="alert error-alert">
              <span>{error}</span>
              <button onClick={() => setError("")}>×</button>
            </div>
          )}

          {notice && (
            <div className="alert success-alert">
              <span>{notice}</span>
              <button onClick={() => setNotice("")}>×</button>
            </div>
          )}

          {page === "overview" && (
            <>
              <div className="page-heading">
                <div>
                  <div className="eyebrow">YOUR DATA AT A GLANCE</div>
                  <h1>Quality overview</h1>
                  <p>
                    Monitor pipeline health, quality checks, and operational
                    incidents.
                  </p>
                </div>

                <button className="secondary-button" onClick={loadData}>
                  ↻ Refresh data
                </button>
              </div>

              <div className="metric-grid">
                <MetricCard
                  label="Quality score"
                  value={checks.length ? `${qualityScore}%` : "—"}
                  detail={`${passedChecks.length} of ${evaluatedChecksCount} evaluated checks passed`}
                  icon="◈"
                  tone="blue"
                />

                <MetricCard
                  label="Data loads"
                  value={loads.length}
                  detail="Recorded pipeline loads"
                  icon="▤"
                  tone="purple"
                />

                <MetricCard
                  label="Failed checks"
                  value={failedChecks.length}
                  detail="Require investigation"
                  icon="!"
                  tone="red"
                />

                <MetricCard
                  label="Open incidents"
                  value={pendingIncidents.length}
                  detail="Awaiting review or action"
                  icon="⚑"
                  tone="amber"
                />
              </div>

              <div className="content-grid overview-grid">
                <section className="panel chart-panel">
                  <div className="panel-heading">
                    <div>
                      <h2>Quality trend</h2>
                      <p>Monthly quality scores from recorded loads</p>
                    </div>

                    <span className="panel-tag">LAST 12 LOADS</span>
                  </div>

                  <QualityChart loads={loads} checks={checks} />
                </section>

                <section className="panel">
                  <div className="panel-heading">
                    <div>
                      <h2>Pipeline snapshot</h2>
                      <p>Latest recorded activity</p>
                    </div>
                  </div>

                  <div className="snapshot-list">
                    <div>
                      <span className="snapshot-icon blue-bg">▤</span>
                      <div>
                        <strong>{loads.length} data loads</strong>
                        <small>Available in workspace</small>
                      </div>
                    </div>

                    <div>
                      <span className="snapshot-icon red-bg">!</span>
                      <div>
                        <strong>{failedChecks.length} failed checks</strong>
                        <small>Across all recorded checks</small>
                      </div>
                    </div>

                    <div>
                      <span className="snapshot-icon amber-bg">⚑</span>
                      <div>
                        <strong>{pendingIncidents.length} pending incidents</strong>
                        <small>Awaiting a decision</small>
                      </div>
                    </div>
                  </div>

                  <button
                    className="text-button"
                    onClick={() => setPage("incidents")}
                  >
                    Review incidents <span>→</span>
                  </button>
                </section>
              </div>

              <section className="panel table-panel">
                <div className="panel-heading">
                  <div>
                    <h2>Recent data loads</h2>
                    <p>Latest pipeline executions</p>
                  </div>

                  <button
                    className="text-button"
                    onClick={() => setPage("loads")}
                  >
                    View all →
                  </button>
                </div>

                <LoadTable
                  loads={[...loads].slice(0, 5)}
                  onSelect={(load) => {
                    setSelectedLoad(load);
                    setPage("loads");
                  }}
                />
              </section>
            </>
          )}

          {page === "loads" && (
            <>
              <div className="page-heading">
                <div>
                  <div className="eyebrow">PIPELINE ACTIVITY</div>
                  <h1>Data loads</h1>
                  <p>
                    Browse incoming datasets and inspect their quality results.
                  </p>
                </div>
              </div>

              <div className="toolbar">
                <div className="search-box">
                  <span>⌕</span>
                  <input
                    placeholder="Search month, status or load ID..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>

                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                >
                  <option value="all">All statuses</option>
                  <option value="completed">Completed</option>
                  <option value="failed">Failed</option>
                  <option value="running">Running</option>
                </select>
              </div>

              <section className="panel table-panel">
                <LoadTable
                  loads={filteredLoads}
                  onSelect={setSelectedLoad}
                />
              </section>

              {selectedLoad && (
                <LoadDetail
                  load={selectedLoad}
                  checks={checks.filter(
                    (check) =>
                      String(check.load_id) === String(selectedLoad.id)
                  )}
                  onClose={() => setSelectedLoad(null)}
                />
              )}
            </>
          )}

          {page === "incidents" && (
            <>
              <div className="page-heading">
                <div>
                  <div className="eyebrow">INVESTIGATION WORKSPACE</div>
                  <h1>Incidents</h1>
                  <p>
                    Review data quality issues and their recommended next
                    steps.
                  </p>
                </div>
              </div>

              <div className="toolbar">
                <div className="search-box">
                  <span>⌕</span>
                  <input
                    placeholder="Search incidents..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>

                <span className="result-count">
                  {filteredIncidents.length} incidents
                </span>
              </div>

              <div className="incident-grid">
                {filteredIncidents.map((incident) => (
                  <button
                    className="incident-card"
                    key={incident.id}
                    onClick={() => setSelectedIncident(incident)}
                  >
                    <div className="incident-card-top">
                      <span className="incident-symbol">⚑</span>
                      <Status value={incident.status} />
                    </div>

                    <h3>
                      {incident.title || `Incident #${incident.id}`}
                    </h3>

                    <p>
                      {incident.description || "No description provided."}
                    </p>

                    <div className="incident-card-foot">
                      <span>Load #{incident.load_id ?? "—"}</span>
                      <span>{formatDate(incident.created_at)}</span>
                    </div>
                  </button>
                ))}

                {!filteredIncidents.length && (
                  <EmptyState
                    title="No incidents found"
                    description="Incidents created from quality investigations will appear here."
                  />
                )}
              </div>

              {selectedIncident && (
                <IncidentDetail
                  incident={selectedIncident}
                  onClose={() => setSelectedIncident(null)}
                  onDecision={approveIncident}
                  isApprover={isApprover}
                />
              )}
            </>
          )}

          {page === "approvals" && (
            <>
              <div className="page-heading">
                <div>
                  <div className="eyebrow">HUMAN-IN-THE-LOOP CONTROL</div>
                  <h1>Incident approvals</h1>
                  <p>
                    Review proposed actions before they are approved or
                    rejected.
                  </p>
                </div>
              </div>

              {!isApprover && (
                <div className="alert warning-alert">
                  Your current role does not have approval permissions. Sign in
                  with an admin or data engineer account to approve incidents.
                </div>
              )}

              <section className="panel table-panel">
                <div className="panel-heading">
                  <div>
                    <h2>Pending decisions</h2>
                    <p>
                      Human review is required before operational action.
                    </p>
                  </div>

                  <span className="panel-tag">
                    {pendingIncidents.length} PENDING
                  </span>
                </div>

                {pendingIncidents.length ? (
                  pendingIncidents.map((incident) => (
                    <div className="approval-row" key={incident.id}>
                      <div className="approval-symbol">⚑</div>

                      <div className="approval-main">
                        <strong>
                          {incident.title || `Incident #${incident.id}`}
                        </strong>

                        <p>
                          {incident.description || "No description provided."}
                        </p>

                        <small>
                          Load #{incident.load_id ?? "—"} ·{" "}
                          {formatDate(incident.created_at)}
                        </small>
                      </div>

                      <div className="approval-actions">
                        <button
                          className="secondary-button small-button"
                          onClick={() => setSelectedIncident(incident)}
                        >
                          Review
                        </button>

                        <button
                          disabled={!isApprover}
                          className="primary-button small-button"
                          onClick={() =>
                            approveIncident(incident.id, "approved")
                          }
                        >
                          Approve
                        </button>

                        <button
                          disabled={!isApprover}
                          className="danger-button small-button"
                          onClick={() =>
                            approveIncident(incident.id, "rejected")
                          }
                        >
                          Reject
                        </button>
                      </div>
                    </div>
                  ))
                ) : (
                  <EmptyState
                    title="All caught up"
                    description="There are no pending incident approvals."
                  />
                )}
              </section>

              {selectedIncident && (
                <IncidentDetail
                  incident={selectedIncident}
                  onClose={() => setSelectedIncident(null)}
                  onDecision={approveIncident}
                  isApprover={isApprover}
                />
              )}

              {auditLogs.length > 0 && (
                <section className="panel table-panel audit-panel">
                  <div className="panel-heading">
                    <div>
                      <h2>Recent audit activity</h2>
                      <p>Recorded administrative actions</p>
                    </div>
                  </div>

                  {auditLogs.slice(0, 8).map((log) => (
                    <div className="audit-row" key={log.id}>
                      <span className="audit-dot" />

                      <div>
                        <strong>{log.action || "Activity"}</strong>
                        <small>
                          {log.user || "User"} ·{" "}
                          {formatDate(log.created_at)}
                        </small>
                      </div>

                      <span>{log.details || ""}</span>
                    </div>
                  ))}
                </section>
              )}
            </>
          )}

          {page === "assistant" && (
            <>
              <div className="page-heading">
                <div>
                  <div className="eyebrow">INTELLIGENT DATA OPERATIONS</div>
                  <h1>AI assistant</h1>
                  <p>
                    Ask questions about platform guidance or investigate
                    quality issues with the agent.
                  </p>
                </div>
              </div>

              <section className="assistant-layout">
                <div className="panel assistant-panel">
                  <div className="assistant-title">
                    <span className="assistant-orb">✧</span>

                    <div>
                      <h2>DataPulse assistant</h2>
                      <p>Grounded in your platform knowledge and data.</p>
                    </div>

                    <span className="panel-tag">LOCAL MODEL</span>
                  </div>

                  <div className="mode-switch">
                    <button
                      className={assistantMode === "rag" ? "selected" : ""}
                      onClick={() => {
                        setAssistantMode("rag");
                        setAnswer(null);
                        setAgentResult(null);
                      }}
                    >
                      Knowledge Q&A
                    </button>

                    <button
                      className={assistantMode === "agent" ? "selected" : ""}
                      onClick={() => {
                        setAssistantMode("agent");
                        setAnswer(null);
                        setAgentResult(null);
                      }}
                    >
                      Quality agent
                    </button>
                  </div>

                  <div className="assistant-intro">
                    <strong>
                      {assistantMode === "rag"
                        ? "Ask about DataPulse documentation"
                        : "Investigate a data quality issue"}
                    </strong>

                    <p>
                      {assistantMode === "rag"
                        ? "The assistant retrieves relevant platform documents and returns an answer with source citations."
                        : "The agent can inspect load results, compare profiles, search documentation, and recommend next steps. It does not approve operational actions."}
                    </p>
                  </div>

                  <form className="assistant-form" onSubmit={askAssistant}>
                    <textarea
                      value={question}
                      onChange={(e) => setQuestion(e.target.value)}
                      placeholder={
                        assistantMode === "rag"
                          ? "e.g. What happens when a dataset fails a critical quality rule?"
                          : "e.g. Investigate quality issues in load 1 and recommend what should happen next. Do not create an incident."
                      }
                      rows={4}
                    />

                    <div className="assistant-form-bottom">
                      <span>
                        Responses may take a little time while the local model
                        runs.
                      </span>

                      <button
                        className="primary-button"
                        disabled={assistantLoading || !question.trim()}
                      >
                        {assistantLoading
                          ? "Working..."
                          : assistantMode === "rag"
                            ? "Ask question →"
                            : "Run investigation →"}
                      </button>
                    </div>
                  </form>

                  {assistantLoading && (
                    <div className="loading-block">
                      <span className="spinner" />
                      Processing your request...
                    </div>
                  )}

                  {answer && (
                    <div className="assistant-result">
                      <div className="result-heading">
                        <strong>Answer</strong>
                        <Status value="completed" />
                      </div>

                      <p className="answer-text">
                        {answer.answer ||
                          answer.response ||
                          "No answer returned."}
                      </p>

                      {answer.citations?.length > 0 && (
                        <div className="citation-list">
                          <strong>Sources</strong>

                          {answer.citations.map((citation, index) => (
                            <div
                              className="citation"
                              key={citation.id || index}
                            >
                              <span>{index + 1}</span>

                              <div>
                                <strong>
                                  {citation.source ||
                                    citation.document ||
                                    "Knowledge document"}
                                </strong>

                                <small>
                                  {citation.section ||
                                    `Chunk ${citation.chunk_index ?? "—"}`}
                                </small>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {agentResult && (
                    <div className="assistant-result">
                      <div className="result-heading">
                        <strong>Agent recommendation</strong>
                        <Status value={agentResult.status} />
                      </div>

                      <p className="answer-text">
                        {agentResult.recommendation ||
                          agentResult.final_recommendation ||
                          "No recommendation returned."}
                      </p>

                      <div className="trace-heading">
                        Execution trace{" "}
                        <span>
                          {agentResult.trace?.length ||
                            agentResult.steps ||
                            0}{" "}
                          steps
                        </span>
                      </div>

                      {(agentResult.trace || []).map((step, index) => (
                        <div
                          className="trace-step"
                          key={step.step || index}
                        >
                          <span className="trace-number">
                            {step.step || index + 1}
                          </span>

                          <div>
                            <strong>
                              {step.tool || step.tool_name || "Agent step"}
                            </strong>

                            <small>{step.status || "completed"}</small>

                            <p>
                              {typeof step.output === "string"
                                ? step.output
                                : JSON.stringify(step.output || {})}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <aside className="panel assistant-side">
                  <div className="panel-heading">
                    <div>
                      <h2>Try asking</h2>
                      <p>Example prompts</p>
                    </div>
                  </div>

                  {(assistantMode === "rag"
                    ? [
                        "What are the critical quality rules?",
                        "Explain the DataPulse data contract.",
                        "How does incident approval work?",
                      ]
                    : [
                        "Investigate quality issues in load 1. Do not create an incident.",
                        "Compare the quality profiles across recent loads.",
                        "Find the relevant documentation for failed quality checks.",
                      ]
                  ).map((prompt) => (
                    <button
                      className="prompt-suggestion"
                      key={prompt}
                      onClick={() => setQuestion(prompt)}
                    >
                      {prompt}
                      <span>↗</span>
                    </button>
                  ))}

                  <div className="privacy-note">
                    <span>◈</span>
                    <p>
                      AI responses are generated using the local model and
                      retrieved platform knowledge. Verify recommendations
                      before taking action.
                    </p>
                  </div>
                </aside>
              </section>
            </>
          )}

          {loading && (
            <div className="loading-strip">
              <span className="spinner" />
              Syncing workspace data...
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

function LoadTable({ loads, onSelect }) {
  if (!loads.length) {
    return (
      <EmptyState
        title="No data loads available"
        description="Recorded pipeline loads will appear here once data is available."
      />
    );
  }

  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>LOAD</th>
            <th>MONTH</th>
            <th>ROWS</th>
            <th>STATUS</th>
            <th>CREATED</th>
            <th />
          </tr>
        </thead>

        <tbody>
          {loads.map((load) => (
            <tr key={load.id}>
              <td className="strong-cell">#{load.id}</td>
              <td>{load.month || "—"}</td>
              <td>
                {Number(load.total_rows || 0).toLocaleString("en-IN")}
              </td>
              <td>
                <Status value={load.status} />
              </td>
              <td>{formatDate(load.created_at)}</td>
              <td>
                <button
                  className="row-action"
                  onClick={() => onSelect(load)}
                >
                  Details →
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function LoadDetail({ load, checks, onClose }) {
  return (
    <div className="detail-overlay" onClick={onClose}>
      <section
        className="detail-drawer"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="drawer-heading">
          <div>
            <div className="eyebrow">LOAD DETAILS</div>
            <h2>Load #{load.id}</h2>
          </div>

          <button className="close-button" onClick={onClose}>
            ×
          </button>
        </div>

        <div className="detail-facts">
          <div>
            <small>Month</small>
            <strong>{load.month || "—"}</strong>
          </div>

          <div>
            <small>Rows</small>
            <strong>
              {Number(load.total_rows || 0).toLocaleString("en-IN")}
            </strong>
          </div>

          <div>
            <small>Status</small>
            <Status value={load.status} />
          </div>
        </div>

        <h3 className="drawer-section-title">Quality check results</h3>

        {checks.length ? (
          checks.map((check) => (
            <div className="check-row" key={check.id}>
              <div>
                <strong>
                  {check.rule_name || `Check #${check.id}`}
                </strong>

                <small>
                  {check.severity || "—"} severity ·{" "}
                  {check.failed_records ?? 0} failed records
                </small>
              </div>

              <Status value={check.status} />
            </div>
          ))
        ) : (
          <EmptyState
            title="No checks found"
            description="No quality checks are linked to this load."
          />
        )}
      </section>
    </div>
  );
}

function IncidentDetail({
  incident,
  onClose,
  onDecision,
  isApprover,
}) {
  return (
    <div className="detail-overlay" onClick={onClose}>
      <section
        className="detail-drawer"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="drawer-heading">
          <div>
            <div className="eyebrow">INCIDENT REVIEW</div>
            <h2>
              {incident.title || `Incident #${incident.id}`}
            </h2>
          </div>

          <button className="close-button" onClick={onClose}>
            ×
          </button>
        </div>

        <div className="drawer-status">
          <Status value={incident.status} />
          <span>Created {formatDate(incident.created_at)}</span>
        </div>

        <h3 className="drawer-section-title">Description</h3>

        <p className="drawer-copy">
          {incident.description || "No description provided."}
        </p>

        <h3 className="drawer-section-title">Recommended action</h3>

        <p className="drawer-copy">
          {incident.recommendation || "No recommendation recorded."}
        </p>

        <div className="drawer-actions">
          {isApprover &&
          ["pending", "draft"].includes(
            String(incident.status).toLowerCase()
          ) ? (
            <>
              <button
                className="primary-button"
                onClick={() => onDecision(incident.id, "approved")}
              >
                Approve action
              </button>

              <button
                className="danger-button"
                onClick={() => onDecision(incident.id, "rejected")}
              >
                Reject
              </button>
            </>
          ) : (
            <span className="muted">
              Approval actions are unavailable for this role or status.
            </span>
          )}
        </div>
      </section>
    </div>
  );
}

function EmptyState({ title, description }) {
  return (
    <div className="empty-state">
      <div className="empty-icon">◫</div>
      <strong>{title}</strong>
      <p>{description}</p>
    </div>
  );
}
