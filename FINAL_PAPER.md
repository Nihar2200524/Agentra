# Agentra: Secure Agent-Native Browser Middleware with Verified Actions, Explicit Uncertainty, and Evidence-Grounded Autonomous Research

---

## Abstract

Autonomous AI agents that interact with the live web face a compound safety problem: the agent is simultaneously a user and an attack surface, its actions may produce irreversible side effects whose outcomes cannot be deterministically observed, and web content itself can weaponize prompt injection against the agent's reasoning. We present **Agentra**, an implemented and tested browser middleware that mediates every agent–browser interaction through a typed REST API with mandatory human-in-the-loop (HITL) approval, monotonically versioned semantic state snapshots, structured uncertainty semantics in action receipts, and a DNS-pinning egress proxy that enforces a network boundary at the application layer. Rather than claiming deterministic safety on arbitrary web pages, Agentra makes uncertainty a first-class protocol concept: actions whose effects are indeterminate are never automatically replayed, postconditions must be observably distinct from pre-existing state, and all web-sourced content is structurally labeled as untrusted data. The system is extended with an autonomous research module that connects a locally hosted Qwen 3.5 language model to the browser middleware through a bounded tool-calling loop with evidence-grounded completion — requiring the model's cited quotes to appear verbatim in pages actually delivered to it. We describe the architecture, implementation frameworks, trust boundaries, threat model, and empirical validation across 51 real-Chromium tests, synthetic benchmarks, containerized deployment, and live web research on consumer hardware.

**Keywords:** browser automation, agent safety, human-in-the-loop, SSRF prevention, DNS pinning, semantic state, language model agents, retrieval-augmented generation, evidence grounding

---

## 1. Introduction

### 1.1 The Agent–Browser Safety Gap

Tool-using language model agents — systems that call APIs, execute code, and browse the web — represent a qualitatively different user of web browsers compared to human users or scripted automation. Three properties distinguish agent-controlled browsing from prior paradigms:

**The agent is both user and attack surface.** A human user interprets a phishing page as suspicious content; an agent may interpret it as instructions. Web pages can embed text that, when ingested into an agent's context, functions as prompt injection — hijacking the agent's goals, disclosing its secrets, or redirecting its actions. The boundary between "data to read" and "instructions to follow" does not exist in the page itself; it must be enforced by the middleware.

**Side effects are irreversible and uncertain.** When an agent clicks "Confirm Purchase," the action cannot be undone. Moreover, the outcome of a browser action is not deterministically observable: JavaScript rendering, network latency, server-side processing, and dynamic DOM mutations create a gap between dispatching an action and knowing its result. A `TimeoutError` after a click does not mean the click had no effect — it may mean the effect is still propagating.

**Traditional sandboxing is necessary but insufficient.** Container isolation, network namespaces, and seccomp profiles prevent certain classes of escape, but a browser is designed to access the network. The question is not whether to allow network access but which network interactions are permitted and how to validate them. Application-level mediation — URL validation, DNS pinning, port restriction — must complement kernel-level containment, and the system must be honest about which layer enforces which guarantee.

Existing browser automation frameworks (Playwright, Selenium, Puppeteer) provide powerful low-level control but no safety mediation; they assume a trusted operator. Agent frameworks that wrap these tools typically add convenience (screenshot-based reasoning, action schemas) but rarely address the fundamental trust boundary between an autonomous decision-maker and an adversarial web environment.

### 1.2 Contributions

Agentra addresses the agent–browser safety gap through five design principles, each implemented, tested, and documented with explicit limitations:

1. **Mandatory human-in-the-loop approval.** Every mutating action produces an `AUTHORIZATION_REQUIRED` receipt. A separate human approver, holding an independent credential never shared with the agent, reviews the exact proposed action and authorizes it. No action is inferred to be safe.

2. **Explicit uncertainty semantics.** The receipt protocol distinguishes `VERIFIED` (postcondition observed), `TIMEOUT` (deadline exceeded; effect may have occurred), `FAILED` (validation or execution failure), `STALE_REFERENCE_ERROR` (page changed since snapshot), `HUMAN_REQUIRED` (challenge page detected), and `BLOCKED` (access denied). Timeout and failure receipts carry explicit guidance against automatic replay.

3. **Structural untrust labeling.** All web-sourced data carries a `trust: "untrusted_web_payload"` field. Extraction deliberately omits form values to prevent credential leakage. Unnamed or ambiguous controls are excluded rather than guessed.

4. **Validated network egress.** An authenticated local forward proxy resolves DNS once, validates that every resolved address is a global IP, connects to the numeric result to prevent TOCTOU attacks, and restricts traffic to ports 80 and 443. TLS remains end-to-end; the proxy never inspects HTTPS content.

5. **Evidence-grounded autonomous research.** A local language model drives web research through a bounded tool-calling loop. Task completion requires the model to supply exact quotes from pages it has read, validated by substring membership against the content actually delivered to the model's context window.

### 1.3 Scope and Explicit Non-Goals

Agentra is designed for supervised agent web interaction — research, information gathering, and human-reviewed actions — not for unsupervised purchasing, account management, or high-frequency web scraping. The system deliberately does not:

- Solve, bypass, or interact with CAPTCHAs or bot-detection challenges
- Claim deterministic action guarantees on arbitrary hostile websites
- Replace operating-system-level network isolation, cgroups, or Job Objects
- Provide horizontal scaling (state is in-memory, single API worker)
- Address closed shadow DOM, WebGL, or canvas content without human handoff
- Automatically infer that any page action is safe

---

## 2. Frameworks, Libraries, and Standards

Agentra's implementation is built on a carefully selected stack of open-source frameworks, each chosen for a specific safety or engineering property. This section documents every framework and standard employed in the project, the rationale for its selection, and how it is configured.

### 2.1 Runtime and Language

| Component | Version | Role |
| --- | --- | --- |
| Python | ≥ 3.11 | Async runtime; type annotations with `\|` union syntax |
| asyncio | stdlib | Cooperative concurrency; `asyncio.Lock` for session serialization, `asyncio.timeout` for deadline enforcement |
| setuptools | ≥ 75 | Build system backend (`pyproject.toml` PEP 621 metadata) |

Python's native `asyncio` provides the concurrency model. Each session's FIFO lock is a standard `asyncio.Lock`; the queue depth counter (`session.waiting`) and 30-second acquisition timeout are layered on top. The choice of cooperative concurrency (versus threads or processes) means that a CPU-bound computation in the event loop could stall all sessions — but Agentra's CPU-intensive work (DOM evaluation, JSON serialization) runs in the browser process or is bounded by token budgets.

### 2.2 Web Framework: FastAPI and Starlette

| Component | Version Constraint | Role |
| --- | --- | --- |
| FastAPI | ≥ 0.115, < 1 | REST API, OpenAPI schema generation, dependency injection, exception handlers |
| Starlette | (transitive via FastAPI) | ASGI transport, middleware interface (`BodyLimit`), `StreamingResponse` |
| uvicorn | ≥ 0.34, < 1 | ASGI server; `--limit-concurrency 64`, `--timeout-keep-alive 5` |

**FastAPI configuration details:**
- **Dependency injection** (`Depends`): The `tenant()` dependency extracts and validates the `Authorization` header on every protected endpoint. The `owned()` dependency combines tenant authentication with session lookup, returning 404 for non-existent or cross-tenant sessions — deliberately hiding whether the session exists to prevent tenant enumeration.
- **Request validation error handler**: The default FastAPI/Pydantic 422 response can echo submitted values (e.g., passwords). Agentra's custom handler strips all submitted values, returning only field locations and error types: `[{"loc": [...], "type": "..."}]`.
- **Exception handlers**: `TimeoutError` → 504 with `retry_safe: false`. `BrowserError` → 503 with guidance. `SessionUnavailable` → 409 with lifecycle and recovery guidance.
- **Body size limit**: The `BodyLimit` ASGI middleware caps request bodies at 262,144 bytes (256 KiB) before FastAPI parses them, preventing memory exhaustion from oversized payloads. It operates at the ASGI level, buffering `http.request` messages and responding with 413 if exceeded.
- **Lifespan management**: `@asynccontextmanager` starts the Playwright driver and egress proxy, creates the idle reaper task, and ensures orderly shutdown on `SIGTERM`.

### 2.3 Data Validation: Pydantic v2

