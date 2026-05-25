// Demo Go App — illustrates:
//   1. SQL Injection vulnerability (intentional, for AI review demo)
//   2. App itself uses Vault dynamic DB credentials (TTL=60s)
//      → /login breaks automatically when Vault revokes them
//      → /refresh fetches new Vault creds (simulates production renewal)
//   3. /generate — issues a second set of dynamic creds (for CI pipeline demo)
//   4. /probe   — tests arbitrary credentials (200 while valid, 503 after revoke)

package main

import (
	"database/sql"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"sync"
	"time"

	_ "github.com/lib/pq"
)

// ── Global app credentials (Vault dynamic or static fallback) ─────────────────

var (
	appMu       sync.RWMutex
	appDBUser   string
	appDBPass   string
	appDBExpiry time.Time // zero value = static (never expires)
	appDBMode   string    // "vault" or "static"
)

// initAppCreds fetches Vault dynamic credentials for the app's own DB connection.
// Falls back to static env-var credentials if Vault is unavailable.
func initAppCreds() {
	creds, err := vaultDynamicCreds()
	if err != nil {
		log.Printf("Vault unavailable — falling back to static credentials: %v", err)
		appMu.Lock()
		appDBUser   = getenv("DB_USER", "postgres")
		appDBPass   = getenv("DB_PASSWORD", "postgres")
		appDBExpiry = time.Time{}
		appDBMode   = "static"
		appMu.Unlock()
		return
	}
	appMu.Lock()
	appDBUser   = creds.Username
	appDBPass   = creds.Password
	appDBExpiry = time.Now().Add(time.Duration(creds.TTL) * time.Second)
	appDBMode   = "vault"
	appMu.Unlock()
	log.Printf("App using Vault dynamic creds: user=%s TTL=%ds expires=%s",
		creds.Username, creds.TTL, appDBExpiry.Format("15:04:05"))
}

// ── Helpers ───────────────────────────────────────────────────────────────────

// appDSN returns a DSN built from the current app credentials (Vault or static).
func appDSN() string {
	appMu.RLock()
	u, p := appDBUser, appDBPass
	appMu.RUnlock()
	return fmt.Sprintf("host=%s dbname=%s user=%s password=%s sslmode=disable",
		getenv("DB_HOST", "demo-db"),
		getenv("DB_NAME", "appdb"),
		u, p,
	)
}

func probeDSN(user, pass string) string {
	return fmt.Sprintf("host=%s dbname=%s user=%s password=%s sslmode=disable",
		getenv("DB_HOST", "demo-db"),
		getenv("DB_NAME", "appdb"),
		user, pass,
	)
}

func getenv(key, fallback string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return fallback
}

func jsonOK(w http.ResponseWriter, body any) {
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(body)
}

func jsonErr(w http.ResponseWriter, status int, msg string) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(map[string]string{"status": "error", "message": msg})
}

// ── Vault API ─────────────────────────────────────────────────────────────────

type dynamicCreds struct {
	Username string `json:"username"`
	Password string `json:"password"`
	TTL      int    `json:"ttl_seconds"`
}

// vaultDynamicCreds calls Vault's database secrets engine to issue a short-lived
// PostgreSQL user (TTL configured in vault/setup.sh as 60s).
func vaultDynamicCreds() (*dynamicCreds, error) {
	addr  := getenv("VAULT_ADDR", "http://vault:8200")
	token := os.Getenv("VAULT_TOKEN")
	if token == "" {
		return nil, fmt.Errorf("VAULT_TOKEN not set")
	}

	req, err := http.NewRequest("GET", addr+"/v1/database/creds/ci-role", nil)
	if err != nil {
		return nil, err
	}
	req.Header.Set("X-Vault-Token", token)

	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		return nil, fmt.Errorf("vault unreachable: %w", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != 200 {
		return nil, fmt.Errorf("vault returned HTTP %d", resp.StatusCode)
	}

	var result struct {
		Data struct {
			Username string `json:"username"`
			Password string `json:"password"`
		} `json:"data"`
		LeaseDuration int `json:"lease_duration"`
	}
	if err := json.NewDecoder(resp.Body).Decode(&result); err != nil {
		return nil, err
	}

	log.Printf("Vault issued dynamic user: %s (TTL=%ds)", result.Data.Username, result.LeaseDuration)
	return &dynamicCreds{
		Username: result.Data.Username,
		Password: result.Data.Password,
		TTL:      result.LeaseDuration,
	}, nil
}

// ── Handlers ──────────────────────────────────────────────────────────────────

func handleHealth(w http.ResponseWriter, r *http.Request) {
	jsonOK(w, map[string]string{"status": "ok"})
}

func handleIndex(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path != "/" {
		http.NotFound(w, r)
		return
	}
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	fmt.Fprint(w, indexHTML)
}

// handleStatus returns the current app DB credential status (polled by the UI).
func handleStatus(w http.ResponseWriter, r *http.Request) {
	appMu.RLock()
	u, exp, mode := appDBUser, appDBExpiry, appDBMode
	appMu.RUnlock()

	ttl := -1 // -1 signals "static, no expiry"
	if !exp.IsZero() {
		ttl = int(time.Until(exp).Seconds())
		if ttl < 0 {
			ttl = 0
		}
	}
	jsonOK(w, map[string]any{
		"mode": mode,
		"user": u,
		"ttl":  ttl,
	})
}

// handleRefresh fetches new Vault dynamic credentials for the app's DB connection.
func handleRefresh(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		http.Error(w, "use POST", http.StatusMethodNotAllowed)
		return
	}
	log.Println("/refresh: fetching new Vault credentials for app DB connection")
	initAppCreds()
	handleStatus(w, r) // return updated status
}

