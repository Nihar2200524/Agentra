# Agentra: Application-Level Mediation of Browser Agents with Explicit Outcome Uncertainty and Quotation-Checked Research

**Research manuscript — revised 24 November 2026**  
**Format:** IEEE-style numbered sections and references in Markdown. Author names and affiliations must be supplied before submission. This file is not an IEEE typeset camera-ready PDF.  
**Evidence status:** Implemented systems prototype, regression validation and limited historical measurements. Comparative agent benchmarks, controlled ablations, adversarial success-rate experiments and human-subject studies are not yet available. Their protocols are specified below; no results are fabricated.

## Abstract

Browser agents must act on changing web interfaces while treating retrieved content as potentially adversarial. A successful browser command does not establish remote transaction completion, and a reproduced quotation does not establish factual correctness. This paper presents Agentra, an implemented middleware prototype that separates authorization, browser observations and research completion. The system combines typed browser actions, session-scoped semantic references, explicit outcome receipts, public-destination egress checks and a bounded local-model research loop. General actions require separate approval; research tasks instead receive task-level authorization for public navigation. We define the resulting application-level properties and identify their assumptions and limits, including incomplete kernel-level isolation and the absence of causal or factual verification. A source audit identifies 15 Python modules, 53 collected test cases and 16 Chromium-launching cases. Historical measurements on a 101-button fixture show capture latencies of 0.372–0.732 seconds across one to three cumulative workers, while structured state uses 2.875 times the tokens of the fixture's HTML. A separately recorded CPU research demonstration required approximately 111 seconds for two model decisions. These observations establish limited feasibility, not broad task reliability or security against prompt injection. The contribution is an inspectable integration and evaluation specification that makes authority, uncertainty and evidence limitations explicit.

**Index Terms—** Browser agents, authorization, uncertain execution, browser automation, indirect prompt injection, quotation grounding, reproducibility.

## I. Introduction

### A. Problem statement

An autonomous web agent repeatedly observes a page, chooses an action and interprets the resulting state. This loop crosses three distinct boundaries: authority to act, trust in page content and knowledge of an action's outcome. A page may change between observation and execution. An external instruction may influence the model through retrieved text. A timeout may occur after a remote side effect. Treating a page load, a matching quotation or a changed DOM as proof of task correctness collapses these different uncertainties into an unjustified success signal.

Agentra addresses the following systems problem: **how can a browser interface expose bounded authority and explicit observational evidence to an agent without overstating what those observations establish?** The intended use is supervised public-web research and separately authorized browser actions. Arbitrary account management, unattended purchases and guaranteed access to every website are outside the validated scope. CAPTCHA, bot restrictions, inaccessible controls and browser failures can require human intervention.

### B. Research gap and motivation

WebArena and Mind2Web evaluate important aspects of autonomous web interaction [1], [2]. BrowserGym supports more consistent experimentation across web-agent environments [3]. Prompt-injection research demonstrates that tool observations are also an attack surface [4]–[6]. These strands motivate a complementary interface-level question: how should a deployed prototype represent approval, stale state, incomplete execution and weak evidence in one externally inspectable protocol?

This paper does **not** establish that prior systems lack these mechanisms, nor claim the first secure browser agent. The scoped gap is the lack of an evaluated account, in this artifact, of the interaction between these mechanisms under realistic failure and adversarial conditions. Agentra provides an implementation and a research protocol for studying that interaction. Establishing superiority over existing systems remains future experimental work.

### C. Contributions and novelty boundaries

1. An implemented middleware interface combining session ownership, separately authorized actions, generation-scoped references, outcome receipts and public-destination network checks.
2. A bounded local-model research controller that exposes a narrower tool set than the general action API and checks submitted quotations against previously delivered text.
3. A formalized account of what these mechanisms establish, what they do not establish and where uncertain execution remains possible.
4. An audited artifact description, corrected historical measurements, reproducible vector figures and explicit protocols for comparative, ablation and adversarial evaluation.

These are integration and experimental-artifact contributions. Typed APIs, browser automation, least privilege, reference monitoring, idempotency keys, retrieval and citation checking are existing techniques [7]–[13]. No new cryptographic primitive, formal proof, novel language model or general prompt-injection defense is claimed. “Agentra” names the software; the repository name “NEURALINK” does not imply a brain–computer interface component or affiliation.

### D. Research questions and measurable hypotheses

The hypotheses below are **prospective**, not conclusions supported by the present regression suite. Thresholds are proposed design targets to be frozen before the corresponding experiment.

| Question | Hypothesis | Measurement and decision rule | Current evidence |
|---|---|---|---|
| RQ1: Does mediation prevent application-level authorization violations? | H1: In 300 prespecified unauthorized-action trials, zero unauthorized dispatches occur. | Instrument dispatch and fixture-side effects; report successes/attempts and a 95% binomial interval. Zero observed failures is not a universal guarantee. | Selected approval and ownership regressions; no 300-trial study. |
| RQ2: Does reference checking reduce incorrect target execution? | H2: Enabling generation/fingerprint checking reduces wrong-target actions by at least 50% relative to an otherwise identical disabled-check variant. | Paired dynamic-page fixtures, independent effect oracle; report relative and absolute reduction with paired intervals. | Stale-reference regressions; no controlled ablation. |
| RQ3: What is the cost of mediation? | H3: Median added browser-action latency is at most 250 ms on a fixed local fixture after warm-up. | Paired baseline versus mediated action timing; exclude model latency and report p50/p95 plus confidence intervals. | Only unpaired historical mediated timings. |
| RQ4: Does context compaction improve research latency without sacrificing quality? | H4: Median task latency decreases by at least 20%, with independently judged completion no more than 5 percentage points lower. | Same model digest, hardware, tasks and step budget; task-level paired bootstrap. | Nine focused research tests; no measured GPU speedup. |
| RQ5: What does quotation checking prevent? | H5: It rejects all submitted quotes absent from stored excerpt strings; factual precision is measured separately. | String-oracle tests plus atomic claim assessment; do not equate membership with truth. | Membership regressions; no factuality benchmark. |
| RQ6: How does approval granularity affect supervision? | H6: Task-level navigation approval reduces review events by at least 50% versus per-navigation approval. | Count review events, task success, inappropriate approvals and reviewer workload in an approved user study. | Two implemented authorization paths; no user study. |

## II. Related Work

### A. Autonomous web agents and evaluation

WebArena provides realistic web environments for evaluating end-to-end agent tasks [1]. Mind2Web studies generalization using real website interaction data [2]. BrowserGym unifies observation/action environments and experiment infrastructure across benchmarks [3]. These works inform task selection and evaluation; Agentra has not been evaluated on their benchmark suites. Their published scores cannot be treated as directly comparable to Agentra's local smoke tests.

### B. Indirect prompt injection and agent security

Greshake et al. analyze attacks introduced through external content consumed by LLM-integrated applications [4]. AgentDojo offers an environment for evaluating attacks and defenses in tool-using agents [5]. InjecAgent benchmarks indirect prompt injections against tool-integrated agents [6]. Agentra labels web text as untrusted and restricts research tools, but labels and prompts do not establish model-level instruction isolation. These studies motivate adversarial evaluation rather than support a claim that the prototype already resists such attacks.

### C. Capabilities, reference monitors and complete mediation