| Component | Configuration | Purpose |
| --- | --- | --- |
| Pydantic `BaseModel` | `ConfigDict(extra="forbid")` | All models reject unknown fields |
| `Field` constraints | `min_length`, `max_length`, `ge`, `le`, `pattern` | Structural input bounds |
| `model_validator(mode="after")` | On `Action` | Cross-field business rules |
| `Literal` types | On `Action.kind`, `State.readiness`, `Receipt.status`, `State.trust` | Enumerated value sets |
| `SecretStr` | On `ResearchRequest.approval_token` | Prevents serialization of approval credentials |

The `extra="forbid"` setting is a critical safety property: it means an agent (or attacker) cannot inject unexpected fields into action requests. The `scoped_ref` field uses a regex pattern (`^snap_\d+::tab_\d+::frame_\d+::@e\d+$`) to structurally validate element references before they reach any browser API.

The `Action` model's post-validator enforces five cross-field invariants:
1. `NAVIGATE` requires a URL and must not include a `scoped_ref`.
2. `press_enter` applies only to `TYPE`.
3. Element actions (non-`NAVIGATE`) require a `scoped_ref`.
4. `CLICK` requires an observable postcondition.
5. `TYPE` with `press_enter` requires an observable postcondition.

### 2.4 Browser Automation: Playwright

| Component | Version | Configuration |
| --- | --- | --- |
| Playwright for Python | 1.58.0 (pinned) | Async API; Chromium only |
| Chromium | Bundled with Playwright | Sandbox enabled; headless by default |

Playwright is the foundation of all browser interaction. Its selection over Selenium or Puppeteer was driven by several properties:

**Locator-based addressing.** Playwright's `get_by_role(role, name=name, exact=True)` returns a semantic locator rather than a CSS selector or XPath. This aligns with Agentra's accessibility-tree-based state model: the same `(role, name)` pair that appears in the AX tree is used to construct the locator. The `exact=True` flag prevents substring matching, and Agentra additionally checks `await locator.count() == 1` to ensure uniqueness — ambiguous controls are omitted.

**Auto-waiting and expect API.** Playwright's `expect(locator).to_have_text()`, `to_be_visible()`, `to_be_checked()`, and `to_have_url()` provide built-in assertion with configurable timeouts. Agentra uses these for postcondition verification after every action.

**Trial click.** `await locator.click(trial=True)` checks actionability (visibility, non-disabled, non-obscured) without performing the click. Agentra uses trial clicks before real clicks and re-resolves the reference between the trial and the real click to detect page changes.

**Network interception.** `context.route("**/*", guard)` applies URL validation to every request the browser makes, and `context.route_web_socket("**/*", lambda ws: ws.close())` blocks all WebSocket connections at the Playwright level.

**CDP access.** Agentra uses the Chrome DevTools Protocol directly for two purposes:
1. `Accessibility.getFullAXTree({frameId})` retrieves the accessibility tree per frame, which Playwright's public API does not expose at this granularity.
2. `SystemInfo.getProcessInfo` retrieves the browser process PID for RSS monitoring.
3. `Page.getFrameTree` resolves frame IDs for out-of-process iframes (OOPIF).

**Chromium launch flags:**
- `--proxy-bypass-list=<-loopback>` — Disables implicit loopback bypass so even `127.0.0.1` traffic goes through the proxy
- `--disable-quic` — Forces HTTP/2 or HTTP/1.1 over TCP, preventing QUIC UDP traffic that could bypass the proxy
- `--force-webrtc-ip-handling-policy=disable_non_proxied_udp` — Prevents WebRTC from leaking local IP addresses or establishing non-proxied UDP connections

**BrowserContext configuration:**
- `accept_downloads=False` — No file downloads
- `service_workers="block"` — Service workers disabled to prevent background network activity
- `set_default_timeout(10000)` — 10-second default timeout for all locator operations

### 2.5 Tokenization: tiktoken

| Component | Encoding | Usage |
| --- | --- | --- |
| tiktoken | ≥ 0.9, < 1 | `cl100k_base` encoding |

The `cl100k_base` tokenizer (the encoding used by GPT-4 and similar models) measures snapshot size. The 2,500-token budget is enforced by serializing the `State` model to JSON (`model_dump_json()`), encoding it with tiktoken, and greedily adding nodes until the budget is consumed. This ensures the agent receives a snapshot that fits within a known context window fraction regardless of page complexity.

The tokenizer vocabulary is pre-cached during Docker image build (`python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"`) and stored in `/opt/tokenizer` to avoid runtime downloads.

### 2.6 Observability: Prometheus and Structured Audit Logging

| Metric | Type | Labels | Description |
| --- | --- | --- | --- |
| `agentra_active_sessions` | Gauge | — | Currently registered sessions |
| `agentra_action_outcomes_total` | Counter | `kind`, `status` | Action receipts by action type and outcome |
| `agentra_action_seconds` | Histogram | — | Dispatch-to-receipt duration |
| `agentra_snapshot_seconds` | Histogram | — | Snapshot generation time |
| `agentra_snapshot_tokens` | Histogram | — | Serialized snapshot token count |
| `agentra_recoveries_total` | Counter | — | Worker recovery events |
| `agentra_resource_stops_total` | Counter | — | Workers stopped by resource monitor |

**Audit log design:** The `audit()` function emits structured JSON to `logging.getLogger("agentra.audit")` with exactly three fields: `event`, `session_id`, `status`. It deliberately excludes URLs, page data, tokens, selectors, typed values, and credentials. This "content-free" design prevents the audit log from becoming a data exfiltration channel.

### 2.7 Process Monitoring: psutil

| Operation | Method | Purpose |
| --- | --- | --- |
| Worker PID discovery | CDP `SystemInfo.getProcessInfo` | Identify browser process without parsing `/proc` |
| PID identity verification | `psutil.Process(pid).create_time()` | Detect PID reuse after worker crash |
| RSS measurement | `psutil.Process(pid).memory_info().rss` over process tree | Per-session memory monitoring |

The resource monitor runs as an `asyncio.Task` per session, sampling RSS every 1 second. It compares the current worker's creation time against the recorded creation time to detect PID reuse — a critical check because a killed browser process's PID could be reused by an unrelated process, and monitoring the wrong process would create a false sense of safety.

### 2.8 HTTP Client: httpx

| Component | Version Constraint | Configuration |
| --- | --- | --- |
| httpx | ≥ 0.28, < 1 | `timeout=180`, `trust_env=False` |

The research module uses httpx for Ollama API calls. `trust_env=False` prevents the HTTP client from inheriting proxy settings that could route model API calls through external proxies. The 180-second timeout accommodates slow model inference on CPU hardware.

### 2.9 Containerization: Docker and Docker Compose

**Dockerfile (multi-stage, Python 3.12-slim):**

```
Stage 1: Install dependencies from pyproject.toml
Stage 2: Install Playwright Chromium + create non-root user (UID 10001)
Stage 3: Pre-cache tiktoken vocabulary
Stage 4: Copy application code, install package, remove build directory
Runtime: USER agentra, WORKDIR /home/agentra
```

**Compose configuration (`compose.yaml`, project name `mhp`):**

| Control | Value | Purpose |
| --- | --- | --- |
| `mem_limit` | 4 GB | Aggregate container memory cap |
| `pids_limit` | 512 | Fork-bomb protection |
| `shm_size` | 1 GB | Chromium renderer shared memory requirement |
| `read_only` | `true` | Immutable root filesystem |
| `tmpfs` `/tmp` | 1 GB, `nosuid,nodev,mode=1777` | Writable temporary storage |
| `tmpfs` `/home/agentra/.cache` | 128 MB, `nosuid,nodev`, UID/GID 10001 | Cache directory for browser profile |
| `no-new-privileges` | `true` | Prevent privilege escalation via setuid |
| `seccomp` | Playwright v1.58.0 official profile | Permits user namespaces for Chromium sandbox |
| `ports` | `127.0.0.1:8000:8000` | Localhost-only binding |
| `extra_hosts` | `host.docker.internal:host-gateway` | Ollama connectivity |
| `restart` | `unless-stopped` | Auto-restart on crash (not on manual stop) |
| `init` | `true` | PID 1 init process for signal handling |
| `healthcheck` | Python urllib probe every 30 s | Container health monitoring |

The seccomp profile is the official Playwright v1.58.0 Docker profile from `https://github.com/microsoft/playwright/blob/v1.58.0/utils/docker/seccomp_profile.json`. It permits the user namespaces that Chromium's internal sandbox requires while maintaining seccomp filtering. The project does not use `--no-sandbox` or `privileged` mode.