// handleGenerate issues a fresh set of Vault dynamic credentials (for CI pipeline demo).
// These are independent of the app's own credentials.
func handleGenerate(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		http.Error(w, "use POST", http.StatusMethodNotAllowed)
		return
	}
	creds, err := vaultDynamicCreds()
	if err != nil {
		log.Printf("Vault error: %v", err)
		jsonErr(w, 503, "could not get credentials from Vault: "+err.Error())
		return
	}
	jsonOK(w, creds)
}

// handleProbe tests whether arbitrary DB credentials can still connect.
// Returns 200 while Vault TTL is active, 503 once Vault revokes them.
func handleProbe(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		http.Error(w, "use POST", http.StatusMethodNotAllowed)
		return
	}
	dbUser := r.FormValue("db_user")
	dbPass := r.FormValue("db_pass")
	if dbUser == "" || dbPass == "" {
		jsonErr(w, 400, "db_user and db_pass required")
		return
	}
	db, err := sql.Open("postgres", probeDSN(dbUser, dbPass))
	if err != nil {
		jsonErr(w, 503, "connection failed: "+err.Error())
		return
	}
	defer db.Close()
	if err := db.Ping(); err != nil {
		log.Printf("Probe failed for %s: %v", dbUser, err)
		jsonErr(w, 503, "credentials EXPIRED — Vault has revoked this user: "+err.Error())
		return
	}
	jsonOK(w, map[string]string{
		"status":  "ok",
		"message": "credentials still valid",
		"user":    dbUser,
	})
}

// handleLogin checks username/password against the users table using the
// app's current Vault dynamic credentials (not static postgres/postgres).
// After TTL expiry, the DB connection itself fails → login returns 503.
func handleLogin(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		http.Error(w, "use POST", http.StatusMethodNotAllowed)
		return
	}
	username := r.FormValue("username")
	password := r.FormValue("password")
	if username == "" || password == "" {
		jsonErr(w, 400, "username and password required")
		return
	}

	db, err := sql.Open("postgres", appDSN())
	if err != nil {
		jsonErr(w, 503, "database unavailable: "+err.Error())
		return
	}
	defer db.Close()

	if err := db.Ping(); err != nil {
		log.Printf("Login DB ping failed (Vault creds expired?): %v", err)
		jsonErr(w, 503, "DB connection failed — Vault has revoked the app credentials: "+err.Error())
		return
	}

	var id int
	var role string
	err = db.QueryRow(
		"SELECT id, role FROM users WHERE name = $1 AND password = $2",
		username, password,
	).Scan(&id, &role)

	if err == sql.ErrNoRows {
		jsonErr(w, 401, "invalid credentials")
		return
	}
	if err != nil {
		jsonErr(w, 500, "database error: "+err.Error())
		return
	}

	jsonOK(w, map[string]string{
		"status":  "ok",
		"message": "login successful",
		"user":    username,
		"role":    role,
	})
}

