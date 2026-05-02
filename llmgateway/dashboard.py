"""
Web dashboard for LLMGateway monitoring.

Runs a separate HTTP server that serves an embedded HTML dashboard
displaying real-time statistics, backend health, and request logs.
"""

import json
import logging
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Any, Dict

from .config import Config

logger = logging.getLogger(__name__)

# Shared references set by the main gateway
_stats = None
_router = None
_rate_limiter = None
_config = None


def set_dashboard_context(stats, router, rate_limiter, config):
    """Set shared context for the dashboard handler."""
    global _stats, _router, _rate_limiter, _config
    _stats = stats
    _router = router
    _rate_limiter = rate_limiter
    _config = config


# ---------------------------------------------------------------------------
# Embedded HTML template
# ---------------------------------------------------------------------------

DASHBOARD_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LLMGateway Dashboard</title>
<style>
  :root {
    --bg-primary: #0f1117;
    --bg-secondary: #1a1d27;
    --bg-card: #21252f;
    --border: #2e3345;
    --text-primary: #e4e6eb;
    --text-secondary: #9ca3af;
    --accent: #6366f1;
    --accent-light: #818cf8;
    --green: #22c55e;
    --red: #ef4444;
    --yellow: #eab308;
    --blue: #3b82f6;
    --orange: #f97316;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: var(--bg-primary);
    color: var(--text-primary);
    line-height: 1.6;
  }
  .header {
    background: var(--bg-secondary);
    border-bottom: 1px solid var(--border);
    padding: 16px 24px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .header h1 {
    font-size: 20px;
    font-weight: 600;
    color: var(--accent-light);
  }
  .header .version {
    font-size: 12px;
    color: var(--text-secondary);
    background: var(--bg-card);
    padding: 4px 10px;
    border-radius: 12px;
  }
  .container {
    max-width: 1400px;
    margin: 0 auto;
    padding: 20px;
  }
  .stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
    margin-bottom: 24px;
  }
  .stat-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
    transition: border-color 0.2s;
  }
  .stat-card:hover { border-color: var(--accent); }
  .stat-card .label {
    font-size: 12px;
    color: var(--text-secondary);
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 8px;
  }
  .stat-card .value {
    font-size: 28px;
    font-weight: 700;
  }
  .stat-card .sub {
    font-size: 12px;
    color: var(--text-secondary);
    margin-top: 4px;
  }
  .green { color: var(--green); }
  .red { color: var(--red); }
  .yellow { color: var(--yellow); }
  .blue { color: var(--blue); }
  .accent { color: var(--accent-light); }
  .orange { color: var(--orange); }

  .section {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    margin-bottom: 24px;
    overflow: hidden;
  }
  .section-header {
    padding: 16px 20px;
    border-bottom: 1px solid var(--border);
    font-size: 14px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .section-body { padding: 16px 20px; }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }
  th {
    text-align: left;
    padding: 10px 12px;
    color: var(--text-secondary);
    font-weight: 500;
    border-bottom: 1px solid var(--border);
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }
  td {
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
  }
  tr:last-child td { border-bottom: none; }
  tr:hover { background: rgba(99,102,241,0.05); }

  .badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 10px;
    font-size: 11px;
    font-weight: 600;
  }
  .badge-healthy { background: rgba(34,197,94,0.15); color: var(--green); }
  .badge-unhealthy { background: rgba(239,68,68,0.15); color: var(--red); }

  .bar-container {
    width: 100%;
    height: 6px;
    background: var(--bg-primary);
    border-radius: 3px;
    overflow: hidden;
    margin-top: 4px;
  }
  .bar {
    height: 100%;
    border-radius: 3px;
    transition: width 0.5s ease;
  }

  .log-entry {
    padding: 8px 0;
    border-bottom: 1px solid var(--border);
    font-size: 12px;
    font-family: 'SF Mono', 'Fira Code', monospace;
  }
  .log-entry:last-child { border-bottom: none; }
  .log-time { color: var(--text-secondary); margin-right: 12px; }
  .log-model { color: var(--accent-light); margin-right: 8px; }
  .log-backend { color: var(--blue); margin-right: 8px; }
  .log-status { margin-right: 8px; font-weight: 600; }
  .log-latency { color: var(--text-secondary); }

  .refresh-info {
    text-align: center;
    padding: 8px;
    font-size: 11px;
    color: var(--text-secondary);
  }

  .two-col {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 24px;
  }
  @media (max-width: 900px) {
    .two-col { grid-template-columns: 1fr; }
  }

  .token-bar {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 8px;
  }
  .token-bar .name {
    width: 120px;
    font-size: 12px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .token-bar .bar-wrap {
    flex: 1;
  }
  .token-bar .count {
    font-size: 12px;
    color: var(--text-secondary);
    width: 80px;
    text-align: right;
  }
</style>
</head>
<body>
<div class="header">
  <h1>LLMGateway Dashboard</h1>
  <span class="version" id="version">v1.0.0</span>
</div>
<div class="container">
  <!-- Summary Stats -->
  <div class="stats-grid" id="stats-grid">
    <div class="stat-card">
      <div class="label">Total Requests</div>
      <div class="value accent" id="total-requests">0</div>
      <div class="sub" id="requests-sub">0/min avg</div>
    </div>
    <div class="stat-card">
      <div class="label">Success Rate</div>
      <div class="value green" id="success-rate">0%</div>
      <div class="sub" id="success-sub">0 success / 0 failed</div>
    </div>
    <div class="stat-card">
      <div class="label">Avg Latency</div>
      <div class="value blue" id="avg-latency">0ms</div>
      <div class="sub">p50 response time</div>
    </div>
    <div class="stat-card">
      <div class="label">Total Tokens</div>
      <div class="value orange" id="total-tokens">0</div>
      <div class="sub" id="tokens-sub">0 prompt + 0 completion</div>
    </div>
    <div class="stat-card">
      <div class="label">Active Backends</div>
      <div class="value" id="active-backends">0/0</div>
      <div class="sub" id="backends-sub">0 models available</div>
    </div>
  </div>

  <div class="two-col">
    <!-- Backend Status -->
    <div class="section">
      <div class="section-header">
        <span>&#9889;</span> Backend Status
      </div>
      <div class="section-body">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Status</th>
              <th>Requests</th>
              <th>Failed</th>
            </tr>
          </thead>
          <tbody id="backend-tbody"></tbody>
        </table>
      </div>
    </div>

    <!-- Model Usage -->
    <div class="section">
      <div class="section-header">
        <span>&#128202;</span> Model Usage (Tokens)
      </div>
      <div class="section-body" id="model-usage">
        <p style="color: var(--text-secondary); font-size: 13px;">No data yet</p>
      </div>
    </div>
  </div>

  <!-- Recent Requests -->
  <div class="section">
    <div class="section-header">
      <span>&#128196;</span> Recent Requests
    </div>
    <div class="section-body" id="recent-logs">
      <p style="color: var(--text-secondary); font-size: 13px;">No requests yet</p>
    </div>
  </div>

  <div class="refresh-info">
    Auto-refreshing every 3 seconds &mdash; Last update: <span id="last-update">-</span>
  </div>
</div>

<script>
function formatTime(ts) {
  const d = new Date(ts * 1000);
  return d.toLocaleTimeString();
}
function formatLatency(s) {
  if (s < 1) return (s * 1000).toFixed(0) + 'ms';
  return s.toFixed(2) + 's';
}

async function fetchJSON(url) {
  try {
    const resp = await fetch(url);
    return await resp.json();
  } catch(e) {
    console.error('Fetch error:', e);
    return null;
  }
}

async function refresh() {
  const data = await fetchJSON('/api/stats');
  if (!data) return;

  // Summary
  document.getElementById('total-requests').textContent = data.summary.total_requests.toLocaleString();
  document.getElementById('success-rate').textContent = data.summary.success_rate.toFixed(1) + '%';
  document.getElementById('success-rate').className = 'value ' + (data.summary.success_rate >= 95 ? 'green' : data.summary.success_rate >= 80 ? 'yellow' : 'red');
  document.getElementById('success-sub').textContent = data.summary.successful_requests + ' success / ' + data.summary.failed_requests + ' failed';
  document.getElementById('avg-latency').textContent = formatLatency(data.summary.avg_latency);
  document.getElementById('total-tokens').textContent = data.summary.total_tokens.toLocaleString();
  document.getElementById('tokens-sub').textContent = data.summary.total_prompt_tokens + ' prompt + ' + data.summary.total_completion_tokens + ' completion';
  document.getElementById('active-backends').textContent = data.backends.filter(b => b.healthy).length + '/' + data.backends.length;
  document.getElementById('active-backends').className = 'value ' + (data.backends.every(b => b.healthy) ? 'green' : 'yellow');
  document.getElementById('backends-sub').textContent = data.models.length + ' models available';

  // Backend table
  const tbody = document.getElementById('backend-tbody');
  tbody.innerHTML = data.backends.map(b => `
    <tr>
      <td>${b.name}</td>
      <td><span class="badge ${b.healthy ? 'badge-healthy' : 'badge-unhealthy'}">${b.healthy ? 'Healthy' : 'Unhealthy'}</span></td>
      <td>${b.total_requests}</td>
      <td class="${b.failed_requests > 0 ? 'red' : ''}">${b.failed_requests}</td>
    </tr>
  `).join('');

  // Model usage
  const modelDiv = document.getElementById('model-usage');
  const modelStats = data.model_stats;
  const maxTokens = Math.max(1, ...Object.values(modelStats).map(m => m.tokens));
  if (Object.keys(modelStats).length > 0) {
    modelDiv.innerHTML = Object.entries(modelStats)
      .sort((a, b) => b[1].tokens - a[1].tokens)
      .map(([name, s]) => `
        <div class="token-bar">
          <div class="name" title="${name}">${name}</div>
          <div class="bar-wrap">
            <div class="bar-container">
              <div class="bar" style="width:${(s.tokens/maxTokens*100).toFixed(1)}%;background:var(--accent);"></div>
            </div>
          </div>
          <div class="count">${s.tokens.toLocaleString()}</div>
        </div>
      `).join('');
  }

  // Recent logs
  const logsDiv = document.getElementById('recent-logs');
  const logs = data.recent_requests;
  if (logs.length > 0) {
    logsDiv.innerHTML = logs.map(r => `
      <div class="log-entry">
        <span class="log-time">${formatTime(r.timestamp)}</span>
        <span class="log-model">${r.model || '-'}</span>
        <span class="log-backend">${r.backend || '-'}</span>
        <span class="log-status ${r.status_code >= 200 && r.status_code < 400 ? 'green' : 'red'}">${r.status_code}</span>
        <span class="log-latency">${formatLatency(r.latency)}</span>
        ${r.error ? '<span class="red">ERR: ' + r.error.substring(0, 60) + '</span>' : ''}
        <span style="float:right;color:var(--text-secondary)">${r.request_id}</span>
      </div>
    `).join('');
  }

  document.getElementById('last-update').textContent = new Date().toLocaleTimeString();
}

// Initial load + periodic refresh
refresh();
setInterval(refresh, 3000);
</script>
</body>
</html>"""


class ReuseHTTPServer(HTTPServer):
    """HTTPServer with SO_REUSEADDR enabled."""
    allow_reuse_address = True


class DashboardHandler(BaseHTTPRequestHandler):
    """HTTP handler for the dashboard server."""

    def log_message(self, format, *args):
        """Suppress default logging for dashboard requests."""
        pass

    def do_GET(self) -> None:
        """Handle GET requests."""
        if self.path == "/" or self.path == "/index.html":
            self._serve_html()
        elif self.path == "/api/stats":
            self._serve_stats()
        else:
            self.send_error(404)

    def _serve_html(self) -> None:
        """Serve the embedded dashboard HTML."""
        body = DASHBOARD_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_stats(self) -> None:
        """Serve statistics as JSON."""
        data: Dict[str, Any] = {
            "summary": {},
            "backends": [],
            "models": [],
            "model_stats": {},
            "recent_requests": [],
        }

        # Summary stats
        if _stats and _stats.enabled:
            data["summary"] = _stats.get_summary()
            data["recent_requests"] = _stats.get_recent_requests(50)
            data["model_stats"] = _stats.get_model_stats()

        # Backend status
        if _router:
            data["backends"] = _router.get_backend_status()
            data["models"] = _router.get_all_models()

        body = json.dumps(data).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)


class DashboardServer:
    """Manages the dashboard HTTP server lifecycle."""

    def __init__(self, config: Config):
        """Initialize dashboard server.

        Args:
            config: Application configuration.
        """
        self.config = config
        self.server = ReuseHTTPServer(
            (config.server_host, config.dashboard_port),
            DashboardHandler,
        )
        self.server.daemon_threads = True

    def start(self) -> None:
        """Start the dashboard server in a background daemon thread."""
        thread = threading.Thread(
            target=self._serve,
            daemon=True,
            name="dashboard",
        )
        thread.start()
        logger.info(
            "Dashboard server running on http://%s:%d",
            self.config.server_host,
            self.config.dashboard_port,
        )

    def _serve(self) -> None:
        """Serve the dashboard (runs in daemon thread)."""
        try:
            self.server.serve_forever()
        except Exception as e:
            logger.error("Dashboard server error: %s", e)
        finally:
            self.server.server_close()