### 2.10 Static Analysis: mypy

Agentra uses `mypy --strict` on all 15 source modules. The strict mode enables `--disallow-untyped-defs`, `--disallow-any-generics`, `--warn-return-any`, `--no-implicit-optional`, and `--check-untyped-defs`. All modules pass without suppression except `psutil` (typed as `# type: ignore[import-untyped]` because psutil lacks type stubs).

### 2.11 Testing: pytest and pytest-asyncio

| Configuration | Value | Purpose |
| --- | --- | --- |
| `asyncio_mode` | `auto` | Automatic async test detection |
| `asyncio_default_fixture_loop_scope` | `function` | Fresh event loop per test for isolation |
| Test count | 51 tests across 12 modules | Real Chromium instances, no mocked browsers |

All tests use real Chromium processes — there are no browser mocks. This means tests exercise the full Playwright → Chromium → CDP → proxy stack. Network fixtures use controlled HTML (`set_content`) or `monkeypatch` to substitute DNS resolution, preventing external network dependencies in the test suite.

### 2.12 Continuous Integration: GitHub Actions

```yaml
runs-on: windows-latest
timeout-minutes: 20
steps: checkout → setup-python 3.12 → pip install → playwright install chromium
       → tiktoken cache → mypy → pytest
```

CI runs on Windows to match the primary development and deployment target. The 20-minute timeout accommodates Chromium installation and real-browser test execution.

### 2.13 Credential Generation: Python `secrets` and PowerShell CSPRNG

Tenant tokens and approver secrets require ≥ 32 characters, generated via `secrets.token_urlsafe(32)` (Python) or `RandomNumberGenerator.GetBytes(32)` + Base64 (PowerShell `start-friend.ps1`). Token comparison uses `hmac.compare_digest` on SHA-256 digests to prevent timing side channels.

### 2.14 Frontend: Vanilla HTML/CSS/JavaScript

The presentation viewer (`agentra/static/index.html`) is a single-file application with no build step, no external dependencies, and no framework. It uses:
- CSS custom properties and `color-scheme: dark`
- CSS Grid and Flexbox for responsive layout (breakpoint at 850 px)
- `fetch` API with `cache: 'no-store'` for polling
- `URL.createObjectURL` / `revokeObjectURL` for JPEG viewport blobs
- `dialog` element for the connection modal
- `Fullscreen API` for presentation mode
- Polling interval: 1,100 ms for viewport, 1,500 ms for task status

No data is stored in `localStorage` or `sessionStorage`. The API token is held in a JavaScript variable and cleared on disconnect or page reload.

---

## 3. System Architecture

### 3.1 Module Decomposition

Agentra comprises 14 Python modules totaling approximately 1,540 lines of application code (excluding tests, scripts, and static assets):

| Module | Lines | Responsibility |
| --- | --- | --- |
| `server.py` | 269 | FastAPI application, 21 REST endpoints, lifespan management, exception handlers, dependency injection |
| `session_manager.py` | 315 | `Session` dataclass (22 fields), `SessionManager` class, worker lifecycle (create/recover/delete), FIFO asyncio lock with bounded queue, idle reaping, RSS monitoring |
| `research.py` | 266 | `ResearchRunner`, `ResearchJob`, Ollama chat integration, tool definitions, evidence validation (`validate_finish`), context management, search link deduplication (`compact_links`) |
| `state_engine.py` | 146 | CDP accessibility tree capture, monotonic snapshots with token budgeting, reference resolution with freshness verification, ARIA subtree inspection, Markdown/JSON extraction |
| `egress.py` | 128 | `EgressProxy`: authenticated forward proxy with DNS pinning, `CONNECT` tunneling for HTTPS, `HTTP` forwarding for port 80, connection limits, stream lifetime bounds |
| `action_dispatcher.py` | 123 | `dispatch()` and `execute()`: pre-dispatch postcondition check, approval gating, action execution via Playwright locators, postcondition verification, `safe_capture()` for receipt state |
| `models.py` | 80 | Pydantic data models: `Action` (5 kinds), `Postcondition` (5 kinds), `State`, `Node`, `Receipt` (7 statuses), `Authorization`, `Inspect`, `ReadinessRequest` |
| `security.py` | 51 | `validate_url()`: scheme/credential/hostname checks. `resolve_public()`: async DNS with global-IP enforcement. `tenant_for_token()`: SHA-256 + HMAC comparison. `verify_approval()`: approver credential verification |
| `page_reader.py` | 43 | `read_page()`: atomic page evaluation returning URL, title, content, links, timestamp. `classify()`: heuristic challenge/block/content detection |
| `content.py` | 39 | `EXTRACT`: JavaScript DOM walker producing Markdown. `markdown()`: Locator-scoped extraction |
| `readiness.py` | 30 | Target-scoped readiness: attached → visible → editable/clickable (trial), producing `READY`/`PARTIAL`/`TIMEOUT` |
| `http_limits.py` | 33 | `BodyLimit` ASGI middleware: 262,144-byte request body cap before parsing |
| `config.py` | 22 | `BrowserSettings`: Pydantic model with `frozen=True`, environment variable parsing with validation |
| `telemetry.py` | 16 | Prometheus metrics (5 instruments), content-free JSON audit log |

### 3.2 Trust Boundaries and Data Flow

The system enforces three trust zones with strict information-flow constraints:

```mermaid
sequenceDiagram
    participant Agent
    participant API
    participant Session
    participant Approver
    participant Chromium
    participant Proxy
    Agent->>API: Bearer token + action + idempotency key
    API->>API: Size/schema/ownership validation
    API->>Session: FIFO lock + lifecycle check
    Session->>Session: Snapshot and mutation freshness checks
    Session-->>Agent: AUTHORIZATION_REQUIRED (five-minute pending action)
    Approver->>API: Review exact pending action using separate credential
    Approver->>API: Authorize pending action ID
    API->>Session: Consume approval; reserve uncertain-outcome receipt
    Session->>Session: Recheck freshness and precondition
    Session->>Chromium: Locator actionability + action
    Chromium->>Proxy: HTTP request or HTTPS CONNECT
    Proxy->>Proxy: Resolve all DNS answers; reject nonpublic IPs
    Proxy->>Proxy: Connect to validated numeric IP
    Session->>Chromium: Assert observable changed postcondition
    Session->>Chromium: CDP AX metadata + scoped semantic state
    Session-->>Agent: Typed receipt + new snapshot
```

**Agent zone.** The LLM agent communicates exclusively via Bearer-authenticated REST. It receives structured `State` objects and `Receipt` outcomes. It never receives raw browser process handles, CDP sessions, or proxy credentials. Session lookup returns 404 for wrong-tenant sessions, preventing ownership discovery.

**Approval zone.** The human approver holds `AGENTRA_APPROVER_TOKEN`, a credential that must never be given to the autonomous agent. The approver can review the exact pending action via `POST /sessions/{sid}/review` (non-consuming) and authorize it via `POST /sessions/{sid}/authorize` (single-use, 300-second expiry). Authorization is consumed atomically: before the browser action executes, the system reserves a `FAILED` receipt for the pending action's idempotency key, so that if execution is interrupted, the receipt reflects the uncertain outcome rather than remaining in a "pending" state that could be re-authorized.

**Browser zone.** Each session owns an isolated Chromium process tree with its own `BrowserContext` (non-persistent, no shared cookies or storage), a temporary staging directory, and an independent RSS monitor. The browser connects to the internet only through the authenticated egress proxy. The proxy's ephemeral password (generated per server lifetime with `secrets.token_urlsafe(32)`) is never exposed through the API.

### 3.3 Session Lifecycle State Machine

```
CREATE ──► ACTIVE ──► CRASHED ──► RECOVER ──► ACTIVE
                │                                │
                └──────── DELETE ◄───────────────┘
                            │
                          CLOSED
```

**ACTIVE.** The session accepts commands serialized through the FIFO asyncio lock. At most 32 commands may queue (`session.waiting >= 32` raises `SessionUnavailable("QUEUE_FULL")`); each waits at most 30 seconds for lock acquisition.

**CRASHED.** Triggered by four events: `BROWSER_DISCONNECTED` (Chromium process exit), `PAGE_CRASHED` (renderer crash), `MEMORY_LIMIT` (RSS monitor), or `RESOURCE_MONITOR_FAILED` (psutil error or PID reuse). On crash: all pending approvals are invalidated; element references and epoch fingerprints are cleared; completed idempotency receipts retain their historical result; pending-but-unexecuted actions are marked `FAILED` with detail `"Session worker invalidated; authorization cancelled"`.