func handleUsers(w http.ResponseWriter, r *http.Request) {
	db, err := sql.Open("postgres", appDSN())
	if err != nil {
		jsonErr(w, 500, err.Error())
		return
	}
	defer db.Close()
	rows, err := db.Query("SELECT id, name, role FROM users")
	if err != nil {
		jsonErr(w, 500, err.Error())
		return
	}
	defer rows.Close()
	type User struct {
		ID   int    `json:"id"`
		Name string `json:"name"`
		Role string `json:"role"`
	}
	var users []User
	for rows.Next() {
		var u User
		rows.Scan(&u.ID, &u.Name, &u.Role)
		users = append(users, u)
	}
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(users)
}

// handleSearch is intentionally VULNERABLE to SQL injection (for AI review demo).
func handleSearch(w http.ResponseWriter, r *http.Request) {
	name := r.URL.Query().Get("name")
	db, err := sql.Open("postgres", appDSN())
	if err != nil {
		jsonErr(w, 500, err.Error())
		return
	}
	defer db.Close()
	// !! BAD: string concatenation — SQL injection vulnerability !!
	query := "SELECT id, name, role FROM users WHERE name = '" + name + "'"
	rows, err := db.Query(query)
	if err != nil {
		jsonErr(w, 500, err.Error())
		return
	}
	defer rows.Close()
	type User struct {
		ID   int    `json:"id"`
		Name string `json:"name"`
		Role string `json:"role"`
	}
	var results []User
	for rows.Next() {
		var u User
		rows.Scan(&u.ID, &u.Name, &u.Role)
		results = append(results, u)
	}
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(results)
}

// ── Main ──────────────────────────────────────────────────────────────────────

func main() {
	// Fetch Vault dynamic credentials for the app's own DB connection at startup.
	// The app will stop being able to login once these expire (TTL=60s).
	// Use POST /refresh to issue new credentials.
	initAppCreds()

	http.HandleFunc("/", handleIndex)
	http.HandleFunc("/health", handleHealth)
	http.HandleFunc("/status", handleStatus)   // GET — app cred status (polled by UI)
	http.HandleFunc("/refresh", handleRefresh) // POST — fetch new Vault creds for app
	http.HandleFunc("/generate", handleGenerate) // POST — issue demo creds for CI pipeline
	http.HandleFunc("/probe", handleProbe)       // POST — test arbitrary creds
	http.HandleFunc("/users", handleUsers)
	http.HandleFunc("/login", handleLogin)
	http.HandleFunc("/search", handleSearch)

	port := getenv("PORT", "5000")
	log.Printf("Starting demo-app on :%s", port)
	log.Fatal(http.ListenAndServe(":"+port, nil))
}

// ── Embedded HTML ─────────────────────────────────────────────────────────────