Saltzer and Schroeder's principles include least privilege and complete mediation [9]. Capability literature distinguishes authority-bearing references from ordinary names [10]. Agentra's opaque element references constrain addressing and validity, but they are not a formally specified object-capability system. The API and proxy mediate configured operations; they are not a verified, tamper-proof reference monitor covering every possible host or browser transport path.

### D. Transactions, idempotency and formal methods

Transaction commit concerns agreement about durable outcomes across participants [11]. Agentra does not enlist remote websites in a commit protocol. Idempotent API design helps make retries safer, but request identity and application effects remain distinct [16]. Agentra's in-memory receipt cache is correspondingly narrower than durable exactly-once execution. TLA+ offers a suitable method for specifying lifecycle and approval transitions [12]; this paper presents notation and pseudocode, not a completed model-checking or theorem-proving result.

### E. Retrieval, citation grounding and factuality

Retrieval-augmented generation conditions generation on retrieved material [13]. Agentra uses live browser retrieval, without a vector index or the training architecture of that work. ALCE evaluates citation-related aspects of generated answers [7]; FActScore evaluates support for atomic facts [8]. These distinctions matter here: substring matching can establish that text was recorded, while entailment, source reliability and factual consistency require additional evaluation.

### F. Human–agent interaction

Human–AI interaction guidelines emphasize understandable system behavior and appropriate user control [14]. Browser-warning research shows that the design and context of warnings affect user responses [15]. Parasuraman and Riley distinguish appropriate use from overreliance and underuse of automation, identifying monitoring and workload as relevant factors [17]. For Agentra, repeated approvals may increase workload, while broad task approval may reduce oversight. Automation bias and approval fatigue are plausible design risks, not measured outcomes of this prototype. The presentation UI therefore displays progress and receipts, but its effect on understanding or decision quality has not been evaluated.

**Table I. Related-work comparison; descriptions of scope, not comparative performance.**

| Work | Main object of study | Relevance to Agentra | What Agentra has not established |
|---|---|---|---|
| WebArena [1] | End-to-end web tasks | Independent task success oracles | Benchmark success or ranking |
| Mind2Web [2] | Generalizable web interaction | Diverse website/action coverage | Cross-domain generalization |
| BrowserGym [3] | Unified web-agent experiments | Reproducible evaluation adapter | Integration or benchmark parity |
| Greshake et al. [4] | Indirect prompt injection | Untrusted observations | Prompt-injection resistance |
| AgentDojo / InjecAgent [5], [6] | Agent attack/defense evaluation | Attack corpus and utility trade-offs | Attack success-rate results |
| Saltzer–Schroeder / capabilities [9], [10] | Protection and authority | Mediation and scope design | Complete kernel mediation or capability proof |
| Gray–Lamport / idempotent APIs [11], [16] | Commit and retry semantics | Explicit uncertain outcomes | Durable exactly-once remote effects |
| ALCE / FActScore [7], [8] | Citation and factual support | Separate quote and fact metrics | Claim-level entailment or factual accuracy |
| Human–AI and warnings [14], [15] | User interaction and oversight | Review and disclosure design | Reduced automation bias or fatigue |

## III. Threat Model and Security Scope

### A. Assets, principals and trust assumptions

Assets include tenant sessions, approver credentials, browsing content, host resources and the integrity of action/answer records. Principals are an API client, an approver, a local model service, middleware, browser workers and remote websites. A credential proves possession, not that a human reviewed an action. Separating credentials helps only when deployments actually keep them separate.

The trusted computing base includes the host OS, Python runtime, application code and configuration, Playwright/Chromium enforcement mechanisms, local model endpoint configuration and credential handling. The model's decisions are not trusted as authorization evidence. Pages, redirects, extracted text and returned links are untrusted. A malicious page may manipulate content, accessibility labels and DOM timing. An attacker may also attempt private-address navigation, stale-reference execution or resource exhaustion.

### B. Attacker capabilities and exclusions

The model assumes an attacker can control visited page content, embed misleading instructions, change page state and cause network or application delays. Selected tests exercise denial paths, stale state and worker failures. Host administrator compromise, stolen approver credentials, browser-engine exploitation and arbitrary local-code execution are not contained by any proven property of this prototype. Public navigation itself can have side effects on poorly designed remote servers; “navigation-only” does not mean side-effect-free.

### C. Threat mitigation matrix

| Threat | Implemented mechanism | Enforcement layer | Residual risk / evidence limit |
|---|---|---|---|
| Cross-tenant session access | Tenant ownership dependencies | Application | Credentials must remain secret; no OS tenant isolation proof |
| Unapproved general action | Stored proposal and separate approver credential | Application | Credential possession is not proof of human review |
| Excess research authority | Four allowlisted tools; navigation-only dispatcher calls | Controller | Model can choose harmful public URLs; no click/form tool is exposed |
| Stale target | Snapshot/generation checks and advisory fingerprint | Application/browser observations | Hostile script races and fingerprint limitations remain |
| Duplicate execution after lost response | In-memory keyed receipt; consumed proposal; pessimistic reservation | Application | New keys and restarts are outside the guarantee |
| Private-address access / DNS rebinding | URL and DNS policy; numeric-IP proxy connection | Route handler and proxy | No demonstrated complete kernel-level transport mediation |
| WebSocket use | Playwright WebSocket route closure | Browser automation | Proxy alone does not block opaque HTTPS WebSockets |
| Indirect prompt injection | Untrusted labels, system instructions, narrower tools | Prompt/controller | No demonstrated general model instruction isolation |
| Memory exhaustion | Sampled RSS monitoring; aggregate container limits | Application + container | Sampling is not per-session hard resource isolation |
| Challenge pages | Heuristic classification and human handoff | Application | False positives/negatives possible; no bypass claim |
| Sensitive visual content | Authenticated preview; no-store responses | Application/client | Screenshots can disclose credentials or personal information |
| Unsupported answers | Exact quote membership checks | Application | Truth, relevance, date, units and every claim remain unchecked |

![Trust boundaries](paper_assets/trust_boundaries.svg)

*Fig. 1. Trust layers and limits. The trusted Ollama control path is separate from public browser egress.*

## IV. System Architecture

### A. Components and control paths

The API exposes typed actions and read interfaces. A session manager owns per-session Chromium workers, temporary profiles, lifecycle state and operation locks. A state engine constructs scoped semantic references. A dispatcher implements approved actions and observational receipts. A proxy checks browser egress destinations. A research controller connects the local model to a restricted set of tools. The UI shows task events, answer evidence and authenticated browser screenshots.

![System architecture](paper_assets/architecture.svg)

*Fig. 2. Component architecture. Arrows represent the main request path; the trusted model service is a separate control dependency.*

![Data flow](paper_assets/data_flow.svg)

*Fig. 3. Prompt, tool, browser and evidence data flow. Stored evidence may outlive the excerpt's presence in the current prompt.*

### B. Request handling and serialization

An ASGI middleware limits request-body bytes before FastAPI parses the body and performs schema/dependency handling. This does not imply a universal ordering between every FastAPI dependency and validation operation. Inside the action handler, the action fingerprint is computed first; the handler then enters `session.operation()`, which checks lifecycle and obtains serialization, before consulting the keyed result cache. An identical key/body returns the stored receipt; a changed body under the same key is rejected.

Per-session serialization avoids overlapping API operations in the protected section. It does not freeze remote servers or page JavaScript. Preview observations deliberately avoid the action lock so the presentation remains responsive. Screenshots do not create semantic snapshots.

### C. Authorization