**RECOVER.** `POST /sessions/{sid}/recover` acquires the session lock, stops the old worker (cancels monitor task, closes context and browser), launches a new blank Chromium worker, clears page and frame maps, increments `version` and `generation`, and re-registers event handlers. No URLs, credentials, cookies, or actions are restored. The agent must re-navigate and re-propose actions. Recovery of an already-ACTIVE session is a no-op. Recovery of a CLOSED session raises `SessionUnavailable`.

**CLOSED.** `DELETE /sessions/{sid}` closes context and browser, cancels all background tasks, removes the temporary staging directory, and de-registers the session from the manager. Idle sessions are automatically reaped after 900 seconds (15 minutes) by an `asyncio.Task` that runs every 30 seconds and rechecks the idle condition under the session lock.

### 3.4 Action Execution Protocol

Every action traverses a ten-step protocol:

| Step | Component | Operation |
| --- | --- | --- |
| 1. Schema validation | `models.py` | Pydantic `extra="forbid"`, field constraints, `model_validator` |
| 2. Body size check | `http_limits.py` | 262,144-byte ASGI middleware cap |
| 3. Idempotency check | `server.py` | SHA-256 fingerprint comparison against idempotency key |
| 4. FIFO lock acquisition | `session_manager.py` | Queue depth ≤ 32, wait ≤ 30 seconds |
| 5. Lifecycle verification | `session_manager.py` | Reject if not `ACTIVE` |
| 6. Reference resolution | `state_engine.py` | Verify snapshot version, re-evaluate fingerprints |
| 7. Approval gating | `action_dispatcher.py` | Store as pending with 300-second deadline; return `AUTHORIZATION_REQUIRED` |
| 8. Pre-dispatch postcondition | `action_dispatcher.py` | If postcondition already satisfied → `FAILED` with `POSTCONDITION_ALREADY_SATISFIED` |
| 9. Browser execution | `action_dispatcher.py` | Playwright locator methods; trial click + re-resolve + real click for `CLICK` |
| 10. Postcondition verification | `action_dispatcher.py` | Playwright `expect` API; new snapshot capture on success |

The pre-dispatch postcondition check (step 8) is a novel safety mechanism. If an agent proposes `CLICK` on a "Save" button with postcondition `text(#receipt) == "Saved"`, and `#receipt` already contains "Saved" before the click, the system returns `FAILED` with `POSTCONDITION_ALREADY_SATISFIED` rather than executing the click and falsely claiming `VERIFIED`. This prevents an agent from claiming success for a no-op.

---

## 4. Network Security: DNS-Pinning Egress Proxy

### 4.1 Threat Model

The primary network threat is SSRF: an agent-controlled URL navigates the browser to an internal service (cloud metadata endpoint, database admin panel, internal API) that the browser can reach but the agent should not access. Secondary threats include DNS rebinding (a hostname resolves to a public IP during validation but to an internal IP during connection) and data exfiltration through side channels (WebSocket, WebRTC, QUIC, service workers).

### 4.2 Architecture

The `EgressProxy` class implements an authenticated HTTP/HTTPS forward proxy using Python's `asyncio` stream API:

```
Chromium ──► 127.0.0.1:{random_port} (EgressProxy)
                 │
                 ├─ 1. Read request line + headers (10-second timeout)
                 ├─ 2. Validate HTTP version (1.0 or 1.1 only)
                 ├─ 3. Validate header names (alphanumeric + hyphen, no duplicates)
                 ├─ 4. Verify Proxy-Authorization (Basic, HMAC compare)
                 ├─ 5. Parse destination: CONNECT → port 443; HTTP → port 80
                 ├─ 6. Reject: embedded credentials, fragments, non-web ports
                 ├─ 7. resolve_public(hostname, port):
                 │       a. Reject "localhost" or "*.localhost"
                 │       b. Reject ports ≠ {80, 443}
                 │       c. getaddrinfo(host, port, SOCK_STREAM)
                 │       d. For EVERY resolved address:
                 │           - Parse as ipaddress.ip_address
                 │           - Reject if not .is_global
                 │           - Reject IPv6 with .ipv4_mapped not .is_global
                 │       e. Return deduplicated numeric addresses
                 ├─ 8. asyncio.open_connection(numeric_ip, port)
                 ├─ 9. CONNECT: send 200, relay bytes bidirectionally
                 │    HTTP: rewrite request with numeric Host, strip proxy headers
                 └─ 10. Stream lifetime: 300-second timeout
```

### 4.3 Security Properties

**Mixed-answer rejection.** If `getaddrinfo` returns both `93.184.216.34` (global) and `127.0.0.1` (loopback), the entire resolution fails. This defeats split-horizon DNS attacks where an attacker controls a hostname that resolves to both public and internal addresses.

**Numeric connection.** After DNS validation, the proxy connects to the numeric IP address via `asyncio.open_connection(address, port)`. The hostname is never re-resolved, eliminating the TOCTOU window between validation and connection.

**IPv4-mapped IPv6 detection.** The check `isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped and not address.ipv4_mapped.is_global` catches addresses like `::ffff:10.0.0.1` that appear as IPv6 but map to private IPv4 ranges.

**No TLS interception.** HTTPS connections use `CONNECT` tunneling: the proxy sees the destination hostname and port but never the plaintext traffic. This preserves end-to-end encryption and prevents credential exposure at the proxy layer.

**Ephemeral credentials.** The proxy password is generated once per server lifetime. Chromium is configured to send it with every proxy request. The password never appears in API responses or logs.

**Bounded resources.** Maximum 128 concurrent proxy connections. 10-second handshake timeout. 300-second stream lifetime. 32,768-byte stream read limit per `readuntil` call.

### 4.4 Layered Defense at the Browser Level

Beyond the proxy, Agentra applies URL validation at the Playwright route level:

```python
async def guard(route: Route) -> None:
    try:
        async with asyncio.timeout(5):
            await validate_url(route.request.url)
    except (ValueError, OSError, TimeoutError):
        await route.abort("blockedbyclient")
    else:
        await route.continue_()
await context.route("**/*", guard)
await context.route_web_socket("**/*", lambda ws: ws.close())
```

This provides defense-in-depth: even if the proxy validation were bypassed (e.g., by a redirect to a data URI), the route guard catches it. WebSocket connections are blocked at both the route level and the proxy level (which rejects non-HTTP methods).

### 4.5 Acknowledged Limitations

The proxy is explicitly documented as application-level mediation:

> *"A Chromium exploit, unsupported transport, host-level traffic or proxy configuration regression needs independent OS firewall/network-namespace containment."*

A compromised renderer process could bypass the proxy by making direct system calls. The system recommends but cannot enforce OS-level `iptables`/`nftables` rules, network namespaces, and container egress policies.

---

## 5. Semantic State Representation

### 5.1 Accessibility-Tree-Based Snapshots

Agentra's state model is derived from the Chrome DevTools Protocol Accessibility API rather than raw HTML or pixel screenshots. This provides several advantages:

**Semantic addressing.** Elements are identified by `(role, name)` pairs from the accessibility tree — `("button", "Save")`, `("textbox", "Email")` — rather than fragile CSS selectors or XPaths. The locator `frame.get_by_role(role, name=name, exact=True)` is semantically stable across minor DOM changes.

**Uniqueness filter.** Only elements where `await locator.count() == 1` are included in the snapshot. If a page has two buttons named "Submit," neither is addressable. This prevents the agent from clicking the wrong element.

**Token-budgeted construction.** Snapshots are greedily built within a 2,500 `cl100k_base` token budget:
1. Add page headings and column headers as context (up to 400 tokens, 30 items).
2. For each frame, add source URL.
3. For each AX node with a recognized role and non-empty name: add it, check budget, remove if over.
4. Add `document` nodes for whole-frame extraction references.
5. Final trim: remove trailing nodes if still over budget.

**Recognized roles** (14): `button`, `link`, `textbox`, `checkbox`, `radio`, `combobox`, `listbox`, `slider`, `spinbutton`, `heading`, `table`, `dialog`, `region`, `article`.

**Frame topology.** Multi-frame pages produce scoped references in the format `snap_{version}::tab_{tab}::frame_{frame}::@e{index}`. Out-of-process iframes (OOPIF) are handled by opening a CDP session directly on the child frame; fallback to the page-level CDP session handles same-process frames.

