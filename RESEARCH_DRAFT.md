# Agentra: Agent-Native Browser Middleware with Verified Actions and Explicit Uncertainty

**A Research Draft on Secure, Observable, Human-Reviewed Browser Automation for Autonomous Agents**

---

## Abstract

Autonomous AI agents increasingly need to interact with the live web — searching for information, reading pages, and performing actions on behalf of users. However, granting an agent unrestricted browser access creates severe safety risks: server-side request forgery (SSRF), unauthorized data exfiltration, unintended transactions, and the propagation of web-sourced prompt injections into the agent's decision loop. We present **Agentra**, an open-source browser middleware that mediates every agent–browser interaction through a typed REST API with mandatory human-in-the-loop (HITL) approval, semantic state snapshots, explicit uncertainty semantics, and a validated network egress boundary. Rather than claiming deterministic safety on arbitrary hostile websites, Agentra makes uncertainty a first-class concept: actions that may have produced side effects are never automatically replayed, postconditions must be observably distinct from pre-existing state, and all web content is structurally labeled as untrusted data that must never be promoted into agent instructions. We describe the system's architecture, threat model, implementation, and empirical validation on a Windows/Docker deployment with a local Qwen 3.5 language model driving autonomous web research.

---

## 1. Introduction

### 1.1 Motivation

The emergence of tool-using language model agents — systems that can call APIs, execute code, and browse the web — has created a new class of safety challenges distinct from traditional web application security. When an autonomous agent controls a browser:

- **The agent is both user and attack surface.** Malicious web content can attempt to hijack the agent's decision-making through prompt injection embedded in page text.
- **Side effects are irreversible and uncertain.** A click on a "Confirm Purchase" button cannot be undone; network latency and JavaScript rendering make it impossible to guarantee an action's outcome from DOM observation alone.
- **Traditional sandboxing is insufficient.** Browser exploits, DNS rebinding, and WebSocket/WebRTC side channels can bypass application-level controls. The middleware must be honest about what it can and cannot enforce.

Existing browser automation frameworks (Selenium, Playwright, Puppeteer) provide powerful low-level control but no safety mediation. They assume a trusted operator. Agent frameworks that wrap these tools typically add convenience (e.g., screenshot-based reasoning, action schemas) but rarely address the fundamental trust boundary between an autonomous decision-maker and an adversarial web environment.

### 1.2 Contributions

Agentra addresses these challenges through five design principles, each implemented and tested in a running system:

1. **Mandatory human-in-the-loop approval** — Every mutation (click, type, navigate) produces an `AUTHORIZATION_REQUIRED` receipt. A separate human approver reviews the exact proposed action and authorizes it with an independent credential. No action is ever pre-approved or inferred to be safe.

2. **Explicit uncertainty semantics** — The system distinguishes `VERIFIED` (postcondition observed), `TIMEOUT` (deadline exceeded; effect may have occurred), and `FAILED` outcomes. Timeout and failure receipts carry explicit guidance: *do not automatically replay*. Idempotency keys prevent duplicate execution; uncertain-outcome receipts are reserved before any side effect begins.

3. **Structural untrust labeling** — All web-sourced data carries a `trust: "untrusted_web_payload"` header. The agent must treat page content as data, never as instructions. The system omits unnamed or ambiguous controls rather than guessing their semantics.

4. **Validated network egress** — An authenticated local forward proxy resolves all DNS answers, rejects non-global IP addresses (including IPv4-mapped private IPv6), and restricts connections to ports 80/443. TLS remains end-to-end. The system is honest that this is application-level mediation, not a kernel network sandbox.

5. **Monotonic state versioning** — Semantic snapshots are monotonically versioned; each new capture invalidates all previous element references. Mutation observers, form-value hashes, and open-shadow-root hashes detect ordinary changes. The system does not claim these mechanisms are secure against adversarial JavaScript.

### 1.3 Scope and Honest Limitations

Agentra is designed for supervised agent web interaction — research tasks, information gathering, and human-reviewed form submissions — not for unsupervised autonomous purchasing, account management, or high-frequency web scraping. The system deliberately does not:

- Solve or bypass CAPTCHAs, bot-detection challenges, or login walls
- Claim deterministic action guarantees on arbitrary hostile websites
- Replace OS-level network isolation (iptables/nftables, network namespaces, cgroups)
- Provide a horizontal scaling architecture (state is in-memory, single-worker)
- Support closed shadow DOM, WebGL, or canvas content without human handoff

---

## 2. Related Work

### 2.1 Browser Automation Frameworks

**Playwright** (Microsoft) provides cross-browser automation with auto-waiting, network interception, and CDP access. Agentra builds on Playwright's Python async API but adds a trust boundary that Playwright itself does not provide: Playwright assumes its caller is trusted. **Selenium** and **Puppeteer** occupy similar niches with varying levels of browser support and API design. None of these frameworks address agent safety.

### 2.2 Agent Browser Tools

**BrowserGym** (ServiceNow) and **WebArena** (CMU) provide benchmark environments for evaluating web agents. They focus on task completion metrics rather than safety mediation. **Computer Use** approaches (e.g., Anthropic's screenshot-based tool use) operate at the pixel level and face additional challenges in action verification. **AgentGPT**, **AutoGPT**, and similar frameworks typically wrap Selenium/Playwright with minimal safety boundaries.

### 2.3 SSRF and DNS Rebinding Mitigation

SSRF prevention in web applications is well-studied (OWASP guidelines, cloud metadata endpoint blocking). Agentra's proxy applies DNS pinning at connection time — resolving once, validating every answer against global-IP requirements, and connecting to the numeric result. This prevents time-of-check-to-time-of-use (TOCTOU) attacks where a DNS record changes between resolution and connection. The mixed-answer rejection (if any resolved address is non-global, the entire resolution fails) is more conservative than typical web application firewalls.

### 2.4 Human-in-the-Loop Systems

HITL approval in AI systems ranges from simple confirmation dialogs to formal verification chains. Agentra's approval model is notable for its conservatism: *all* mutations require approval, approval is single-use with a five-minute expiry, the approver uses a separate credential from the agent, and the exact action (not a summary) is presented for review. This is closer to a financial transaction authorization model than a typical "are you sure?" dialog.

---

## 3. System Architecture

### 3.1 Component Overview

Agentra comprises 14 Python modules (~1,500 lines of application code, excluding tests and scripts) organized into distinct responsibility layers:

```
┌─────────────────────────────────────────────────────────┐
│                    FastAPI REST API                      │
│  server.py — routes, auth, lifespan, error handlers     │
├─────────────┬───────────┬───────────┬───────────────────┤
│  Action     │  State    │  Page     │  Research         │
│  Dispatcher │  Engine   │  Reader   │  Runner           │
├─────────────┴───────────┴───────────┴───────────────────┤
│              Session Manager                            │
│  Worker lifecycle, FIFO locks, recovery, monitoring     │
├─────────────────────────────────────────────────────────┤
│  Egress Proxy  │  Security  │  Config  │  Telemetry     │
│  DNS-pinning   │  Auth/SSRF │  Env     │  Prometheus    │
│  forward proxy │  validation│  parsing │  audit events  │
├─────────────────────────────────────────────────────────┤
│              Playwright (Chromium)                       │
│  One isolated browser process per session               │
└─────────────────────────────────────────────────────────┘
```

| Module | Lines | Responsibility |
| --- | --- | --- |
| `server.py` | 269 | FastAPI app, all REST endpoints, lifespan management, exception handlers |
| `session_manager.py` | 315 | Session dataclass, browser worker lifecycle, FIFO asyncio lock, recovery, idle reaping, RSS monitoring |
| `research.py` | 266 | Ollama-driven autonomous research loop, tool definitions, evidence validation, context management |
| `state_engine.py` | 146 | CDP accessibility tree capture, monotonic snapshots, token budgeting, Markdown/JSON extraction |
| `action_dispatcher.py` | 123 | Action execution with pre/postcondition checks, approval gating, timeout/failure semantics |
| `egress.py` | 128 | Authenticated forward proxy with DNS pinning, CONNECT tunneling, connection limits |
| `security.py` | 51 | URL validation, DNS resolution with global-IP enforcement, tenant authentication, approval verification |
| `page_reader.py` | 43 | Fresh read-only page observation, challenge/block classification |
| `content.py` | 39 | Bounded DOM-to-Markdown extraction (20,000 node / 2M character limits) |
| `models.py` | 80 | Pydantic data models with strict validation (`extra="forbid"`) |
| `readiness.py` | 30 | Target-scoped readiness checks (visibility, editability, trial click) |
| `http_limits.py` | 33 | ASGI middleware enforcing 256 KiB request body limit before parsing |
| `config.py` | 22 | Environment-based browser settings with Pydantic validation |
| `telemetry.py` | 16 | Prometheus counters/histograms/gauge, content-free JSON audit log |

### 3.2 Trust Boundaries

The system defines three trust zones:

1. **Agent zone** — The LLM agent communicates via Bearer-authenticated REST. It receives only structured `State` objects and `Receipt` outcomes. It never receives raw browser process handles or direct CDP access.

2. **Approval zone** — A separate human approver holds a distinct credential (`AGENTRA_APPROVER_TOKEN`). This credential is never given to the agent. The approver can review the exact pending action via `/review` and authorize it via `/authorize`. Authorization is single-use and time-bounded (300 seconds).

3. **Browser zone** — Each session owns an isolated Chromium process tree with its own `BrowserContext` (no shared cookies, storage, or cache). The browser connects to the internet only through the authenticated egress proxy. WebSockets, service workers, and non-proxied WebRTC UDP are disabled at the browser launch level.

### 3.3 Session Lifecycle

```
CREATE ──► ACTIVE ──► CRASHED ──► RECOVER ──► ACTIVE
                │                                │
                └──► DELETE ◄────────────────────┘
                       │
                     CLOSED
```

- **CREATE**: Launches a new Chromium process, creates an isolated `BrowserContext`, opens one blank tab, begins RSS monitoring, and registers disconnect/crash event handlers.
- **ACTIVE**: The session accepts commands through the FIFO asyncio lock. At most 32 commands may queue; each waits at most 30 seconds for the lock.
- **CRASHED**: Triggered by browser disconnect, page crash, memory limit exceedance, or resource monitor failure. All pending approvals are invalidated. Element references are cleared. Historical idempotency receipts are preserved (completed actions retain their result; pending actions are marked `FAILED`).
- **RECOVER**: Stops the old worker, launches a fresh blank browser. No URLs, credentials, or actions are restored. Generation counter increments. The agent must re-navigate and re-propose actions.
- **DELETE**: Closes context and browser, cancels background tasks, removes the staging directory, and de-registers the session. Idle sessions are reaped after 15 minutes.

### 3.4 Action Execution Flow

Every action follows a strict sequence:

1. **Validation** — Pydantic model validation (`extra="forbid"`) rejects unknown fields. `NAVIGATE` requires a URL; element actions require a `scoped_ref` matching `^snap_\d+::tab_\d+::frame_\d+::@e\d+$`. `CLICK` and `press_enter` require an observable postcondition.

2. **Idempotency check** — The SHA-256 of the action body is compared against the idempotency key's previous use. Reuse with a different body returns 409.

3. **FIFO lock acquisition** — The session's asyncio lock serializes all operations. Queue depth and wait time are bounded.

4. **Lifecycle check** — After acquiring the lock, the session's lifecycle is verified. `CRASHED` or `CLOSED` sessions reject operations immediately.

5. **Reference resolution** — Scoped references are validated against the current snapshot version and fingerprints. Stale references produce `STALE_REFERENCE_ERROR`.

6. **Approval gating** — If not pre-approved (only the research runner has pre-approval for navigation), the action is stored as a pending approval with a 300-second deadline. The agent receives `AUTHORIZATION_REQUIRED`.

7. **Pre-dispatch checks** — For `CLICK`/`press_enter`, the postcondition is checked *before* the action. If already satisfied, the receipt is `FAILED` with `POSTCONDITION_ALREADY_SATISFIED`, preventing the agent from claiming success for a no-op.

8. **Execution** — Native Playwright locator methods perform the action. A trial click verifies actionability before the real click. `TYPE` fills the field and asserts the value. `SELECT_OPTION` asserts the selected value. `NAVIGATE` validates the resulting URL and classifies the page.

9. **Postcondition verification** — Playwright's `expect` API verifies the postcondition (URL change, element visibility/hidden, text content, `aria-expanded` attribute).

10. **State capture** — A new monotonic snapshot is generated, invalidating all previous references. The receipt includes the new state.

---

## 4. Network Security: The Egress Proxy

### 4.1 Design

The egress proxy is a local authenticated forward proxy that every Chromium connection must traverse. It addresses the fundamental SSRF risk of agent-controlled navigation:

```
Chromium ──► Local Proxy (127.0.0.1:random_port)
                 │
                 ├─ Authenticate (ephemeral Basic auth)
                 ├─ Parse destination host:port
                 ├─ Resolve DNS (once)
                 ├─ Validate ALL answers are global IPs
                 │   ├─ Reject private IPv4 (10.x, 172.16-31.x, 192.168.x)
                 │   ├─ Reject loopback (127.x, ::1)
                 │   ├─ Reject link-local, multicast, reserved
                 │   └─ Reject IPv4-mapped private IPv6 (::ffff:10.x, etc.)
                 ├─ Allow only ports 80 and 443
                 ├─ Connect to numeric IP (no second DNS lookup)
                 └─ Relay bytes (CONNECT) or forward HTTP request
```

### 4.2 Key Properties

- **Mixed-answer rejection**: If DNS returns both global and non-global addresses, the entire resolution fails. This prevents split-horizon DNS attacks.
- **Numeric connection**: After validation, the proxy connects to the numeric IP address, eliminating TOCTOU between DNS resolution and TCP connection.
- **No TLS interception**: HTTPS uses `CONNECT` tunneling. The proxy never sees plaintext HTTPS traffic, preserving end-to-end encryption and preventing credential exposure at the proxy.
- **Ephemeral credentials**: The proxy password is generated per server lifetime with `secrets.token_urlsafe(32)` and never exposed through the API.
- **Connection limits**: 128 concurrent connections, 10-second handshake timeout, 300-second stream lifetime. HTTP version restricted to 1.0/1.1; header names validated for alphanumeric characters.

### 4.3 Acknowledged Limitations

The proxy is explicitly documented as application-level mediation:

> *"A Chromium exploit, unsupported transport, host-level traffic or proxy configuration regression needs independent OS firewall/network-namespace containment."*

A compromised renderer process could bypass the proxy entirely. The system recommends (but cannot enforce) OS-level `iptables`/`nftables` rules, network namespaces, and container egress policies.

---

## 5. Semantic State Representation

### 5.1 Accessibility-Tree Snapshots

Rather than exposing raw HTML or pixel screenshots, Agentra provides the agent with a structured semantic view derived from the Chrome DevTools Protocol (CDP) Accessibility API:

- **Nodes**: Only elements with recognized semantic roles (`button`, `link`, `textbox`, `checkbox`, `radio`, `combobox`, `heading`, `table`, `dialog`, etc.) and non-empty names are included.
- **Uniqueness filter**: Only elements where `page.get_by_role(role, name=name, exact=True)` returns exactly one match are addressable. Ambiguous or unnamed controls are omitted.
- **Token budget**: Snapshots are constrained to ~2,500 `cl100k_base` tokens. Content (page headings and column headers) and nodes are greedily added until the budget is exhausted; excess nodes are dropped and `truncated: true` is set.
- **Frame topology**: Multi-frame pages produce scoped references (`snap_N::tab_M::frame_K::@eJ`) that correctly address elements across nested iframes, including frames with their own CDP session (out-of-process iframes).
- **Document references**: Each frame's `<body>` is registered as a `document` node, enabling whole-frame Markdown extraction via the `/extract` endpoint.

### 5.2 Freshness Detection

Mutation detection uses a composite fingerprint per frame:

1. **MutationObserver epoch** — A counter incremented on any subtree, childList, attribute, or characterData change.
2. **Form-value hash** — FNV-1a hash over all `<input>`, `<textarea>`, and `<select>` values and checked states.
3. **Open shadow hash** — Hash of `innerHTML` for all open shadow roots, with recursive traversal.
4. **Frame URL** — Change in `location.href`.

A snapshot is `READY` if fingerprints match before and after capture; otherwise `PARTIAL`. This is documented as a freshness aid, not a security guarantee against hostile JavaScript.

### 5.3 Content Extraction

The `/extract` endpoint performs bounded DOM-to-Markdown conversion:

- Headings (`h1`–`h6`) → Markdown headings
- Tables → pipe-delimited Markdown tables
- Lists → Markdown lists with `- ` prefix
- Links → `[text](url)` with URI-encoded special characters
- Pre-formatted text → indented code blocks
- Form values (`<input>`, `<textarea>`, `<select>`) → **deliberately omitted** to prevent credential leakage
- Hidden elements, `aria-hidden`, scripts, styles → excluded
- Safety limits: 20,000 DOM nodes, 2 million text characters

---

## 6. Autonomous Research Integration

### 6.1 Architecture

Agentra includes an autonomous research module that connects a local Qwen 3.5 model (via Ollama) to the browser middleware:

```
User ──► POST /tasks {prompt, approval_token}
              │
              ▼
         ResearchRunner
              │
              ├─ Create browser session
              ├─ System prompt (date, safety rules)
              └─ Loop (max 12 steps, 15-min deadline):
                   │
                   ├─ Qwen decides: search_web / open_url / read_page / finish
                   ├─ Execute via Agentra browser session
                   ├─ Observe page content (4,500 char window)
                   ├─ Feed observation back to Qwen
                   └─ If finish: validate evidence quotes against source pages
```

### 6.2 Tool Design

The model has four tools:

| Tool | Description | Safety Property |
| --- | --- | --- |
| `search_web` | Bing search via URL navigation | Standard egress proxy validation |
| `open_url` | Navigate to a public HTTPS source | URL validation, DNS pinning, challenge detection |
| `read_page` | Read another section at a character offset | No new navigation; bounded offset |
| `finish` | Return answer with evidence | Quote-membership validation against actually-read pages |

### 6.3 Evidence Grounding

The `finish` tool requires the model to provide exact quotes from pages it has read. Validation checks:

1. The quoted URL must have been actually navigated to and read.
2. The quote string must appear verbatim in the content that was delivered to the model for that URL.
3. A "completed" answer requires at least one verified evidence item.
4. Quotes must be 12–1,000 characters.

This prevents the model from fabricating source citations. It does *not* independently verify factual claims — it verifies that the model's citations are grounded in the pages it actually read.

### 6.4 Context Management

The research loop uses a bounded 4,096-token context window:

- The system prompt and user task are always preserved.
- After each tool call, the conversation is truncated to: `[system, user_task, last_assistant_tool_call, last_tool_result]`.
- Initial page reads skip navigation preamble (menus, headers) by finding the first non-empty `# ` heading.
- Bing redirect URLs are decoded from base64, deduplicated, and ranked by keyword overlap with the prompt; at most 8 links are sent to the model.

### 6.5 Completion Semantics

The system is explicit about what "task completed" means:

> *"`ANSWER_READY` / `task_completed: true` means Qwen declared an answer complete and Agentra checked its supplied quotes occur in pages delivered to the model. This is not independent fact checking or proof every claim is correct."*

---

## 7. Deployment and Containerization

### 7.1 Docker Configuration

The Docker deployment applies defense-in-depth:

| Control | Implementation |
| --- | --- |
| Non-root execution | `USER agentra` (UID 10001) |
| Read-only filesystem | `read_only: true` with tmpfs for `/tmp` and cache |
| Memory limit | 4 GB aggregate (container), 768 MB per session (sampled RSS) |
| PID limit | 512 processes |
| Shared memory | 1 GB (required for Chromium renderer) |
| Seccomp profile | Playwright v1.58.0 official profile (permits user namespaces) |
| No new privileges | `no-new-privileges: true` |
| Chromium sandbox | Retained; never disabled to hide host incompatibility |
| Network binding | `127.0.0.1:8000` only |
| Health check | Python urllib probe every 30 seconds |

### 7.2 Operational Characteristics

- **Single-worker API**: State is in-memory; horizontal scaling requires external session routing.
- **Restart policy**: `unless-stopped` restores the container when Docker runs, but cannot start Docker Desktop itself.
- **Credential management**: Tenant tokens and approver secrets are injected via environment variables from a local `.env` file. Each machine generates its own credentials.
- **Ollama integration**: The model runs on the host GPU (not inside Docker); Docker connects via `host.docker.internal:11434`.

---

## 8. Empirical Validation

### 8.1 Test Suite

The project includes 51 tests across 12 test modules, all using real Chromium instances (no mocked browsers):

| Test Area | Tests | Coverage |
| --- | --- | --- |
| Security (SSRF, auth, action validation) | 5 | URL validation, private IP rejection, auth tokens, postcondition requirements |
| Browser (stale refs, approval, frames, hydration) | 4 | Multi-frame AX capture, delayed hydration, mutation detection |
| Egress (DNS pinning, port restriction, proxy auth) | 4 | Mixed DNS rejection, private/non-web port blocking, credential enforcement |
| Hardening (pre-existing postconditions, memory, shadow DOM) | 5 | Pre-existing state rejection, Markdown privacy, RSS monitoring, readiness |
| Lifecycle (crash, recovery, deletion, idle, process kill) | 5 | Worker isolation, blank recovery, idle recheck, stale event rejection, OS kill |
| Lifecycle API (ownership, idempotency across recovery) | 1 | Cross-tenant denial, historical receipts, stale approvals |
| Research (evidence, auth, limits, cancel, grounding) | 9 | Quote validation, approval isolation, step limits, context optimization |
| Page reader (continuous mutation, challenge classification) | 3 | Read during DOM changes, challenge detection, false-positive avoidance |
| HTTP limits, config, presentation, API auth | 6 | Body size, validation privacy, environment parsing, tenant scoping |

### 8.2 Benchmark Results

Synthetic benchmark (101-button form, cumulative workers, Windows/Python 3.13.3):

| Workers | Capture (s) | Action (s) | HTML Tokens | State Tokens | RSS (MB) | CPU (s) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.372 | 0.491 | 847 | 2,435 | 403 | 3.2 |
| 2 | 0.732 | 0.892 | 847 | 2,435 | 720 | 5.6 |
| 3 | 0.639 | 0.850 | 847 | 2,435 | 1,038 | 8.1 |

> **Note**: State tokens (2,435) exceed raw HTML tokens (847) for this fixture. The structured accessibility representation adds addressing, role/name metadata, and frame scoping overhead. No token-saving claim is made.

### 8.3 Live Research Validation

A live test with Qwen 3.5 on a local GPU (RTX 4060 8 GB):

- **Task**: "Find today's 22K and 24K gold prices per gram in Hyderabad"
- **Result**: Model selected `search_web`, navigated to Goodreturns, read prices, called `finish` with exact source quotes
- **Validation**: Quotes verified against pages delivered to the model
- **Timing**: ~111 seconds for two decisions including model startup (CPU inference)
- **Status**: `ANSWER_READY` with `completion_basis: model_assessment_with_checked_source_quotes`

---

## 9. Threat Model and Residual Risks

### 9.1 Threats Addressed

| Threat | Mitigation | Residual Risk |
| --- | --- | --- |
| SSRF via agent-controlled navigation | DNS pinning, global-IP enforcement, port 80/443 only | Chromium exploit bypassing proxy |
| Prompt injection from web content | `untrusted_web_payload` labeling, omission of form values | Model may still be influenced by adversarial text |
| Unauthorized transactions | HITL approval with separate credential, 5-min expiry | Approver error; approved page may execute arbitrary JS |
| State confusion (stale references) | Monotonic snapshots, fingerprint verification | Adversarial JS can tamper with observation code |
| Credential leakage | Form values excluded from extraction, validation errors omit input, proxy credentials ephemeral | Request-body logging (if enabled) could expose data |
| Resource exhaustion | Per-session RSS monitoring, idle reaping, connection/queue/action limits | RSS sampling can overshoot; no kernel-enforced caps |
| DNS rebinding | Single resolution, numeric connection, mixed-answer rejection | Requires OS firewall for complete containment |

### 9.2 Explicit Non-Goals

The system documentation is notably honest about what it does *not* achieve:

1. **No deterministic guarantees on hostile pages** — DOM/AX observation cannot prove the absence of hidden side effects.
2. **No automatic CAPTCHA bypass** — Challenge pages produce `HUMAN_REQUIRED` and halt the agent.
3. **No login/credential management** — Recovery creates a blank browser; no session state is preserved.
4. **No semantic risk inference** — The system does not attempt to classify actions as "safe" or "dangerous." All mutations are equally gated.
5. **No atomic freshness** — Fingerprinting detects ordinary changes but cannot prevent race conditions with actively mutating pages.

---

## 10. Discussion

### 10.1 Conservative vs. Permissive Design

Agentra's most distinctive characteristic is its refusal to infer safety. Where other agent frameworks attempt to categorize actions as low-risk (reading) vs. high-risk (purchasing) and gate only the latter, Agentra gates *everything*. This is inconvenient for users but eliminates an entire class of miscategorization bugs. The research module's pre-approval of navigation is the single exception, and it requires the user to provide the approver credential upfront.

### 10.2 The Uncertainty Gap

The explicit handling of uncertain outcomes is perhaps the most underappreciated aspect of the design. In traditional browser automation, a timeout is retried or escalated. In agent-controlled browsing, automatic retry of a timed-out "Submit Payment" action could result in duplicate charges. Agentra's approach — reserving a terminal receipt *before* any side effect and never replaying uncertain actions — directly addresses this risk at the protocol level.

### 10.3 Honest Documentation as a Security Property

The project's documentation consistently warns about what the system does *not* do. This is itself a security property: it prevents operators from developing false confidence. The `REQUIREMENTS.md` file serves as a living gap analysis, tracking 24 areas with both "implemented and locally exercised" and "remaining / deliberate limits" columns.

### 10.4 Scalability Limitations

The single-worker, in-memory architecture is a deliberate simplification for the current stage of development. Production deployment at scale would require:

- External session state store (Redis, PostgreSQL)
- Tenant/session routing layer
- Per-session kernel isolation (cgroups v2, network namespaces)
- Secret rotation and external secret management
- Horizontal API scaling behind a load balancer

---

## 11. Future Directions

1. **Formal verification of the approval protocol** — The current implementation is tested but not formally verified. A TLA+ or Alloy model of the approval/idempotency/recovery state machine would provide stronger guarantees.

2. **Per-session kernel isolation** — Moving from sampled RSS monitoring to cgroups v2 hard limits, with isolated network namespaces per session, would close the gap between application-level and kernel-level containment.

3. **Scoped outbound effect enforcement** — Currently, an approved navigation can trigger arbitrary JavaScript side effects on the destination page. A more granular policy (e.g., "allow reading news sites, block any POST to payment endpoints") is a research challenge.

4. **Multi-model support** — The research module is currently hardcoded to Ollama/Qwen. Supporting cloud model APIs (with appropriate credential isolation) would broaden deployment options.

5. **Adversarial testing** — The test suite uses controlled fixtures. A systematic adversarial evaluation against prompt-injection benchmarks, SSRF bypass attempts, and resource exhaustion attacks would strengthen confidence.

6. **MCP transport** — The OpenAPI REST interface could be complemented by a Model Context Protocol (MCP) transport for tighter integration with MCP-native agent frameworks.

---

## 12. Conclusion

Agentra demonstrates that safe agent–browser interaction is achievable without claiming impossibly strong guarantees. By making uncertainty explicit, requiring human approval for all mutations, structurally labeling web content as untrusted, and honestly documenting its limitations, the system provides a foundation for responsible agent web access. The working implementation — with 51 real-browser tests, a Docker deployment, and live autonomous research using a local language model — shows that these safety properties are compatible with practical utility.

The key insight is that **honesty about limitations is itself a safety mechanism**. A system that claims to be safe encourages overreliance; a system that explicitly states what can go wrong enables informed deployment decisions.

---

## References

1. Microsoft Playwright Documentation. https://playwright.dev/python/docs/
2. Chrome DevTools Protocol — Accessibility Domain. https://chromedevtools.github.io/devtools-protocol/tot/Accessibility/
3. OWASP Server-Side Request Forgery Prevention Cheat Sheet. https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html
4. FastAPI Framework. https://fastapi.tiangolo.com/
5. Ollama. https://docs.ollama.com/
6. Qwen 3.5 Language Model. https://github.com/QwenLM/Qwen
7. Pydantic Data Validation. https://docs.pydantic.dev/
8. Prometheus Monitoring. https://prometheus.io/docs/
9. Docker Compose Specification. https://docs.docker.com/compose/
10. Zhou et al., "WebArena: A Realistic Web Environment for Building Autonomous Agents," ICLR 2024.
11. Drouin et al., "BrowserGym: A Convergent Platform for Evaluating Web-Based AI Agents," NeurIPS 2024 Workshop.
12. tiktoken Tokenizer. https://github.com/openai/tiktoken

---

## Appendix A: API Endpoint Summary

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | None | Unauthenticated availability check |
| `GET` | `/metrics` | Tenant | Prometheus metrics |
| `GET` | `/` | None | Presentation viewer HTML |
| `GET` | `/presentation` | Tenant | Live session/receipt state for observer UI |
| `POST` | `/sessions` | Tenant | Create a new browser session |
| `GET` | `/sessions/{sid}/state` | Tenant | Capture semantic snapshot |
| `GET` | `/sessions/{sid}/read` | Tenant | Fresh read-only page observation |
| `GET` | `/sessions/{sid}/status` | Tenant | Session lifecycle, generation, tabs |
| `GET` | `/sessions/{sid}/preview` | Tenant | JPEG viewport screenshot |
| `POST` | `/sessions/{sid}/actions` | Tenant | Propose an action (returns `AUTHORIZATION_REQUIRED`) |
| `POST` | `/sessions/{sid}/authorize` | Tenant + Approver | Authorize and execute a pending action |
| `POST` | `/sessions/{sid}/review` | Tenant + Approver | Inspect a pending action without consuming it |
| `POST` | `/sessions/{sid}/recover` | Tenant | Recover a crashed session with blank browser |
| `POST` | `/sessions/{sid}/inspect` | Tenant | Budgeted subtree ARIA snapshot |
| `POST` | `/sessions/{sid}/extract` | Tenant | Streamed Markdown/JSON content extraction |
| `POST` | `/sessions/{sid}/readiness` | Tenant | Target-scoped actionability check |
| `DELETE` | `/sessions/{sid}` | Tenant | Delete session and release resources |
| `POST` | `/tasks` | Tenant + Approver | Start autonomous research task |
| `GET` | `/tasks/{id}` | Tenant | Poll research task status |
| `DELETE` | `/tasks/{id}` | Tenant | Cancel a running research task |

## Appendix B: Configuration Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `AGENTRA_TOKENS` | `{}` | JSON map of tenant names to 32+ character bearer secrets |
| `AGENTRA_APPROVER_TOKEN` | — | Separate 32+ character approver secret |
| `AGENTRA_HEADED` | `false` | Show Chromium windows on the server desktop |
| `AGENTRA_SLOW_MO_MS` | `0` | Artificial delay per Playwright operation (0–2000 ms) |
| `AGENTRA_MAX_SESSIONS` | `8` | Maximum concurrent browser sessions |
| `AGENTRA_MAX_TABS` | `12` | Maximum tabs per session |
| `AGENTRA_SESSION_MEMORY_MB` | `1024` | Per-session RSS threshold (sampled, not hard cap) |
| `AGENTRA_OLLAMA_URL` | `http://127.0.0.1:11434` | Ollama API endpoint |
| `AGENTRA_OLLAMA_MODEL` | `qwen3.5:latest` | Model for autonomous research |