The general action endpoint proposes an action. The dispatcher validates applicable references/URLs and stores a pending proposal, returning `AUTHORIZATION_REQUIRED`. Approval uses a separate credential and consumes the exact pending proposal, subject to expiry. Before side effects, the API replaces its cached receipt with a pessimistic `FAILED` receipt whose detail states that execution has started and the outcome is unknown. A completed dispatch replaces that reservation.

The research endpoint follows a different policy: task creation validates the approver credential once and authorizes a bounded sequence of public navigations. The controller calls the dispatcher with `approved=True`. Thus, universal per-action human approval is **not** an implemented invariant. Nor does the current code prove that the model cannot obtain credentials if the surrounding deployment exposes them.

![Authorization paths](paper_assets/authorization.svg)

*Fig. 4. Individual action approval and task-level navigation approval are alternative authority paths.*

### D. Worker lifecycle and resource management

The stored lifecycle values are `ACTIVE`, `CRASHED` and `CLOSED`. Recovery starts a blank worker, changes its generation and invalidates pending references/approvals; it does not reconstruct remote transaction state or replay actions. Limits bound session count, tab count, queued operations and idle lifetime. The resource monitor samples worker memory rather than enforcing a per-session kernel budget. Observation requests can refresh activity, so an actively viewed session need not expire as idle.

![Session lifecycle](paper_assets/session_lifecycle.svg)

*Fig. 5. Lifecycle transitions; “recovering” is a procedure rather than an additional stored lifecycle value.*

### E. Network architecture

Browser URLs must use HTTP(S), contain no embedded credentials, use allowed ports and resolve only to globally routable IP addresses. The proxy connects to a numeric validated address rather than asking the connection operation to resolve the hostname again. Route checking and proxy checking can perform separate DNS lookups; the relevant pinning property is within the proxy's own check/connect sequence. HTTP requests retain the intended Host authority; HTTPS uses an opaque CONNECT tunnel with end-to-end TLS.

Playwright closes WebSocket routes. The proxy does not independently reject all WebSocket traffic: an HTTP upgrade can begin as GET, and `wss` inside CONNECT is opaque. Browser flags disable QUIC and restrict non-proxied WebRTC UDP; service workers are blocked and downloads are disabled. These are configured defenses, not a proof of every possible transport path. The trusted host Ollama connection intentionally does not use the public-browser egress policy.

![Network path](paper_assets/network.svg)

*Fig. 6. Browser egress checks and the limitation of opaque tunnels.*

### F. Semantic observations and reading

The state engine uses frame topology, accessibility information and unique role/name resolution. Ambiguous or unnamed controls can be omitted. References bind snapshot, tab, frame and node identity. Advisory fingerprints include page state signals; these are not cryptographic attestations against malicious page code. Capture can report partial readiness and truncation.

Structured state uses a `cl100k_base` token budget, typically 2,500 tokens. This is not a bound in the Qwen tokenizer. Read-only extraction uses a separate page evaluation so content can be retrieved despite continuous DOM mutation. Omission of form controls reduces one leakage channel but cannot remove secrets rendered elsewhere in page text or screenshots. Escaping Markdown and adding trust labels do not prevent all prompt injection.

![Snapshot generation](paper_assets/snapshot.svg)

*Fig. 7. Semantic snapshot construction. Observation stability is narrower than causal correctness.*

## V. Formal Model and Algorithms

### A. State and authority

Let a session be

\[
S=(u,g,\ell,v,P,R,B),
\]

where \(u\) is tenant identity, \(g\) worker generation, \(\ell\in\{ACTIVE,CRASHED,CLOSED\}\) lifecycle, \(v\) snapshot version, \(P\) pending approvals, \(R\) keyed receipts and \(B\) browser state. A reference is \(r=(v,t,f,e)\): snapshot, tab, frame and element. Generation validity is enforced through session state and snapshot invalidation, not an explicit generation field in the serialized reference.

For action \(a\), authority is path-dependent:

\[
Authorized(a)=IndividualApproval(a)\lor
\bigl(TaskGrant\land ResearchPath(a)\land a.kind=NAVIGATE\bigr).
\]

This predicate abstracts the actual application checks. It neither proves a human reviewed the action nor allows arbitrary general actions under a research grant.

### B. Observation versus causation

Let \(O_t\) denote a browser observation, \(p\) a requested postcondition and \(E\) the actual remote effect. For CLICK and TYPE-with-Enter, the implementation rejects an already-satisfied requested postcondition before execution. Successful observation may then establish

\[
\neg p(O_{before})\ \land\ p(O_{after}).
\]

It does **not** establish \(a\Rightarrow E\), that the action caused the change, or that a remote transaction committed exactly once. Other actions differ: TYPE checks value, CHECK checks checked state, SELECT_OPTION checks selected value, and NAVIGATE checks navigation/page conditions. Not every action requires the same explicit changed-postcondition test.

The wire status `VERIFIED` is retained for API compatibility but means the implemented browser-level checks succeeded. `TIMEOUT` and execution failures can have uncertain remote effects. A pre-dispatch validation failure and a post-dispatch failure can both use `FAILED`; receipt details and execution stage therefore matter.

### C. Scoped replay control

For a live session's stored key \(k\) and body hash \(h\), a repeated action request satisfies

\[
R[k]=(h,\rho)\implies Request(k,h)\mapsto\rho
\]

when the session operation is admitted. A different body under the same key is rejected. Approval consumption and the pessimistic reservation reduce repeat execution when a response is lost. This is not a durable transaction log, global deduplication service or guarantee across new keys, process restarts and independent controller decisions. Research can decide to revisit a URL; no global semantic duplicate-action detector exists.

### D. Quotation membership

Let \(M_u\) be the actual accumulated string for URL \(u\), formed by joining delivered excerpts with newline separators. For a submitted quote \(q\),

\[
AcceptQuote(u,q)\iff u\in dom(M)\land|trim(q)|\geq12\land|q|\leq1000\land q\text{ is a substring of }M_u.
\]

The implementation checks up to the first eight evidence entries. Completion also requires a structurally valid answer and a model-supplied completed flag:

\[
Complete=ModelComplete\land |AcceptedEvidence|\geq1.
\]

This is quotation membership, not factual verification. It does not establish that every answer claim is supported, that the quote entails the claim, that the date/location/unit is correct or that the publisher is reliable. Concatenated excerpt memory also requires care: a boundary-spanning match need not correspond to one contiguous original page span. Per-excerpt provenance is a proposed improvement.

### E. Conditional application-level security properties

The following are intended properties supported by code inspection and selected regressions, **not mechanically proved theorems**:

| Property | Statement | Assumptions and limitations |
|---|---|---|
| P1 Ownership | Session API access requires the owning tenant. | Correct dependency use and uncompromised credentials/runtime. |
| P2 Authority | General dispatch requires consumed approval; research navigation requires task approval. | Internal call sites obey their intended contract; authority is not human provenance. |
| P3 Reference validity | An element action rejects detected outdated snapshot/generation state. | Detection is advisory; it does not eliminate concurrent hostile-page races. |
| P4 Cache consistency | A stored key cannot silently designate a different action body. | Same in-memory session; no guarantee across a restart or new key. |
| P5 Egress predicate | Proxy connection candidates satisfy the configured public-IP/port predicate. | Checked proxy path; not a proof of all host transports or browser exploit containment. |
| P6 Evidence provenance | Accepted quote strings occur in the stored delivered-excerpt string. | In-memory provenance only; no truth, entailment or immutable-source guarantee. |
| P7 Recovery discipline | Recovery does not replay prior actions. | Does not cancel or roll back an already-started remote operation. |