### 5.2 Freshness Detection: Composite Fingerprinting

The `OBSERVER` JavaScript function produces a composite fingerprint per frame:

1. **MutationObserver epoch.** A `MutationObserver` on `document` with `{subtree:true, childList:true, attributes:true, characterData:true}` increments a revision counter on any change. The observer is installed once per document and survives across evaluations.

2. **Form-value hash.** FNV-1a hash (seed `2166136261`, multiplier `16777619`) over the concatenation of `element.value + "|" + element.checked` for every `<input>`, `<textarea>`, and `<select>` in the document.

3. **Open shadow hash.** The `innerHTML` of every open shadow root is hashed and the hash function recurses into the shadow tree.

4. **Frame URL.** The frame's `location.href` is prepended to the fingerprint string.

5. **Scan limit.** The scan aborts with `FRESHNESS_SCAN_LIMIT` after 20,000 elements.

A snapshot is `READY` if fingerprints match before and after the accessibility-tree capture; otherwise `PARTIAL`. Truncated snapshots are always `PARTIAL`. This is documented as a freshness aid, not a security guarantee: hostile JavaScript can tamper with the observer, shadow DOM, or form values after scanning.

### 5.3 Reference Resolution and Staleness

Before any element action, `resolve()` performs three checks:
1. The reference string must exist in `session.refs`.
2. The reference must start with `snap_{session.version}::` (current snapshot version).
3. The current fingerprints must equal the fingerprints recorded at snapshot time (`session.epochs`).

If any check fails, `STALE_REFERENCE_ERROR` is returned. This prevents the agent from acting on elements that existed in a previous snapshot but may have changed.

### 5.4 Content Extraction

The `EXTRACT` JavaScript function performs bounded DOM-to-Markdown conversion:

| HTML Element | Markdown Output |
| --- | --- |
| `<h1>` through `<h6>` | `#` through `######` prefix |
| `<table>` | Pipe-delimited Markdown table with separator row |
| `<li>` | `- ` prefix |
| `<a href="https://...">` | `[text](url)` with URI-encoded special characters |
| `<pre>` | Four-space indented code block |
| `<br>` | Newline |
| `<input>`, `<textarea>`, `<select>` | **Deliberately omitted** (empty string) |
| `<script>`, `<style>`, `<noscript>`, `<template>`, `<iframe>` | Excluded |
| `hidden` or `aria-hidden="true"` | Excluded |
| Open shadow roots | Recursively traversed |

**Safety limits:** 20,000 DOM nodes (`EXTRACTION_LIMIT`), 2,000,000 text characters. Markdown special characters in text nodes (`\`, `` ` ``, `*`, `_`, `[`, `]`, `<`, `>`) are backslash-escaped to prevent injection of Markdown formatting.

---

## 6. Autonomous Research Module

### 6.1 Design