const indexHTML = `<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Zero-Trust Demo</title>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Segoe UI', system-ui, sans-serif;
      background: #0d1117; color: #e6edf3;
      min-height: 100vh;
      display: flex; flex-direction: column; align-items: center;
      padding: 2rem 1rem 3rem;
    }
    header { text-align: center; margin-bottom: 2rem; }
    header h1 { font-size: 1.8rem; font-weight: 700; }
    header h1 span { color: #58a6ff; }
    header p { color: #8b949e; margin-top: .4rem; font-size: .9rem; }

    .cards { display: flex; flex-direction: column; gap: 1.4rem; width: 100%; max-width: 540px; }

    .card {
      background: #161b22; border: 1px solid #30363d;
      border-radius: 10px; padding: 1.4rem;
    }
    .card h2 { font-size: .95rem; font-weight: 700; margin-bottom: .7rem; display: flex; align-items: center; gap: .5rem; }
    .card p.sub { font-size: .82rem; color: #8b949e; margin-bottom: 1rem; line-height: 1.5; }

    /* Status card */
    .status-row { display: flex; align-items: center; gap: .75rem; flex-wrap: wrap; margin-bottom: .9rem; }
    .badge {
      font-size: .72rem; font-weight: 700; padding: .2rem .55rem;
      border-radius: 4px; text-transform: uppercase; letter-spacing: .04em;
    }
    .badge-vault  { background: #1f3d22; color: #3fb950; border: 1px solid #238636; }
    .badge-static { background: #3d2c0a; color: #d29922; border: 1px solid #9e6a03; }
    .badge-dead   { background: #3d0a0a; color: #f85149; border: 1px solid #da3633; }
    .status-user { font-family: monospace; font-size: .82rem; color: #c9d1d9; word-break: break-all; }

    .ttl-wrap { margin-bottom: .9rem; }
    .ttl-top { display: flex; justify-content: space-between; font-size: .8rem; color: #8b949e; margin-bottom: .3rem; }
    .ttl-track { background: #21262d; border-radius: 4px; height: 10px; overflow: hidden; }
    .ttl-fill { height: 100%; border-radius: 4px; background: #3fb950; transition: width .5s linear, background .5s; }
    .ttl-fill.warn   { background: #d29922; }
    .ttl-fill.danger { background: #da3633; }

    label { display: block; font-size: .82rem; color: #8b949e; margin-bottom: .25rem; }
    input[type=text], input[type=password] {
      width: 100%; padding: .55rem .8rem;
      border: 1px solid #30363d; border-radius: 6px;
      background: #0d1117; color: #e6edf3; font-family: monospace;
      font-size: .9rem; margin-bottom: .9rem; outline: none;
      transition: border-color .2s;
    }
    input:focus { border-color: #58a6ff; }

    button {
      width: 100%; padding: .6rem 1rem; border: none; border-radius: 6px;
      font-size: .9rem; font-weight: 600; cursor: pointer; transition: opacity .15s;
    }
    button:hover  { opacity: .85; }
    button:active { opacity: .7; }
    .btn-refresh { background: #238636; color: #fff; margin-bottom: .6rem; }
    .btn-login   { background: #1f6feb; color: #fff; }

    .result { margin-top: .9rem; padding: .85rem 1rem; border-radius: 6px; font-size: .88rem; display: none; }
    .result.ok  { background: #0f2a14; border: 1px solid #238636; }
    .result.err { background: #2a0e0e; border: 1px solid #da3633; }
    .result .icon   { font-size: 1.2rem; margin-bottom: .25rem; }
    .result .msg    { font-weight: 600; margin-bottom: .3rem; }
    .result .detail { color: #8b949e; font-size: .78rem; font-family: monospace; white-space: pre-wrap; }

    .spinner { display: inline-block; width: 14px; height: 14px; border: 2px solid rgba(255,255,255,.3); border-top-color: #fff; border-radius: 50%; animation: spin .7s linear infinite; vertical-align: middle; }
    @keyframes spin { to { transform: rotate(360deg); } }

    footer { margin-top: 2.5rem; color: #484f58; font-size: .78rem; text-align: center; }
    footer a { color: #58a6ff; text-decoration: none; }
  </style>
</head>
<body>

<header>
  <h1>🔐 <span>Zero-Trust</span> Pipeline Demo</h1>
  <p>Vault Dynamic Credentials &nbsp;·&nbsp; FH OOe CI/CD Demo</p>
</header>

<div class="cards">

  <!-- ─── Card 1: App DB Connection Status ─── -->
  <div class="card">
    <h2 style="color:#3fb950">🗄️ App DB Verbindung</h2>
    <p class="sub">
      Die App selbst verbindet sich mit Vault-Credentials — nicht mit statischem <code>postgres/postgres</code>.<br>
      Nach <strong>60 Sekunden</strong> revoked Vault den DB-User → Login schlägt fehl.
    </p>

    <div class="status-row">
      <span class="badge" id="app-badge">…</span>
      <span class="status-user" id="app-user">Lade...</span>
    </div>

    <div class="ttl-wrap" id="app-ttl-wrap" style="display:none">
      <div class="ttl-top">
        <span>Vault revokes app credentials in:</span>
        <span id="app-ttl-secs" style="font-weight:600"></span>
      </div>
      <div class="ttl-track"><div class="ttl-fill" id="app-ttl-fill"></div></div>
    </div>

    <button class="btn-refresh" id="btn-refresh" onclick="refreshAppCreds()">
      🔄 Refresh — Neue Vault Credentials für App holen
    </button>
  </div>

  <!-- ─── Card 2: App Login ─── -->
  <div class="card">
    <h2 style="color:#58a6ff">🚪 App Login</h2>
    <p class="sub">
      Login liest die <code>users</code>-Tabelle über die Vault-DB-Verbindung der App.<br>
      Tipp: <code>admin / admin</code> &nbsp;·&nbsp; <code>alice / alice123</code> &nbsp;·&nbsp; <code>bob / bob123</code>
    </p>
    <label>Username</label>
    <input type="text"     id="username" placeholder="admin" autocomplete="off">
    <label>Password</label>
    <input type="password" id="password" placeholder="admin">
    <button class="btn-login" id="btn-login" onclick="doLogin()">Anmelden</button>
    <div class="result" id="login-result">
      <div class="icon" id="login-icon"></div>
      <div class="msg"  id="login-msg"></div>
      <div class="detail" id="login-detail"></div>
    </div>
  </div>

</div>

<footer>
  <a href="/status">/status</a> &nbsp;·&nbsp;
  <a href="/users">/users</a> &nbsp;·&nbsp;
  <a href="/health">/health</a> &nbsp;·&nbsp;
  Vault UI: <a href="http://localhost:8200" target="_blank">localhost:8200</a>
</footer>

<script>
  // ── App credentials status polling ──────────────────────────────────────────
  let appTTLFull = 60;   // will be set from first status response

  async function pollStatus() {
    try {
      const resp = await fetch('/status');
      const d    = await resp.json();
      applyStatus(d);
    } catch (e) { /* ignore transient errors */ }
  }

  function applyStatus(d) {
    const badge   = document.getElementById('app-badge');
    const userEl  = document.getElementById('app-user');
    const ttlWrap = document.getElementById('app-ttl-wrap');
    const fill    = document.getElementById('app-ttl-fill');
    const secsEl  = document.getElementById('app-ttl-secs');

    userEl.textContent = d.user || '—';

    if (d.mode === 'static') {
      badge.textContent = 'Static';
      badge.className   = 'badge badge-static';
      ttlWrap.style.display = 'none';
    } else if (d.ttl <= 0) {
      badge.textContent = 'Expired 💀';
      badge.className   = 'badge badge-dead';
      ttlWrap.style.display = 'block';
      fill.style.width = '0%';
      fill.className   = 'ttl-fill danger';
      secsEl.textContent = '💀 Abgelaufen — Login schlägt jetzt fehl!';
    } else {
      badge.textContent = 'Vault ✓';
      badge.className   = 'badge badge-vault';
      ttlWrap.style.display = 'block';
      if (d.ttl > appTTLFull) appTTLFull = d.ttl; // track max for bar
      const pct = (d.ttl / appTTLFull) * 100;
      fill.style.width = pct + '%';
      fill.className   = 'ttl-fill' + (pct < 10 ? ' danger' : pct < 35 ? ' warn' : '');
      secsEl.textContent = d.ttl + 's';
    }
  }

  // Poll every 2 seconds
  pollStatus();
  setInterval(pollStatus, 2000);

  // ── Refresh app credentials ─────────────────────────────────────────────────
  async function refreshAppCreds() {
    const btn = document.getElementById('btn-refresh');
    btn.innerHTML = '<span class="spinner"></span> Fetche neue Vault Credentials...';
    btn.disabled  = true;
    try {
      const resp = await fetch('/refresh', { method: 'POST' });
      const d    = await resp.json();
      appTTLFull = d.ttl || 60;
      applyStatus(d);
    } finally {
      btn.innerHTML = '🔄 Refresh — Neue Vault Credentials für App holen';
      btn.disabled  = false;
    }
  }

  // ── Login ───────────────────────────────────────────────────────────────────
  async function doLogin() {
    const username = document.getElementById('username').value.trim();
    const password = document.getElementById('password').value;
    if (!username || !password) { alert('Bitte Felder ausfüllen.'); return; }

    const btn = document.getElementById('btn-login');
    btn.innerHTML = '<span class="spinner"></span>';
    btn.disabled  = true;

    try {
      const resp = await fetch('/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({ username, password })
      });
      const data = await resp.json();
      showResult('login', resp.ok, resp.status, data,
        resp.ok
          ? 'Login erfolgreich — ' + data.user + ' (' + data.role + ')'
          : 'HTTP ' + resp.status + ' — ' + (data.message || 'Fehler'));
    } finally {
      btn.innerHTML = 'Anmelden';
      btn.disabled  = false;
    }
  }

  // ── Shared result renderer ──────────────────────────────────────────────────
  function showResult(id, ok, status, data, msg) {
    const el = document.getElementById(id + '-result');
    el.className = 'result ' + (ok ? 'ok' : 'err');
    document.getElementById(id + '-icon').textContent   = ok ? '✅' : (status === 503 ? '💀' : '❌');
    document.getElementById(id + '-msg').textContent    = msg;
    document.getElementById(id + '-detail').textContent = JSON.stringify(data, null, 2);
    el.style.display = 'block';
  }

  document.addEventListener('DOMContentLoaded', () => {
    document.getElementById('password').addEventListener('keydown',
      e => { if (e.key === 'Enter') doLogin(); });
  });
</script>
</body>
</html>`