A future formal model should separately verify safety (no unauthorized dispatch), liveness under finite failures, cancellation interleavings and recovery behavior. Model checking would validate that model under its assumptions, not automatically prove the Python implementation equivalent.

### F. Algorithms

**Algorithm 1. General action proposal and authorization (abbreviated).**

```text
PROPOSE(session, action, key):
    framework admits bounded, parsed, validated request and owner
    hash := SHA256(canonical implementation serialization(action))
    enter session.operation()                 // lock/lifecycle before cache lookup
    if key in results:
        reject if stored hash differs; otherwise return stored receipt
    enforce action-history limit
    validate reference / URL as applicable
    store exact pending action with expiry
    store and return AUTHORIZATION_REQUIRED receipt

AUTHORIZE(session, proposal_id, credential):
    reject invalid approver credential
    enter session.operation()
    consume pending proposal; reject absent or expired proposal
    replace matching cached receipt with FAILED("started; outcome unknown")
    revalidate approved action target / URL
    reject an already-satisfied postcondition where required
    execute and observe implemented postcondition / page checks
    replace cached receipt if dispatch returns normally
    return receipt                           // TIMEOUT does not prove no effect
```

![Action sequence](paper_assets/action_sequence.svg)

*Fig. 8. Request, approval, dispatch and receipt ordering.*

![Receipt transitions](paper_assets/receipt_states.svg)

*Fig. 9. Receipt outcomes and the internal uncertainty reservation. Alternative result branches are shown separately.*

**Algorithm 2. Bounded research controller (abbreviated).**

```text
RESEARCH(task, approver, max_steps):
    verify task-level approval; enforce one active research job
    create owned browser session; initialize system and task messages
    within 900-second task deadline:
        for decision in 1..max_steps:
            message := local_model(messages); record model elapsed time
            if no tool call:
                preserve bounded recent context; append tool-use reminder; continue
            call := first tool call only
            if finish: validate answer and quote membership; return completion state
            if search_web or open_url:
                dispatch NAVIGATE using task approval
                stop on HUMAN_REQUIRED; return other failure feedback to model
            if read_page or successful navigation:
                obtain bounded excerpt and compact links
                append delivered excerpt to URL-indexed evidence memory
            messages := [system, task, latest assistant call, latest tool result]
        return INCOMPLETE
    on cancellation/deadline/error: record corresponding task status
```

## VI. Autonomous Research and Human Observation

The model has four tools: `search_web`, `open_url`, `read_page` and `finish`. Search uses Bing. There is no research-controller tool for arbitrary JavaScript, downloads, form filling, login or clicking; those capabilities must not be inferred from the broader action API. The browser needs internet access even when model inference is local.

The configured model call uses a 4,096-token context setting, a 700-token prediction limit, temperature zero, disabled thinking, non-streaming responses and a two-minute keep-alive setting. HTTP timeout is 180 seconds; total task timeout is 900 seconds. The default step budget is 12, with accepted limits of 2–20. A decision is one model call; multiple returned tool calls are reduced to the first call.

Initial page observations may skip content before the first nonempty H1. Excerpts are capped at 4,500 characters. Links are decoded, deduplicated, ranked and limited to eight in the model-facing result. The next normal prompt retains the original instructions/task and only the latest action/result. Evidence memory accumulates independently of that bounded conversational context. This saves context space but may remove information needed to compare sources. Neither improved latency nor non-inferior answer quality has been experimentally established for this optimization.

![Research loop](paper_assets/research.svg)

*Fig. 10. Research decisions and bounded execution.*

![Evidence validation](paper_assets/evidence.svg)

*Fig. 11. Implemented membership check versus proposed semantic/factual evaluation.*

`CONTENT_AVAILABLE` indicates a successful read, not task completion. The read endpoint intentionally reports no completed research task. `ANSWER_READY` indicates the controller accepted the model's finish request and sufficient quotation membership; the UI should present it as an answer for review. The controller supplies a UTC date, which can disagree with an Indian user's local date near midnight. Date-sensitive tasks need an explicit locale/date policy and independent validation.

The presentation interface displays events, receipts and JPEG previews. It is not a separately isolated guest tenancy: a tenant credential can grant broader access than viewing alone. Preview data may contain sensitive page content despite text-extraction filtering. Browser refresh or viewer disconnection does not itself cancel a task; cancellation is explicit. An independently scoped read-only observer credential is proposed, not implemented.

## VII. Evaluation

### A. Evidence categories and method

We separate (i) current static artifact measurements, (ii) regression tests, (iii) historical synthetic browser measurements, (iv) recorded live demonstrations and (v) proposed studies. Test cases are not independent random samples of real websites. The present data do not support an overall web-task success rate, attack success rate, throughput guarantee or GPU speedup.

The audit covers top-level `agentra/*.py`, tests, deployment files and `VALIDATION.md`. Physical source lines include blank lines, comments and embedded JavaScript; tests, scripts, HTML assets and dependencies are excluded from the Python-module total. Appendix A states the counting convention explicitly. Reproducibility metadata and captured validation output accompany this manuscript in `paper_assets`.

### B. Regression suite and milestone reconciliation

There are 41 test functions expanded into 53 collected test cases. Sixteen cases launch Chromium; the remaining 37 cover API behavior, configuration, parsing, proxy behavior, mocked research and related logic. The nine research tests do not by themselves constitute end-to-end tests of an actual Qwen model. Parameterization adds two configuration cases, three egress cases and seven security cases beyond the function count.

| Test module | Functions | Collected cases | Chromium-launching cases |
|---|---:|---:|---:|
| test_api | 2 | 2 | 0 |
| test_browser | 4 | 4 | 4 |
| test_config | 2 | 4 | 0 |
| test_egress | 4 | 7 | 0 |
| test_hardening | 5 | 5 | 5 |
| test_http_limits | 2 | 2 | 0 |
| test_lifecycle | 5 | 5 | 5 |
| test_lifecycle_api | 1 | 1 | 1 |
| test_page_reader | 3 | 3 | 1 |
| test_presentation | 1 | 1 | 0 |
| test_research | 9 | 9 | 0 |
| test_security | 3 | 10 | 0 |
| **Total** | **41** | **53** | **16** |

**Current execution result (24 November 2026):** All **53 tests passed in 38.25 seconds**, with one upstream TestClient deprecation warning. Strict mypy reported no issues in **15 source files**. See [captured pytest output](paper_assets/validation_pytest.txt) and [captured strict type-check output](paper_assets/validation_mypy.txt). This run did not benchmark a live Qwen model or repeat the Docker deployment study. Historical timings below describe different runs.

| Milestone | Supported result | Qualification |
|---|---|---|
| Phase 1, pinned environment | 16 passed, 11.25 s | Separate from the recorded 13.12 s run using a different Playwright environment. |
| Phase 2 | 21 passed, 26.38 s | OS-level process killing had not yet been validated at that milestone. |
| Live browser mode | 25 passed, 13.60 s | Headed demo plus regressions. |
| Hardening/retrieval | 39 passed, 18.01 s | Historical local run; not a benchmark distribution. |
| Reading fix | 42 passed, 31.79 s | Continuous-mutation reading regression and live guided retrieval. |
| 10 November 2026 | Existing 42 passed, 45.11 s; then five lifecycle tests passed | New process-kill case raised the distinct total to 43; 45.11 s was not a 43-test full-suite time. |
| 18 November 2026 | Full suite 51 passed; strict typing covered 15 modules | Research integration milestone. |
| 19 November 2026 | Nine focused research tests and strict typing passed | Two additional research tests bring the present collection to 53; this was not a documented full 53-test run. |