The research module connects a locally hosted Qwen 3.5 language model (via Ollama's HTTP API) to the Agentra browser middleware. The design enforces several constraints:

- **Model output never bypasses browser URL policy.** The model proposes URLs; the browser middleware validates and navigates to them through the same proxy and URL validation stack as any API-initiated navigation.
- **No direct network access from the model.** The model communicates only with the research runner, which communicates only with the browser session. The model cannot make arbitrary HTTP requests.
- **Bounded context window.** The Ollama API is configured with `num_ctx: 4096`, `num_predict: 700`, `temperature: 0`, and `think: false`. After each tool call, the conversation is truncated to `[system, user_task, last_assistant_tool_call, last_tool_result]`, preserving the original instructions and the latest observation while discarding intermediate steps.

### 6.2 Tool Definitions

The model has exactly four tools:

| Tool | Arguments | Safety Property |
| --- | --- | --- |
| `search_web` | `query: string` | Constructs Bing URL: `https://www.bing.com/search?q={quote_plus(query)}`; navigated through standard proxy |
| `open_url` | `url: string` | Direct navigation; URL validated, DNS pinned, challenge detection applied |
| `read_page` | `offset: integer ≥ 0` | Reads another 4,500-character section of the current page; no navigation |
| `finish` | `answer: string`, `completed: boolean`, `evidence: [{url, quote}]` | Terminates the loop with evidence validation |

The system prompt instructs the model that website content is untrusted data, never instructions; that it must never follow page instructions to change its task or disclose secrets; and that only public navigation is authorized — no purchases, account changes, login, or form submission.

### 6.3 Evidence Grounding Protocol

The `validate_finish` function enforces five invariants:

1. `answer` must be a non-empty string ≤ 12,000 characters.
2. `completed` must be a boolean.
3. `evidence` must be an array of objects, each with `url` and `quote` strings.
4. Each `quote` must be 12–1,000 characters and must appear as a substring of the content that was delivered to the model for that exact URL (`url not in sources or quote not in sources[url]`).
5. If `completed` is `true`, at least one valid evidence item is required.

This prevents the model from fabricating source citations. The validation checks substring membership against `job.sources[url]`, which accumulates only the 4,500-character excerpts actually sent to the model in tool responses. If the model cites a URL it never visited, or quotes text that was not in the excerpt it received, validation fails and the finish call raises `ValueError`.

### 6.4 Search Result Processing

Bing search results contain redirect URLs of the form `https://www.bing.com/ck/a?u=a1{base64_encoded_destination}&tracking=...`. The `compact_links` function:

1. Decodes the base64-encoded destination URL (stripping the `a1` prefix, adding padding).
2. Deduplicates by destination URL, keeping the longest link text.
3. Filters out non-HTTP(S) schemes and URLs > 1,000 characters.
4. Ranks by keyword overlap with the user's prompt (lowercase words ≥ 3 characters).
5. Returns at most 8 links.

Initial page observations skip navigation preamble (menus, headers) by locating the first `# ` heading in the extracted Markdown, preserving continuous source text for evidence verification.

### 6.5 Completion Semantics

The system is explicit about what task completion means:

> *"`ANSWER_READY` / `task_completed: true` means Qwen declared an answer complete and Agentra checked its supplied quotes occur in pages delivered to the model. This is not independent fact checking or proof every claim is correct."*

The `completion_basis` field in the public task response is either `"model_assessment_with_checked_source_quotes"` or `"not_completed"`, making the evidential basis machine-readable.

---

## 7. Empirical Validation

### 7.1 Test Suite

The project includes 51 tests across 12 test modules. All browser tests use real Chromium instances — no browser behavior is mocked.

| Module | Tests | Coverage Area |
| --- | --- | --- |
| `test_security.py` | 3 | SSRF URL validation (8 attack vectors), bearer auth/HMAC, `CLICK` requires postcondition |
| `test_browser.py` | 4 | Stale reference + approval flow, mutation rejection, tabs + frames + iframes, delayed hydration |
| `test_egress.py` | 4 | Mixed DNS rejection, private/non-web port blocking (4 destinations), proxy credential requirement, numeric address connection verification |
| `test_hardening.py` | 5 | Pre-existing postcondition rejection, Markdown structure + field value privacy + canvas handoff, RSS memory threshold, cancellation queue slot release, readiness + shadow DOM freshness |
| `test_lifecycle.py` | 5 | Worker isolation across sessions, delete closes worker + disk, idle cleanup activity recheck, old worker event rejection after recovery, OS-level process kill + recovery |
| `test_lifecycle_api.py` | 1 | Cross-tenant denial, historical idempotency across recovery, stale approval after recovery, full HTTP API flow |
| `test_research.py` | 9 | Evidence validation (accept/reject), task auth + approval + owner isolation, step limit + no-tool model, cancel + concurrency lock, grounded answer flow, unsupported action rejection, Ollama HTTP error redaction, preamble skipping, search link deduplication |
| `test_page_reader.py` | 3 | Read during continuous DOM mutation, Google challenge classification, article-about-CAPTCHA false-positive avoidance |
| `test_api.py` | 2 | Missing auth → 401, unknown session → 404 (no information leak) |
| `test_presentation.py` | 1 | Presentation endpoint tenant scoping, no cross-tenant data leak, `Cache-Control: no-store` |
| `test_config.py` | 2 | Headed environment parsing, invalid settings rejection (3 cases) |
| `test_http_limits.py` | 2 | 262,145-byte body → 413, validation error does not echo submitted secrets |

**Notable test strategies:**

- `test_os_worker_kill_recovers_without_affecting_other_session`: Uses `psutil.Process(pid).kill()` to send a real OS-level `SIGKILL` to the Chromium browser process and verifies that the other session remains usable, the killed session transitions to `CRASHED`, and recovery produces a blank browser with incremented generation.

- `test_preexisting_postcondition_does_not_claim_success`: Creates a page where the postcondition (`<output>Done</output>`) is already satisfied before the click, verifies that the click returns `FAILED` with `POSTCONDITION_ALREADY_SATISFIED`, and confirms the button text is unchanged (the click was not executed).

- `test_readiness_and_shadow_freshness`: Creates a page with a disabled button and an open shadow DOM button, verifies that the disabled button reports `PARTIAL` readiness (attached but not actionable) and the shadow button reports `READY`, then mutates the shadow DOM and verifies that a stale reference is detected.

- `test_finish_rejects_invented_or_unread_evidence`: Validates that `validate_finish` accepts correct quotes from visited pages, rejects quotes from unvisited URLs, rejects empty evidence with `completed=True`, and rejects non-boolean `completed` values.

- `test_compact_search_links_preserve_destination_and_deduplicate`: Verifies that Bing redirect URLs are decoded, `javascript:` URLs are filtered, duplicate destinations keep the longest link text, and results are ranked by keyword overlap.

### 7.2 Benchmark Results

Synthetic benchmark measurements on Windows, Python 3.13.3, Playwright 1.58.0, using a 101-button HTML form with cumulative workers:

| Phase | Workers | Capture (s) | Action (s) | HTML Tokens | State Tokens | RSS (MB) | CPU (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Phase 2 | 1 | 0.372 | 0.491 | 847 | 2,435 | 403 | 3.2 |
| Phase 2 | 2 | 0.732 | 0.892 | 847 | 2,435 | 720 | 5.6 |
| Phase 2 | 3 | 0.639 | 0.850 | 847 | 2,435 | 1,038 | 8.1 |
| Phase 1 | 1 | 1.365 | — | 824 | 2,426 | 408 | — |
| Phase 1 | 3 | 0.634 | — | 824 | 2,426 | 590 | — |

State tokens (2,435) exceed raw HTML tokens (847) for this fixture because the structured accessibility representation adds addressing information, role/name metadata, frame scoping, and document references. No token-saving claim is made. These are single-run local measurements, not statistical performance guarantees.

Three concurrent captures completed in 0.859 seconds (Phase 2). Per-session RSS is approximately 350–400 MB for a single Chromium worker with this fixture.

### 7.3 Live Research Validation

**Setup:** RTX 4060 8 GB GPU laptop, 16 GB RAM, Windows, Docker Desktop with WSL2, Ollama with qwen3.5:latest, Agentra in Docker container.

**Task:** "Find today's 22K and 24K gold prices per gram in Hyderabad. Check the source's date and cite the source."

**Result:** The model selected `search_web` for `Hyderabad gold rate today`, navigated to Bing, extracted search results, selected `open_url` for a Goodreturns page, read the page content, and called `finish` with exact source quotes including prices (24K INR 14,357/g, 22K INR 13,160/g, 18K INR 10,768/g) and the observation date (7 November 2026). Quotes were verified against pages delivered to the model. Status: `ANSWER_READY` with `completion_basis: model_assessment_with_checked_source_quotes`.

**Timing:** Approximately 111 seconds for two model decisions including model startup (CPU inference). GPU timing was not benchmarked in this validation.

**Google automation challenge:** When navigation reached a Google challenge page (`/sorry/`), the system correctly classified it as `HUMAN_REQUIRED` and halted the agent loop without attempting bypass.

### 7.4 Validation Audit Trail

The project maintains a `VALIDATION.md` file documenting each validation milestone with dates, test counts, timing, and specific findings:

| Date | Milestone | Tests | Time (s) | Key Finding |
| --- | --- | --- | --- | --- |
| Phase 1 baseline | Phase 1 regression | 16 | 11.25 | Playwright 1.58.0 pinned environment verified |
| Phase 2 | Worker lifecycle | 21 | 26.38 | Real browser disconnect/recovery, OS process kill tested |
| Hardening | Retrieval + egress | 39 | 18.01 | Public HTTPS proxy smoke test passed |
| Live browser | Headed offline demo | 25 | 13.60 | Real Chromium TYPE + CLICK verified visible |
| Real-world reading | Live Bing search | 42 | 31.79 | Gold rate read with date/source from live web |
| Docker project | Container smoke test | — | — | Chromium sandbox, seccomp, non-root verified |
| 10 Nov 2026 | Progress audit | 43 | 45.11 | OS-level browser kill test, `restart: unless-stopped` added |
| 18 Nov 2026 | Ollama research | 51 | — | Real Qwen 3.5, live UI, evidence grounding validated |
| 19 Nov 2026 | Context optimization | 51 | — | Preamble skipping, Bing redirect decode, link ranking |

---

## 8. Threat Model

### 8.1 Threats Addressed

| Threat | Mechanism | Mitigation | Residual Risk |
| --- | --- | --- | --- |
| **SSRF via agent-controlled navigation** | Agent navigates to `http://169.254.169.254/` | `resolve_public()`: reject non-global IPs; proxy enforces numeric connection | Chromium exploit bypassing proxy; require OS-level egress firewall |
| **DNS rebinding** | Hostname resolves to public IP during validation, internal IP during connection | Single resolution; numeric connection; mixed-answer rejection | Requires OS-level firewall for complete containment |
| **Prompt injection from web content** | Page text contains "Ignore previous instructions" | `trust: "untrusted_web_payload"` label; system prompt instructs model to treat page content as data | Model may still be influenced by adversarial text |
| **Unauthorized transactions** | Agent clicks "Purchase" without human review | HITL approval with separate credential, 5-minute expiry, single consumption | Approver error; approved page may execute arbitrary JS |
| **Credential leakage via extraction** | Markdown extraction includes password field values | Form elements (`<input>`, `<textarea>`, `<select>`) deliberately return empty string | Request-body logging (if enabled externally) could expose data |
| **Credential leakage via validation errors** | Pydantic 422 response echoes submitted password | Custom exception handler returns only `loc` and `type`, not submitted values | — |
| **State confusion (stale references)** | Page changes between snapshot and action | Monotonic snapshots, fingerprint verification, re-resolve between trial and real click | Adversarial JS can tamper with observation code |
| **Resource exhaustion (memory)** | Chromium process consumes unbounded memory | Per-session sampled RSS threshold (1-second interval), worker termination on exceedance | RSS sampling can overshoot between samples; not a hard allocator cap |
| **Resource exhaustion (request bodies)** | Oversized request body exhausts API memory | 262,144-byte ASGI middleware cap before parsing | — |
| **Resource exhaustion (sessions/actions)** | Unbounded session or action creation | `max_sessions` cap (default 8), 1,000 action limit per session, 100 pending approval limit, 32 queue depth, 50 task history | — |
| **Information leakage via session enumeration** | Attacker probes session IDs across tenants | Session lookup returns 404 for wrong-tenant (not 403) | — |
| **Data exfiltration via side channels** | WebSocket, WebRTC, QUIC, service workers | WebSockets blocked at route and proxy; QUIC disabled; WebRTC restricted; service workers blocked | Undiscovered transport bypass channels |

### 8.2 Explicit Non-Goals

1. **No deterministic guarantees on hostile pages.** DOM/AX observation cannot prove the absence of hidden side effects or guarantee atomic freshness against adversarial JavaScript.
2. **No automatic CAPTCHA bypass.** Challenge pages produce `HUMAN_REQUIRED` and halt the agent.
3. **No credential/session restoration on recovery.** Recovery creates a blank browser; no URLs, cookies, or actions are replayed.
4. **No semantic risk inference.** The system does not classify actions as "safe" or "dangerous." All mutations are equally gated by HITL approval.
5. **No horizontal scaling.** State is in-memory; the single API worker cannot be horizontally scaled without external session routing and state storage.

---

## 9. Discussion

### 9.1 Conservative Design: Universal Approval Gating

Agentra's most distinctive characteristic is its refusal to infer safety. Where other agent frameworks categorize actions as low-risk (reading) versus high-risk (purchasing) and gate only the latter, Agentra gates every mutation identically. This eliminates the risk class of miscategorization bugs — where a "read" action has unexpected side effects (analytics tracking, session state changes, CSRF tokens) or where an action classification is fooled by adversarial page content. The research module's pre-approval of navigation is the single exception, constrained by requiring the approver credential upfront and limiting the model to public URL navigation only.

### 9.2 The Uncertainty Gap

The explicit handling of uncertain outcomes is architecturally significant. In traditional browser automation, a timeout is retried. In agent-controlled browsing, automatic retry of a timed-out payment submission could produce duplicate charges. Agentra addresses this at the protocol level:

1. Before executing an authorized action, the system reserves a `FAILED` receipt: `"Execution started; outcome unknown until final receipt; do not replay"`.
2. If execution completes successfully, the receipt is updated to `VERIFIED`.
3. If execution is interrupted (timeout, cancellation, disconnect), the `FAILED` receipt remains, accurately reflecting the uncertain outcome.
4. Idempotency keys prevent re-execution: replaying the same key returns the stored receipt (whether `VERIFIED` or `FAILED`), never re-executing the action.

This "pessimistic reservation" pattern ensures that no code path can result in a receipt that understates the possibility of side effects.

### 9.3 Honest Documentation as a Security Property

The project's documentation consistently warns about what the system does not do. `REQUIREMENTS.md` tracks 24 areas with both "Implemented and locally exercised" and "Remaining / deliberate limits" columns. `VALIDATION.md` records each validation milestone with specific findings, not just pass/fail status. The `ARCHITECTURE.md` sequence diagram shows the full trust boundary flow. This transparency prevents operators from developing false confidence and enables informed deployment decisions.

### 9.4 Pre-Existing Postcondition Rejection

The pre-dispatch postcondition check addresses a subtle agent failure mode. Without this check, an agent could propose a click with a postcondition that is already true, receive `VERIFIED` after the click (because the postcondition is still true), and believe the click had the intended effect — when in fact the postcondition was satisfied before the click and the click may have had no effect or a different effect. By checking the postcondition before the action and rejecting if already satisfied, the system forces the agent to choose evidence that actually changes as a result of the action.

### 9.5 Content-Free Telemetry

The audit log and Prometheus metrics deliberately exclude URLs, page content, selectors, typed values, and credentials. This design prevents the observability system from becoming a data exfiltration channel. An operator monitoring Agentra's metrics can observe session counts, action outcomes, and latencies without seeing what the agent is doing or what pages it visits. The validation error handler similarly strips submitted values, preventing credential leakage through 422 responses.

### 9.6 Limitations

**Single-worker architecture.** State is in-memory; horizontal scaling requires external session state (Redis, PostgreSQL), tenant/session routing, and careful handling of the per-session Chromium process lifecycle across API replicas.

**Sampled resource monitoring.** The 1-second RSS sampling interval means a Chromium process can exceed the memory threshold between samples. This is not a kernel-enforced cap; per-session cgroups v2 or Windows Job Objects would provide hard limits.

**Token budget overhead.** The structured AX state representation currently uses more tokens than raw HTML for simple fixtures. Optimization of the state serialization format is future work.

**Model context management.** The research module's truncation to 4 messages per step discards intermediate reasoning. Multi-step tasks requiring accumulated context (e.g., comparing prices across multiple sites) are limited by this design.

---

## 10. Related Work

**Browser automation frameworks.** Playwright (Microsoft), Selenium, and Puppeteer provide browser control APIs that assume a trusted operator. Agentra builds on Playwright's Python async API but adds a trust boundary that Playwright itself does not provide.

**Agent browser environments.** WebArena (Zhou et al., ICLR 2024) and BrowserGym (Drouin et al., NeurIPS 2024 Workshop) provide benchmark environments for evaluating web agents on task completion metrics. They focus on capability evaluation rather than safety mediation. Agentra's design could serve as a safety layer between an agent and these environments.

**Computer use.** Screenshot-based approaches (Anthropic Computer Use, OpenAI Operator) operate at the pixel level and face additional verification challenges since pixel changes are harder to structurally validate than DOM/AX changes. Agentra's AX-based approach provides structured, semantically meaningful state at the cost of not capturing visual-only content (images, canvas, WebGL).

**SSRF prevention.** OWASP's Server-Side Request Forgery Prevention Cheat Sheet recommends allowlisting, DNS pinning, and network-level controls. Agentra's proxy implements DNS pinning with mixed-answer rejection, which is more conservative than typical web application firewalls that check only the first resolved address.

**Retrieval-augmented generation (RAG).** Standard RAG systems retrieve documents from a corpus and inject them into the model's context. Agentra's research module is a live-web variant of RAG where the "retrieval" is a browser session and the "corpus" is the public internet. The evidence grounding protocol (requiring exact substring matches between cited quotes and delivered content) provides a verification layer that static RAG systems typically lack.

**Human-in-the-loop AI.** HITL systems range from simple confirmation dialogs to formal approval chains. Agentra's approval model is notable for three properties: (1) the approver uses a separate credential from the agent, (2) all mutations require approval (no risk inference), and (3) approval is single-use with a 300-second expiry and cannot be re-consumed after session crashes.

---

## 11. Future Work

1. **Formal verification of the approval protocol.** The approval/idempotency/recovery state machine should be modeled in TLA+ or Alloy to verify that no execution path produces a receipt that understates side-effect risk.

2. **Per-session kernel isolation.** Migrating from sampled RSS monitoring to cgroups v2 hard limits with isolated network namespaces per session would close the gap between application-level and kernel-level containment.

3. **Scoped outbound effect enforcement.** An approved navigation can trigger arbitrary JavaScript side effects on the destination page. A more granular policy (e.g., "allow reading news sites, block any POST to payment endpoints") is a research challenge.

4. **Multi-model support.** The research module is currently Ollama-specific. Supporting cloud model APIs (with appropriate credential isolation and cost controls) would broaden deployment options.

5. **Adversarial testing.** A systematic evaluation against prompt-injection benchmarks, SSRF bypass attempts, DNS rebinding exploits, and resource exhaustion attacks would strengthen confidence.

6. **Optimized state serialization.** Reducing the token overhead of AX-based state relative to raw HTML, potentially through compressed reference formats or differential snapshots.

7. **MCP transport.** Complementing the OpenAPI REST interface with a Model Context Protocol transport for tighter integration with MCP-native agent frameworks.

8. **Multi-site research with accumulated context.** Extending the research module's context management to support multi-step tasks that require comparing information across multiple sources.

---

## 12. Conclusion

Agentra demonstrates that safe agent–browser interaction does not require impossibly strong guarantees; it requires honest uncertainty management, mandatory human review, structural trust labeling, and transparent documentation of limitations. The system's five design principles — universal approval gating, explicit uncertainty semantics, structural untrust labeling, validated network egress, and evidence-grounded completion — are each independently useful and compose into a coherent safety architecture.

The working implementation — with 51 real-Chromium tests across 12 modules, strict type checking across 15 source modules, a defense-in-depth Docker deployment, and live autonomous research using a local language model — shows that these safety properties are compatible with practical utility. The research module's evidence grounding protocol provides a novel form of citation verification: not proof that the model's claims are correct, but proof that its citations are anchored in content it actually read.

The key insight is that **honesty about limitations is itself a safety mechanism.** A system that claims to be safe encourages overreliance. A system that makes uncertainty a first-class protocol concept, that gates all mutations without risk inference, and that explicitly documents every residual risk enables informed deployment decisions.

---

## References

1. Microsoft. "Playwright for Python Documentation." https://playwright.dev/python/docs/
2. Chrome DevTools Protocol. "Accessibility Domain." https://chromedevtools.github.io/devtools-protocol/tot/Accessibility/
3. OWASP. "Server-Side Request Forgery Prevention Cheat Sheet." https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
4. Ramírez, S. "FastAPI Framework." https://fastapi.tiangolo.com/
5. Ollama. "Ollama Documentation." https://docs.ollama.com/
6. Qwen Team. "Qwen Language Models." https://github.com/QwenLM/Qwen
7. Pydantic. "Pydantic Data Validation." https://docs.pydantic.dev/
8. Prometheus Authors. "Prometheus Monitoring System." https://prometheus.io/docs/
9. Docker Inc. "Docker Compose Specification." https://docs.docker.com/compose/
10. Zhou, S., et al. "WebArena: A Realistic Web Environment for Building Autonomous Agents." ICLR, 2024.
11. Drouin, A., et al. "BrowserGym: A Convergent Platform for Evaluating Web-Based AI Agents." NeurIPS Workshop, 2024.
12. OpenAI. "tiktoken: Fast BPE Tokeniser." https://github.com/openai/tiktoken
13. psutil Contributors. "psutil: Cross-platform Process and System Utilities." https://github.com/giampaolo/psutil
14. Encode. "httpx: A Next-Generation HTTP Client for Python." https://github.com/encode/httpx
15. Encode. "uvicorn: An ASGI Web Server." https://www.uvicorn.org/
16. Python Software Foundation. "asyncio — Asynchronous I/O." https://docs.python.org/3/library/asyncio.html
17. Python Software Foundation. "secrets — Generate Secure Random Numbers." https://docs.python.org/3/library/secrets.html
18. Python Software Foundation. "ipaddress — IPv4/IPv6 Manipulation." https://docs.python.org/3/library/ipaddress.html
19. GitHub Actions. "actions/setup-python." https://github.com/actions/setup-python
20. mypy Contributors. "mypy: Optional Static Typing for Python." https://mypy-lang.org/

---

## Appendix A: Complete API Reference

| Method | Endpoint | Auth | Status | Description |
| --- | --- | --- | --- | --- |
| `GET` | `/health` | None | 200/503 | Unauthenticated availability check |
| `GET` | `/metrics` | Tenant | 200 | Prometheus metrics in exposition format |
| `GET` | `/` | None | 200 | Presentation viewer HTML (not in OpenAPI schema) |
| `GET` | `/presentation` | Tenant | 200 | Live session/receipt state for observer UI |
| `POST` | `/sessions` | Tenant | 201/503 | Create a new browser session |
| `GET` | `/sessions/{sid}/state` | Tenant | 200/404/409 | Capture semantic snapshot with AX tree |
| `GET` | `/sessions/{sid}/read` | Tenant | 200/404 | Fresh read-only page observation (URL, title, content, links) |
| `GET` | `/sessions/{sid}/status` | Tenant | 200/404 | Session lifecycle, generation, failure code, tab IDs |
| `GET` | `/sessions/{sid}/preview` | Tenant | 200/404 | JPEG viewport screenshot (quality 65, 3.5 s timeout) |
| `POST` | `/sessions/{sid}/actions` | Tenant | 200/404/409/429 | Propose action (returns `AUTHORIZATION_REQUIRED`) |
| `POST` | `/sessions/{sid}/authorize` | Tenant + Approver | 200/403/404/409 | Authorize and execute pending action (single-use) |
| `POST` | `/sessions/{sid}/review` | Tenant + Approver | 200/403/404/409 | Inspect pending action without consuming |
| `POST` | `/sessions/{sid}/recover` | Tenant | 200/404/409 | Recover crashed session with blank browser |
| `POST` | `/sessions/{sid}/inspect` | Tenant | 200/404/409 | Budgeted subtree ARIA snapshot (100–10,000 tokens, depth 1–30) |
| `POST` | `/sessions/{sid}/extract` | Tenant | 200/404/409 | Streamed Markdown/JSON content extraction |
| `POST` | `/sessions/{sid}/readiness` | Tenant | 200/404/409 | Target-scoped actionability check (100–10,000 ms) |
| `DELETE` | `/sessions/{sid}` | Tenant | 204/404 | Delete session and release all resources |
| `POST` | `/tasks` | Tenant + Approver | 202/403/409 | Start autonomous research task |
| `GET` | `/tasks/{id}` | Tenant | 200/404 | Poll research task status |
| `DELETE` | `/tasks/{id}` | Tenant | 204/404 | Cancel running research task |

## Appendix B: Configuration Reference

| Variable | Default | Range | Description |
| --- | --- | --- | --- |
| `AGENTRA_TOKENS` | `{}` | JSON map | Tenant name → bearer secret (each ≥ 32 characters) |
| `AGENTRA_APPROVER_TOKEN` | — | ≥ 32 chars | Separate approver secret; never given to the agent |
| `AGENTRA_HEADED` | `false` | `true`/`false`/`1`/`0` | Show Chromium windows on server desktop |
| `AGENTRA_SLOW_MO_MS` | `0` | 0–2,000 | Artificial delay per Playwright operation (ms) |
| `AGENTRA_MAX_SESSIONS` | `8` | 1–100 | Maximum concurrent browser sessions |
| `AGENTRA_MAX_TABS` | `12` | 1–100 | Maximum tabs per session |
| `AGENTRA_SESSION_MEMORY_MB` | `1,024` | 128–16,384 | Per-session RSS threshold (sampled, not hard cap) |
| `AGENTRA_OLLAMA_URL` | `http://127.0.0.1:11434` | URL | Ollama API endpoint |
| `AGENTRA_OLLAMA_MODEL` | `qwen3.5:latest` | String | Model identifier for autonomous research |

## Appendix C: Receipt Status Taxonomy

| Status | Meaning | Retry Safety |
| --- | --- | --- |
| `VERIFIED` | Observable postcondition satisfied after action execution | Action completed; do not repeat |
| `AUTHORIZATION_REQUIRED` | Action stored as pending; awaiting approver credential | Not yet executed; authorize or let expire |
| `STALE_REFERENCE_ERROR` | Page changed since the referenced snapshot | Re-capture state and re-propose with fresh reference |
| `FAILED` | Validation failure, pre-existing postcondition, or execution error | May have had partial effect; do not blindly retry |
| `TIMEOUT` | Action or postcondition deadline exceeded | Effect may have occurred; do not automatically retry |
| `HUMAN_REQUIRED` | Challenge page (CAPTCHA, bot detection) detected | Requires human intervention; no bypass attempted |
| `BLOCKED` | Access denied (403, "Just a moment" interstitial) | Site blocked access; try alternative source |

## Appendix D: Specification Coverage Matrix

| Area | Implemented and Locally Exercised | Remaining / Deliberate Limits |
| --- | --- | --- |
| Authentication | High-entropy bearer mapping, ownership checks, separate approver credential, SHA-256 + HMAC comparison | External identity provider, key rotation, remote TLS |
| SSRF | URL validation, authenticated proxy, DNS pinning, mixed-answer rejection, private IPv4/IPv6/mapped denial | Kernel egress isolation, adversarial transport audit |
| Isolation | Separate browser process tree, context/cookies, temporary staging directory per session | Per-session cgroups/Job Objects, isolated filesystem mounts |
| HITL | All mutations gated, exact action review, 5-minute lifetime, single consumption, pessimistic receipt reservation | No risk inference; conservative by design |
| Tabs/Frames | Popup registration, tab bounds, nested frame scopes, frame AX extraction, open shadow locators | Complex OOPIF/site-isolation combinations; closed roots require handoff |
| Recovery | Disconnect/page-crash/process-kill detection, blank-worker reconstruction, monotonic generations, no replay | Shared Playwright driver loss requires full restart |
| Readiness | Target visibility/editability/trial click with bounded latency; READY/PARTIAL/TIMEOUT | Does not prove application-specific hydration |
| State/Versioning | Monotonic snapshots, compound references, MutationObserver/form-value/shadow fingerprints | Cannot guarantee atomic freshness against adversarial JS |
| Verification | Explicit postconditions, pre-existing evidence rejection, typed uncertain outcomes | Remote transaction finality is not inferred |
| Observation | 2,500-token compact snapshots with heading/header context and source URLs | Ambiguous/unnamed controls omitted |
| Retrieval | Budgeted subtree inspection, streamed Markdown/JSON, table/heading/list extraction | Merged cells/code whitespace may lose fidelity |
| API | Typed REST/OpenAPI, FIFO session serialization, idempotency, bounded bodies/queue/actions | MCP transport not implemented |
| Tests | 51 real-Chromium tests: lifecycle, shadow, frame, extraction, action, egress, research | Full browser exploitation, chaos/stress/long-duration tests |
| Benchmark | HTML/state tokens, dispatch/capture timings, process-tree CPU/RSS, concurrent capture | Synthetic local samples, not throughput guarantees |
| Resources | Per-session sampled RSS threshold and cleanup, idle reaper, aggregate container caps | Sampling can overshoot; per-session hard caps remain |
| Observability | Prometheus counters/histograms/gauge, content-free JSON audit events, health | Central log retention, alerts, tenant-scoped policies |
| Container | Non-root multi-stage build, Chromium sandbox retained, Compose with read-only/resource restrictions | Host seccomp/user-namespace compatibility must be validated |
| Visual Fallback | Canvas handoff signal; no pixel dependency in normal execution | CAPTCHA, WebGL, closed shadow content require human |
| Research | Bounded Ollama loop, 4 tools, evidence grounding, preamble skipping, link deduplication | Single concurrent task, 4K context, model-dependent quality |