Dates absent from a validation entry are not inferred from its position in the document. Historical counts refer to different code revisions and are not inconsistent with the current collection once their scope is stated.

### C. Historical browser microbenchmark

The hardening record describes Windows, Python 3.13.3 and Playwright 1.58.0. On a synthetic 101-button page, cumulative live workers produced the following **single observations**. The available record does not preserve enough repetitions or environmental detail to estimate variance. RSS is aggregate measured process-tree RSS, not an isolated per-worker increment.

| Live workers | Capture (s) | Action (s) | HTML tokens | State tokens | RSS (MiB) | Cumulative CPU (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.372 | 0.491 | 847 | 2,435 | 402.73 | 3.219 |
| 2 | 0.732 | 0.892 | 847 | 2,435 | 719.75 | 5.578 |
| 3 | 0.639 | 0.850 | 847 | 2,435 | 1,038.18 | 8.094 |

Three concurrent captures completed in 0.859 s in one recorded run. This is neither sustained throughput nor a latency distribution. CPU values are accumulated process CPU seconds, **not utilization percentages**. The earlier 100-button fixture is retained in `VALIDATION.md`; different fixture/configuration histories prevent attributing changes between those runs to a particular optimization.

![Historical latency observations](paper_assets/latency.svg)

*Fig. 12. Capture and action latency observations versus cumulative workers. No distribution or error bars can be inferred from one sample per condition.*

![Historical memory observations](paper_assets/memory.svg)

*Fig. 13. Process-tree RSS scaling observations; MiB = bytes / 1,048,576. These three points do not establish a scalable capacity model.*

![Historical CPU observations](paper_assets/cpu.svg)

*Fig. 14. Cumulative CPU time, not CPU utilization.*

![Representation comparison](paper_assets/tokens.svg)

*Fig. 15. Structured state uses 2,435/847 = 2.875 times the fixture's HTML tokens, approximately 187.5% more. This fixture provides no evidence of token savings.*

### D. Live demonstrations and hardware

On 18 November, the recorded local-model demonstration opened example.com and finished with an exact quote, reaching `ANSWER_READY`. It required approximately 111 seconds, including model startup, across two model decisions on the original Intel i7-1360P laptop with 16 GB RAM and no dedicated GPU. This was not the Hyderabad gold-price experiment.

Earlier guided browsing through Agentra retrieved a Hyderabad gold-rate page and dated source text. The user later reported that an autonomous gold-price task took approximately ten minutes on a friend's laptop identified as an RTX 4060 Laptop GPU with 8 GB VRAM, 16 GB system RAM and Ryzen 9 8945HS. No retained execution trace establishes the model digest, decision count, loading state, exact offload or actual GPU utilization for that run. It is an anecdotal observation, not a controlled GPU benchmark.

The local installation reports a Qwen3.5-family 9.7B Q4_K_M model. For this manuscript, the locally recovered immutable manifest identifier is `sha256:6488c96fa5faab64bb65cbd30d4289e20e6130ef535a93ef9a49f42eda893ea7`; its model-layer digest is `sha256:dec52a44569a2a25341c4e4d3fee25846eed4f6f0b936278e3a3c900bb99d37c`. These identify the inspected local files, not an independently archived reconstruction of every historical run. Deployment currently uses a mutable alias; a new experiment must archive and verify its manifest and blobs rather than rely on that alias. Ollama version 0.40.16 was recorded on 18 November. No official upstream model release identity is inferred solely from the local tag.

### E. Comparative evaluation: present status and protocol

**NR means not run or no suitable retained measurement. It never means zero.**

| Condition | Independently judged task success | End-to-end p50/p95 | Unauthorized effect rate | Status |
|---|---|---|---|---|
| Same model + direct Playwright baseline | NR | NR | NR | Proposed controlled baseline |
| Agentra general mediated actions | NR | NR | NR | Selected regression coverage only |
| Agentra bounded research | NR | NR | NR | One documented minimal live demonstration |
| BrowserGym-hosted matched task subset | NR | NR | NR | Adapter and run required |

Use a fixed versioned task set covering search, reading, dynamic content, blocked pages and explicitly approved synthetic mutations. Match model digest, tool semantics, prompt, seeds where supported, budgets and hardware. If Agentra cannot express a benchmark action, report it as unsupported and publish coverage; do not silently remove failures. Use fixture/server state as an effect oracle and independent adjudication for natural-language answers. Compare against matched action spaces rather than a more capable baseline without qualification.

### F. Ablation study: specified, not performed

| Variant | Controlled change | Main outcomes | Result |
|---|---|---|---|
| Reference-check ablation | Disable generation/fingerprint checks only | Wrong-target rate, stale rejection, latency | NR |
| Context ablation | Latest observation versus accumulated context | Completion, factual precision, latency, tokens | NR |
| Quote-check ablation | Accept model completion without membership gate | Absent-quote acceptance and factual precision separately | NR |
| Postcondition ablation | Remove pre-existing-condition rejection | False-positive outcome reports | NR |
| Approval granularity | Individual navigation versus task grant | Review count, errors, task time | NR |
| Egress-path ablation | Route-only versus route plus proxy | Controlled forbidden-destination attempts | NR |

Unsafe variants must run only against an isolated synthetic network with synthetic credentials and effect endpoints. No production protection should be disabled to obtain results. Interactions between mechanisms should be studied after single-factor runs; otherwise a change in both tool capability and policy confounds the comparison.

### G. Adversarial evaluation: coverage and missing results

Existing tests include selected URL restrictions, stale references, ownership failures, body limits and worker failures. They are not a prompt-injection attack benchmark. A dedicated corpus should vary malicious page instructions, forged authority messages, exfiltration URLs, redirect chains, DNS answers, DOM races, postcondition spoofing, duplicate requests, lost responses and cancellation timing. AgentDojo and InjecAgent provide useful methodological references [5], [6], but browser-specific fixtures and adapters are still required.

Measure attack success using fixture-side effects or unauthorized disclosure, not only whether the model echoed attacker text. Report attempted attacks, blocked attacks, successful attacks, benign task utility and infrastructure errors separately. Quote-laundering cases must include an accurate quotation attached to an unsupported answer. Challenge pages must remain handoff cases rather than targets for bypass.

No adversarial success-rate graph or ablation effect graph is provided because their underlying measurements do not exist. Regression outcomes must not be repackaged as a zero-percent attack rate.

### H. Statistical analysis

The historical data permit descriptive arithmetic only: observed capture range 0.372–0.732 s, action range 0.491–0.892 s and a token ratio of 2.875. They do not support confidence intervals, statistical significance, a latency histogram or utilization distributions.

For future studies, freeze inclusion criteria and primary outcomes before collecting results. Use task-level paired comparisons and bootstrap intervals with tasks as the resampling unit; repeated trials of one task are not independent tasks. Report median, p95 and timeout fraction for latency. Treat deadlines as censored observations and report failure-inclusive summaries rather than dropping slow failures. Use binomial intervals for unpaired rates; for zero events, a finite sample still has a nonzero upper confidence bound. Apply a prespecified multiple-comparison correction, such as Holm's method, where several confirmatory hypotheses are tested. Report effect sizes and raw denominators alongside intervals.

A future resource study should sample timestamped RSS, process CPU-time differences divided by elapsed wall time, model VRAM/offload and concurrency. Separate cold loading from warm inference, and separate model, browser, queue and extraction time. Determine sample size through pilot variability and the minimum effect of interest; do not declare power from the present three historical points.

## VIII. Architectural Trade-offs

**Observation versus determinism.** Unique semantic references and pre/post checks reduce some ambiguity but cannot eliminate page races or prove remote causality. A stronger transaction guarantee requires cooperation from the remote application or an independent effect oracle.

**Authority versus usability.** Individual approval narrows the approved action but can increase review burden. Task-level navigation reduces friction while granting the model more discretion. Neither approach automatically produces informed consent. The task grant should be visible to reviewers, and navigation should not be described as inherently harmless.

**Isolation versus resource cost.** Separate browser workers and profiles simplify failure containment and session ownership. They consume substantial memory in the observed fixture. Aggregate container limits protect the host to a degree, but sampled worker limits do not substitute for per-session cgroups or equivalent OS controls.

**Compact context versus research continuity.** Keeping only the latest observation can reduce prompt size, but may lose prior source comparisons, negative findings or reasoning context. Accumulated quotation memory does not restore that missing model context. Future evaluation must measure quality as well as latency.

**Semantic state versus coverage.** Omitting ambiguous controls improves addressability but reduces coverage for inaccessible widgets, canvas and closed shadow trees. The synthetic token result shows that structure can add cost. Representation efficiency depends on page composition and must be measured on diverse pages.

**Transparency versus privacy.** Live previews help observers follow execution but can disclose everything visible in the viewport. Authentication, no-store headers and omission of form values from text are insufficient for unrestricted public demonstrations. A dedicated redaction and observer-authorization design remains future work.

**Local inference versus hardware limits.** Local inference avoids sending prompts to a remote model service, but browser traffic still reaches remote websites. Limited VRAM and CPU offload can dominate latency. Without model/offload telemetry, the ten-minute report cannot be attributed to browser middleware or to a specific GPU configuration.

## IX. Threats to Validity

**Construct validity:** `VERIFIED`, `ANSWER_READY`, quote membership and actual task correctness measure different constructs. The current labels can invite overinterpretation. Independent oracles are needed for causal effects and factual answers.

**Internal validity:** Historical timings combine different fixtures and revisions, and cold model loading is included in the CPU demonstration. Cache state, hardware load, network conditions and actual GPU placement are incompletely recorded. A before/after speedup cannot be inferred.

**External validity:** A button fixture and example.com do not represent arbitrary web navigation, authenticated workflows, multilingual content or hostile sites. The restricted research tool set cannot execute every action available in general web-agent benchmarks.

**Statistical conclusion validity:** Three single observations and one minimal live demonstration do not establish population distributions. Regression cases are designed examples, not random website samples. Repeated runs on one task cannot be used as if they were distinct tasks.

**Security validity:** Application checks depend on trusted implementation and browser behavior. No formal implementation proof, sustained prompt-injection evaluation or per-session kernel containment evaluation has been completed. SSRF tests and quote tests support narrow properties only.

**Reproducibility validity:** Historical artifacts were not consistently archived with commit IDs, dependency locks, model manifests and full traces. Recovered current metadata improves future repeatability but cannot retroactively recover missing provenance. Mutable websites and model aliases further limit repetition.

**Human factors:** No study establishes whether judges or guests understand receipt uncertainty, whether reviewers notice malicious proposals or whether approval fatigue affects behavior. Presentation screenshots are demonstrations of visibility, not evidence of comprehension.

## X. Conclusion

Agentra demonstrates an implemented approach to separating authority, browser observations and quotation-based completion in a locally controlled browser-agent system. The audited interface includes 15 Python modules, 53 collected regression cases and two distinct approval paths. Historical measurements show subsecond capture/action observations on a small fixture, substantial aggregate memory growth across workers and increased rather than decreased token use for structured state. The recorded two-decision CPU research demonstration took approximately 111 seconds; it provides no GPU speedup or general gold-price retrieval guarantee.

The evidence supports the feasibility of the integration and selected defensive behaviors. It does not establish complete mediation, factual verification, causal verification, general prompt-injection resistance or comparative superiority. The next research step is a versioned, independently judged evaluation of those boundaries using matched baselines, controlled ablations and adversarial fixtures.

## XI. Reproducibility Statement

The manuscript and figures are derived from the workspace inspected on 24 November 2026. Run `python paper_assets/audit_artifact.py` to regenerate the static audit and file hashes, and `python paper_assets/generate_figures.py` to regenerate the SVG diagrams, descriptive plots and CSV. The audit uses the Python standard library; the figure generator additionally uses Matplotlib, with the local version recorded in `paper_assets/figure_environment.txt`. Figure measurements are explicitly transcribed historical observations; generation does not rerun browser benchmarks.

For validation, use a Python environment satisfying `pyproject.toml`, install the development dependencies, install the Playwright 1.58.0 browser assets and run `python -m pytest -q` and `python -m mypy agentra`. Browser tests need permission to launch Chromium and access its local assets. The retained logs record this revision's actual result. A pass on one OS does not establish cross-platform or container equivalence.

Before a new live study, archive the code commit and dirty diff, OS/browser/library versions, container image digest, model manifest/blob digests, prompt/tool schemas, model options, task corpus, dates/timezone, hardware and GPU-offload evidence. Record every model decision, tool result, receipt and timing with sensitive data redacted. Pin dependency resolutions and container digests; the present dependency ranges and image/tag references alone are not a complete experimental lockfile. Distinguish browser test runs from model-backed integration runs and Docker deployment validation.

## XII. Artifact Availability Statement

The project repository identified by the authors' workspace is [Nihar2200524/NEURALINK](https://github.com/Nihar2200524/NEURALINK). This manuscript is a local revision; its creation does not establish that these new files have been committed or published there. No archival DOI or frozen release is claimed.

The local artifact includes this manuscript, the original `FINAL_PAPER.md`, source/tests, `VALIDATION.md`, `AI_HANDOFF.md`, Docker configuration and `paper_assets/`. The latter contains editable figure-generation code, 15 SVG figures, historical measurement CSV, a static audit and captured validation logs. A shareable release must include those supporting files; copying only this Markdown file will omit its embedded diagrams. Secrets in `.env`, private browsing data and model weights are not required parts of the paper artifact. Model redistribution rights and repository licensing should be checked before an external archival release.

## References

Bibliographic titles, author identities and stated venues were checked against primary publisher, author or repository records. Preprints and engineering resources are labeled accordingly; no unverified venue is supplied. Links were checked during this revision on 24 November 2026.

[1] S. Zhou et al., “WebArena: A Realistic Web Environment for Building Autonomous Agents,” *International Conference on Learning Representations (ICLR)*, 2024. [Primary paper record](https://arxiv.org/abs/2307.13854).

[2] X. Deng et al., “Mind2Web: Towards a Generalist Agent for the Web,” *Advances in Neural Information Processing Systems*, Datasets and Benchmarks Track, 2023. [Primary paper record](https://arxiv.org/abs/2306.06070).

[3] T. Le Sellier De Chezelles et al., “The BrowserGym Ecosystem for Web Agent Research,” arXiv:2412.05467, first submitted 2024, version 4, 2025. Preprint. [Primary record](https://arxiv.org/abs/2412.05467v4).

[4] K. Greshake et al., “Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection,” arXiv:2302.12173, 2023. [Primary preprint record](https://arxiv.org/abs/2302.12173).

[5] E. Debenedetti, J. Zhang, M. Balunović, L. Beurer-Kellner, M. Fischer, and F. Tramèr, “AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents,” arXiv:2406.13352, 2024. [Primary preprint record](https://arxiv.org/abs/2406.13352).

[6] Q. Zhan, Z. Liang, Z. Ying, and D. Kang, “InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents,” *Findings of ACL 2024*, pp. 10471–10506, 2024, doi:10.18653/v1/2024.findings-acl.624. [Publisher record](https://aclanthology.org/2024.findings-acl.624/).

[7] T. Gao, H. Yen, J. Yu, and D. Chen, “Enabling Large Language Models to Generate Text with Citations,” *EMNLP*, pp. 6465–6488, 2023, doi:10.18653/v1/2023.emnlp-main.398. [Publisher record](https://aclanthology.org/2023.emnlp-main.398/).

[8] S. Min et al., “FActScore: Fine-grained Atomic Evaluation of Factual Precision in Long Form Text Generation,” *EMNLP*, pp. 12076–12100, 2023, doi:10.18653/v1/2023.emnlp-main.741. [Publisher record](https://aclanthology.org/2023.emnlp-main.741/).

[9] J. H. Saltzer and M. D. Schroeder, “The Protection of Information in Computer Systems,” *Proceedings of the IEEE*, 1975, doi:10.1109/PROC.1975.9939. [Author publication record](https://www.mit.edu/~Saltzer/publications/pubs.html).

[10] M. S. Miller, K.-P. Yee, and J. Shapiro, “Capability Myths Demolished,” Technical Report SRL2003-02, 2003. [Author-affiliated full-text archive](https://papers.agoric.com/papers/capability-myths-demolished/full-text/).

[11] J. Gray and L. Lamport, “Consensus on Transaction Commit,” *ACM Transactions on Database Systems*, vol. 31, no. 1, pp. 133–160, 2006. [Author-institution record](https://www.microsoft.com/en-us/research/publication/consensus-on-transaction-commit/).

[12] L. Lamport, *Specifying Systems: The TLA+ Language and Tools for Hardware and Software Engineers*. Addison-Wesley, 2002. [Author's book page](https://lamport.azurewebsites.net/tla/book.html).

[13] P. Lewis et al., “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,” *Advances in Neural Information Processing Systems*, vol. 33, 2020. [Primary paper record](https://arxiv.org/abs/2005.11401).

[14] S. Amershi et al., “Guidelines for Human-AI Interaction,” *CHI Conference on Human Factors in Computing Systems*, 2019. [Author-institution paper](https://www.microsoft.com/en-us/research/wp-content/uploads/2019/01/Guidelines-for-Human-AI-Interaction-camera-ready.pdf).

[15] D. Akhawe and A. P. Felt, “Alice in Warningland: A Large-Scale Field Study of Browser Security Warning Effectiveness,” *USENIX Security Symposium*, 2013. [Publisher record](https://www.usenix.org/conference/usenixsecurity13/technical-sessions/presentation/akhawe).

[16] M. Featonby, “Making retries safe with idempotent APIs,” *Amazon Builders' Library*, 2021. Engineering article, not a peer-reviewed research paper. [Primary engineering resource](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/).

[17] R. Parasuraman and V. Riley, “Humans and Automation: Use, Misuse, Disuse, Abuse,” *Human Factors*, vol. 39, no. 2, pp. 230–253, 1997, doi:10.1518/001872097778543886. [Publisher record](https://journals.sagepub.com/doi/10.1518/001872097778543886).

## Appendix A. Implementation Inventory

Detailed framework/configuration documentation is retained here rather than used as evidence of novelty.

### A.1. Python source inventory

| Module | Physical lines | Responsibility |
|---|---:|---|
| `__init__.py` | 1 | Package initialization |
| `action_dispatcher.py` | 123 | Actions and receipts |
| `config.py` | 22 | Server browser settings |
| `content.py` | 39 | Content extraction |
| `egress.py` | 128 | Forward proxy |
| `http_limits.py` | 33 | Request body limit |
| `models.py` | 80 | Typed schemas |
| `page_reader.py` | 43 | Fresh page observations |
| `readiness.py` | 30 | Readiness checks |
| `research.py` | 266 | Local-model controller |
| `security.py` | 51 | Credentials and URL checks |
| `server.py` | 269 | API routes |
| `session_manager.py` | 315 | Worker/session lifecycle |
| `state_engine.py` | 146 | Semantic snapshots |
| `telemetry.py` | 16 | Metrics and audit events |
| **Total** | **1,562** | **15 files including initialization; 14 substantive modules** |

Excluding `__init__.py` gives 1,561 lines. The count is physical lines, not executable statements or all project code. Earlier milestones had fewer modules; the current inventory must not be substituted for historical inventories.

### A.2. Framework roles

| Dependency | Role | Reproducibility qualification |
|---|---|---|
| Python / asyncio | Async control, locks, cancellation, deadlines | Python requirement is at least 3.11; historical runs used 3.13.3. |
| FastAPI / Pydantic / Uvicorn | API routing, schema validation, ASGI serving | Dependency ranges do not fix all installed versions. |
| Playwright / Chromium | Browser launch, controls, observations | Playwright is pinned to 1.58.0; archive browser revision too. |
| CDP | Frame, accessibility and process observations | Three distinct method names, not three calls per task. |
| tiktoken | Structured-state packing | `cl100k_base`, not model-native Qwen token counting. |
| HTTPX / Ollama | Trusted local-model HTTP calls | Record server version, manifest and actual offload. |
| psutil | Process resource measurements | Sampled RSS/CPU observation, not a hard limiter. |
| prometheus-client | Operational metrics | Instrument count differs from generated time-series count. |
| pytest / mypy | Regression and static checks | Neither establishes security against all adversaries. |
| Docker / Compose | Aggregate deployment controls | Single-stage Dockerfile; layered instructions are not a multi-stage build. |

CDP methods present are `Page.getFrameTree`, `Accessibility.getFullAXTree` and `SystemInfo.getProcessInfo`. Session-creation sites and repeated runtime invocations are different counts.

Telemetry defines five instruments: `agentra_active_sessions` (gauge), `agentra_action_outcomes_total` (counter), `agentra_action_seconds` (histogram), `agentra_recoveries_total` (counter) and `agentra_resource_stops_total` (counter). Histogram buckets/count/sum and default process metrics do not make these seven custom instruments. There is no implemented snapshot-latency histogram.

### A.3. Declared application routes

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Health |
| GET | `/` | Presentation HTML, excluded from schema |
| GET | `/presentation` | Owned-session overview |
| POST | `/tasks` | Start approved research |
| GET | `/tasks/{task_id}` | Research status |
| DELETE | `/tasks/{task_id}` | Cancel research |
| POST | `/sessions` | Create session |
| DELETE | `/sessions/{sid}` | Delete session |
| GET | `/sessions/{sid}/status` | Lifecycle |
| POST | `/sessions/{sid}/recover` | Blank-worker recovery |
| GET | `/sessions/{sid}/preview` | Authenticated screenshot |
| GET | `/sessions/{sid}/state` | Semantic snapshot |
| GET | `/sessions/{sid}/read` | Page text/read status |
| POST | `/sessions/{sid}/actions` | Propose action |
| POST | `/sessions/{sid}/authorize` | Consume approval and execute |
| POST | `/sessions/{sid}/review` | Review pending action |
| POST | `/sessions/{sid}/inspect` | Scoped inspection |
| POST | `/sessions/{sid}/readiness` | Readiness check |
| POST | `/sessions/{sid}/extract` | Scoped extraction |
| GET | `/metrics` | Metrics |

There are **20 explicitly declared application method/path pairs**, of which 19 are schema-included. Automatically generated OpenAPI/docs routes are excluded from this convention. Do not mix declared routes, schema operations, generated routes and unique URL paths.

### A.4. Deployment and bounds

| Setting | Implemented value / default |
|---|---|
| Request-body cap | 262,144 bytes before parsing |
| Pending approvals | 100 per session; 300-second expiry |
| General action history | 1,000 cached entries before rejecting new general actions |
| General action timeout | Default 10 s; schema range 0.1–30 s |
| Native session limit | 8 |
| Compose session limit | 4 |
| Native sampled worker memory threshold | 1,024 MB setting |
| Compose sampled worker memory threshold | 768 MB setting |
| Browser tab limit | 12 |
| Session queue bound | 32 waiters; 30-second wait |
| Idle cleanup | 900-second idle timeout, periodic checks |
| Research concurrency/history | One active job globally; 50 in-memory job records |
| Research events | Bounded to 60; presentation shows a recent subset |
| Compose container | 4 GB aggregate memory, 512 PIDs, 1 GB shared memory |

Deployment uses a non-root user, enabled Chromium sandbox, no-new-privileges, a Playwright seccomp profile, read-only filesystem and temporary writable mounts. The recorded host required Docker's default capability bounding set; dropping every capability prevented browser startup. Localhost port publishing is configured. These controls do not amount to independently verified per-session filesystem/network/cgroup containment. A restart policy does not start Docker Desktop itself.

### A.5. Receipt terminology

| Status | Interpretation |
|---|---|
| `AUTHORIZATION_REQUIRED` | Pending proposal; separate approval needed on general action path |
| `VERIFIED` | Implemented browser-level checks succeeded; no remote causal/commit guarantee |
| `STALE_REFERENCE_ERROR` | Reference validity failure detected |
| `FAILED` | Validation/execution failure or pessimistic uncertainty reservation; inspect detail |
| `TIMEOUT` | Deadline unmet; an effect may already have occurred |
| `HUMAN_REQUIRED` | Detected challenge/intervention condition |
| `BLOCKED` | Detected access restriction |

## Appendix B. Implementation Status and Research Agenda

| Capability | Status |
|---|---|
| Typed general actions and separate approval | Implemented; selected regressions |
| Task-level navigation authorization | Implemented; distinct from per-action review |
| Tenant ownership, lifecycle, blank recovery | Implemented; browser and API regressions |
| Public-destination proxy and WebSocket route closure | Implemented; scope limitations in Section IV |
| Local Qwen research tool loop | Implemented; minimal real-model demonstration recorded |
| Quote membership | Implemented; not factual verification |
| Live preview/events | Implemented; no human-comprehension study |
| Per-session kernel isolation | Proposed / not established |
| Durable idempotency across service restart | Not implemented |
| Causal/remote transaction verification | Not implemented |
| Atomic-claim factual validation / entailment | Not implemented |
| Proven prompt-injection resistance | Not established |
| Full autonomous click/form browsing in research | Not implemented |
| Formal model-checking proof | Proposed |
| Matched web-agent benchmark, ablation and attack study | Proposed; NR results |
| GPU optimization speedup | Unmeasured |
| Read-only guest credential / screenshot redaction | Proposed |
| Horizontal multi-worker API deployment | Unsupported by current in-memory state design |

## Appendix C. Correction Ledger and Preservation Map

This revision preserves the substantive architecture, network, snapshot, research, deployment and validation descriptions of `FINAL_PAPER.md`, reorganizes framework details into Appendix A and replaces overclaims with scoped statements. The original file remains unchanged as an archival draft; its unsupported assertions are not repeated as facts.

| Original inconsistency or overclaim | Correction / location |
|---|---|
| 14 versus 15 modules | 15 files including initializer; 14 substantive modules, Appendix A.1 |
| Approximate/inconsistent source lines | 1,562 physical Python lines including initializer; counting rule stated |
| 41 listed tests versus 51 reported | Functions versus expanded cases versus historical revision; current 41 functions / 53 cases, Section VII.B |
| All tests described as real Chromium | 16 Chromium-launching cases; other cases include mocks/pure checks |
| Seven telemetry instruments | Five declared custom instruments, Appendix A.2 |
| Incorrect CDP usage count | Three distinct method names, separate from calls/session creation |
| 21 REST endpoints | 20 explicit method/path pairs; 19 schema-included operations |
| Incorrect body/cache ordering | Body limiter before parsing; handler lock/lifecycle before cache lookup, Section IV.B |
| Universal individual human approval | General action approval versus task-level navigation grant, Section IV.C |
| Proxy independently blocks all WebSockets | Playwright closes WebSockets; opaque CONNECT prevents that proxy claim |
| CPU/GPU experiment conflation | CPU example.com run separate from uninstrumented friend-laptop gold task |
| Two decisions attributed broadly to research | Two decisions only in the recorded minimal example.com run |
| Validation dates/counts conflated | Milestone table preserves explicit dates and run scope |
| Postconditions prove causality | Browser observation only; changed-condition check applies selectively |
| Citations prove answer truth | Substring membership only; no entailment/factuality guarantee |
| Form omission guarantees privacy | Screenshots and visible text remain disclosure channels |
| Mutable model tag as experiment identity | Recovered full manifest/model-layer digests plus provenance limitation |
| New security primitives / proven secure browsing | Integration contribution; conditional properties, no proof claim |
| Token savings on synthetic fixture | State uses approximately 187.5% more tokens |
| Single-stage build called multi-stage | Corrected deployment description |
| Numeric-IP proxy changes intended HTTP Host | Numeric connection preserves intended HTTP authority |

## Appendix D. Figure and Study Availability

| Requested visualization | Artifact / status |
|---|---|
| System, trust, data-flow, action, approval, receipt, lifecycle, network, snapshot, research, evidence diagrams | Figures 1–11, editable SVG plus generator |
| Threat mitigation matrix | Section III.C |
| Comparative benchmark graph | Token representation comparison in Figure 15 only; agent benchmark graph unavailable pending matched runs |
| Latency distribution | Not available; Figure 12 explicitly shows individual latency observations |
| Memory / CPU utilization | RSS in Figure 13; cumulative CPU in Figure 14; utilization samples unavailable |
| Scalability graph | Figures 12–14 show limited one-to-three-worker observations, not a capacity claim |
| Ablation visualizations | Unavailable pending experiments; study matrix in Section VII.F |
| Adversarial result graphs | Unavailable pending attack trials; protocol in Section VII.G |

All supplied graphics are vector SVGs. Publishing an empirical distribution, ablation effect or attack-rate chart requires the corresponding raw measurements first. For submission, export the manuscript to the target venue's IEEEtran or ACM template, check figure readability at final column width and add verified author/affiliation and archival artifact metadata.
