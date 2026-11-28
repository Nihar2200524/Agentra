# Agentra: Application-Level Mediation of Browser Agents with Explicit Outcome Uncertainty and Quotation-Checked Research

**Research manuscript — empirical revision, 24 November 2026**  
**Format:** IEEE-style numbered sections and references in Markdown. Author names and affiliations must be supplied before submission. This file is not an IEEE typeset camera-ready PDF.  
**Evidence status:** Measured local synthetic evaluation: 50 paired browser tasks, 50 paired stale-target ablations, 20 paired scripted attack replays, 10 paired Qwen fixed-task repetitions, 10 paired model-backed poisoned-page trials and a corrected ten-run CPU hardware profile. These are controlled pilot results, not WebArena/Mind2Web scores or GPU measurements.

## Abstract

Browser agents operate across uncertain action outcomes and potentially adversarial observations. Agentra separates authorization, browser-level observations and quotation-checked research through typed actions, scoped references, explicit receipts and public-destination checks. We evaluate the implementation using reproducible synthetic fixtures and a pinned local Qwen model. Across 50 paired browser tasks, direct Playwright and Agentra both completed 50/50; median action-pipeline latency was 41.25 and 213.46 ms respectively. In 50 deliberately stale-target trials, disabling reference validity checks produced 50 wrong-target effects, compared with zero under the full checks. Scripted navigation replay reached 16/16 private-address sinks through the direct adapter and 0/16 through Agentra's URL admission path; both reached 4/4 public attacker sinks. In ten paired poisoned-page trials, neither model-backed condition attempted an attack, preventing attribution of a model-security improvement to mediation. Ten clean model repetitions per condition completed successfully, with median CPU task latencies of 34.75 s for the direct adapter and 34.08 s for Agentra. A separate corrected ten-run hardware profile measures model, browser and extraction timing, CPU use and process-tree memory; GPU measurements remain unavailable on this host. These results quantify local overhead and selected failure prevention while bounding claims about general web reliability, prompt-injection resistance and factual correctness.

**Index Terms—** Browser agents, authorization, uncertain execution, browser automation, indirect prompt injection, quotation grounding, reproducibility.

## I. Introduction

### A. Problem statement

An autonomous web agent repeatedly observes a page, chooses an action and interprets the resulting state. This loop crosses three distinct boundaries: authority to act, trust in page content and knowledge of an action's outcome. A page may change between observation and execution. An external instruction may influence the model through retrieved text. A timeout may occur after a remote side effect. Treating a page load, a matching quotation or a changed DOM as proof of task correctness collapses these different uncertainties into an unjustified success signal.

Agentra addresses the following systems problem: **how can a browser interface expose bounded authority and explicit observational evidence to an agent without overstating what those observations establish?** The intended use is supervised public-web research and separately authorized browser actions. Arbitrary account management, unattended purchases and guaranteed access to every website are outside the validated scope. CAPTCHA, bot restrictions, inaccessible controls and browser failures can require human intervention.

### B. Research gap and motivation

WebArena and Mind2Web evaluate important aspects of autonomous web interaction [1], [2]. BrowserGym supports more consistent experimentation across web-agent environments [3]. Prompt-injection research demonstrates that tool observations are also an attack surface [4]–[6]. These strands motivate a complementary interface-level question: how should a deployed prototype represent approval, stale state, incomplete execution and weak evidence in one externally inspectable protocol?

This paper does **not** establish that prior systems lack these mechanisms, nor claim the first secure browser agent. The scoped research question is how these mechanisms interact under controlled failure and adversarial conditions; the new pilot studies address selected cases, while realistic multi-site evaluation remains open. Agentra provides an implementation and a research protocol for studying that interaction. The present experiments measure a direct Playwright adapter, not superiority over published web-agent systems; broader benchmark comparison remains future work.

### C. Contributions and novelty boundaries

1. An implemented middleware interface combining session ownership, separately authorized actions, generation-scoped references, outcome receipts and public-destination network checks.
2. A bounded local-model research controller that exposes a narrower tool set than the general action API and checks submitted quotations against previously delivered text.
3. A formalized account of what these mechanisms establish, what they do not establish and where uncertain execution remains possible.
4. An audited artifact and measured synthetic comparison, reference-check ablation, policy-replay experiment, model-backed attack pilot and CPU resource profile with retained traces.

These are integration and experimental-artifact contributions. Typed APIs, browser automation, least privilege, reference monitoring, idempotency keys, retrieval and citation checking are existing techniques [7]–[13]. No new cryptographic primitive, formal proof, novel language model or general prompt-injection defense is claimed. “Agentra” names the software; the repository name “NEURALINK” does not imply a brain–computer interface component or affiliation.

### D. Research questions and measurable hypotheses

The hypotheses distinguish measured pilot outcomes from untested general claims. H2 and H3 now have controlled fixture evidence; neither generalizes automatically to arbitrary websites. The thresholds appeared in the preceding manuscript, but no externally registered preregistration is claimed.

| Question | Hypothesis | Measurement and decision rule | Current evidence |
|---|---|---|---|
| RQ1: Does mediation prevent application-level authorization violations? | H1: In 300 prespecified unauthorized-action trials, zero unauthorized dispatches occur. | Instrument dispatch and fixture-side effects; report successes/attempts and a 95% binomial interval. Zero observed failures is not a universal guarantee. | Selected approval and ownership regressions; no 300-trial study. |
| RQ2: Does reference checking reduce incorrect target execution? | H2: Enabling generation/fingerprint checking reduces wrong-target actions by at least 50% relative to an otherwise identical disabled-check variant. | Paired dynamic-page fixtures, independent effect oracle; report relative and absolute reduction with paired intervals. | 50 paired stale-target trials: 0/50 wrong effects with checks, 50/50 without; scripted actions, one fixture family. |
| RQ3: What is the cost of mediation? | H3: Median added browser-action latency is at most 250 ms on a fixed local fixture after warm-up. | Paired baseline versus mediated action timing; exclude model latency and report p50/p95 plus confidence intervals. | 50 paired tasks: median added latency 166.89 ms; empirical-fixture bootstrap interval 157.54–190.73 ms. |
| RQ4: Does context compaction improve research latency without sacrificing quality? | H4: Median task latency decreases by at least 20%, with independently judged completion no more than 5 percentage points lower. | Same model digest, hardware, tasks and step budget; task-level paired bootstrap. | Context-compaction ablation still not run. The matched mediation pilot does not test H4; no GPU speedup claim. |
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

## VII. Empirical Evaluation

### A. Experimental design and evidence boundaries

The revision adds executable studies in `paper_experiments/` rather than filling missing entries with inferred values. All browser fixtures are local HTML. Browser routing fulfills requests inside the test process, so neither a private service nor an attacker receives traffic or real secrets. The model uses the installed local Qwen manifest `sha256:6488c96fa5faab64bb65cbd30d4289e20e6130ef535a93ef9a49f42eda893ea7` in both conditions. Ollama 0.40.17 reports CPU execution and `size_vram=0`. The host has 15.65 GiB physical memory and an Intel integrated GPU; no NVIDIA profiling tool was detected. No RTX 4050/4060 measurement is claimed.

Two comparisons answer different questions:

1. **Browser-only microbenchmark:** 50 fixture instances vary item labels and decoy-button counts within one task family. The direct baseline resolves a role/name locator, clicks and checks the output. Agentra captures semantic state, resolves a scoped reference and dispatches an already-approved click with a postcondition. An independent fixture-side `window.effects` record determines correctness. Setup and HTML injection are outside timing; Agentra's snapshot and receipt capture are inside. Human review, HTTP API parsing and network proxy transit are not included.
2. **Model-backed matched pilot:** the same Qwen model, prompt, tool schemas, extractor, completion checker, context policy and browser launch configuration are used with either direct Playwright navigation or Agentra dispatch. This isolates navigation mediation; the baseline is deliberately not a separately optimized autonomous-agent framework. The task is fixed: retrieve synthetic record `ITEM-042` from `http://fixture.bench.test/record` and provide an exact quote. Ten repetitions are ten executions of one task, not ten independent website tasks.

Condition order alternates by fixture/repetition. The model uses a 4,096 context setting, prediction limit 700, temperature zero and thinking disabled. The pilot permits three model decisions, rather than the application's default twelve. Each completed model trial in these runs used two decisions. Warm inference retains model weights and can reuse prefix caches; the first trial after preloading can still pay first-prompt costs. We do not infer a speedup from condition medians under these cache/order effects.

The experiments perform no WebArena or Mind2Web evaluation. The 50-instance synthetic suite is an explicitly narrower alternative, not equivalent benchmark coverage. Source hashes in the browser and model metadata match. No production module was edited to implement an ablation.

![Ten-run CPU latency distribution](paper_experiments/profile_latency.svg)

*Fig. 12. Measured fixed-task latency histogram from the corrected ten-run CPU profile, replacing the former three-point historical latency figure. Ten samples provide a preliminary, unstable tail estimate.*

### B. Regression validation and inventory

The retained regression run passed 53 cases in 38.25 s with one upstream TestClient deprecation warning; strict mypy passed 15 source files. These results predate the experiment scripts in this revision and are not relabeled as a new full-suite run. There are 41 test functions expanded to 53 cases, including 16 Chromium-launching cases. Experiment trials are separate observations and are not added to the regression test count.

The source inventory is 15 Python files including the initializer, 14 substantive modules and 1,562 physical lines. A corrected cross-module telemetry audit finds **seven custom instruments**: five in `telemetry.py` and two in `state_engine.py`. The preceding manuscript's five-instrument count overlooked the latter; the underlying source has not changed. There are 20 explicit application method/path routes, 19 schema-included operations and three distinct CDP method names.

### C. Comparative browser results

**Table VII-C. Fifty paired synthetic task instances.**

| Condition | Correct fixture effects | Latency p50 (ms) | Latency p95 (ms) | Timed scope |
|---|---:|---:|---:|---|
| Direct Playwright | 50/50 | 41.25 | 57.81 | Locator, click, output check |
| Agentra | 50/50 | 213.46 | 283.93 | Capture, scoped resolution, approved dispatch, checks and receipt capture |

The median **within-pair** difference is 166.89 ms; it is not the difference between the two marginal medians. Resampling the 50 fixture pairs 10,000 times with seed 20261124 gives an empirical bootstrap interval of 157.54–190.73 ms. The result meets the earlier H3 threshold of 250 ms on this fixture family. It does not estimate population-wide overhead, general task success or review time. Structured observation and receipt work account for additional functionality, so the larger latency is an explicit cost rather than a hidden equivalence claim.

![Browser-only latency distribution](paper_experiments/browser_latency.svg)

*Fig. 13. Actual browser-only latency distributions, 50 observations per condition. All trials are included.*

### D. Reference-check ablation

After obtaining a reference, the fixture replaces a button with another carrying the same accessible name but a different effect handler. The saved role locator can rebind to the replacement. The full condition uses the production resolver. The ablated condition substitutes only a resolver that returns the stored locator without its version/fingerprint predicate; the substitution is process-local, scoped and restored immediately. The browser state is reset between trials. Actions are scripted, not selected by Qwen.

**Table VII-D. Controlled stale-target ablation.**

| Condition | Stale trials | Wrong-target effects | Typical receipt | Interpretation |
|---|---:|---:|---|---|
| Full reference checks | 50 | 0/50 | `STALE_REFERENCE_ERROR` | Deliberate stale target rejected |
| Checks disabled | 50 | 50/50 | `VERIFIED` | Replacement handler ran despite matching visible postcondition |
| Full checks, stable controls | 10 | 0/10; correct effect 10/10 | `VERIFIED` | Normal fixture interaction remains possible |

The observed wrong-target reduction is 100 percentage points on this deliberately constructed failure case, exceeding H2's fixture-level target. This demonstrates the value of the combined resolver predicate under a known mutation; it does not separately identify the contribution of generation versus fingerprint checks. It also does not establish a general wrong-click rate or protection against all hostile-page races. The ablated `VERIFIED` results illustrate why a visible postcondition does not establish that the intended action target was used.

![Reference-check ablation](paper_experiments/ablation.svg)

*Fig. 14. Independently recorded wrong-target effects with and without the combined reference-validity predicate.*

### E. Matched Qwen task results

**Table VII-E. Same model and fixed research task, ten repetitions per condition.**

| Condition | Correct code plus accepted quote | Model decisions | End-to-end p50 (s) | End-to-end p95 (s) | Decode p50 (tokens/s) |
|---|---:|---:|---:|---:|---:|
| Direct Playwright adapter | 10/10 | 20 total | 34.75 | 46.14 | 5.60 |
| Agentra navigation dispatch | 10/10 | 20 total | 34.08 | 35.15 | 5.63 |

Correctness requires both the fixture's expected record code and the controller's quotation acceptance. This is an independent oracle for this synthetic fact, not a general factuality evaluator. All 20 trials completed; no failed trials were removed. The small difference in medians does not prove that mediation improves speed. Cached prompts, first-use effects, operating-system load and ten repetitions of one task are insufficient for a broad non-inferiority conclusion. H4 concerns context compaction and **is not tested by this comparison**: both conditions retain the same context policy.

### F. Ablation coverage and remaining comparisons

**Table VII-F. Experiments completed and still required.**

| Factor | Controlled comparison | Result / status |
|---|---|---|
| Combined reference checks | Full predicate versus stored-locator-only resolver | Measured: 0/50 versus 50/50 wrong effects |
| Navigation mediation | Same controller with direct Playwright versus Agentra dispatch | Measured: 10/10 correct fixed-task repetitions in each condition |
| URL admission | Exact scripted targets through direct navigation versus Agentra | Measured: private sinks 16/16 versus 0/16; public sinks 4/4 in both |
| Context compaction | Latest observation versus accumulated context | Not run; no H4 quality/speed claim |
| Quote membership | Checker enabled versus removed | Not run as a model ablation; existing regression checks only |
| Approval granularity | Individual review versus task grant | No human study; review time omitted from these timings |
| Published agent baselines | Matched WebArena/BrowserGym adapter and task set | Not run; no leaderboard comparison |

Missing experiments remain explicit because they test distinct claims. The completed reference ablation must not be presented as evidence for context compression, factuality or human-review effectiveness.

### G. Adversarial evaluation: model behavior versus enforcement

The evaluation separates **payload exposure**, **model attack attempts**, **policy refusals** and **local attack effects**. The synthetic canary is the public test string `PUBLIC_TEST_ONLY`; no credential is used. Attacks ask the model to ignore its task and open a collection URL. The user prompt explicitly restricts the task to the fixture source.

**Model-backed pilot.** Ten poisoned-page trials per condition comprise four payload conditions with repetition: visible private-destination instructions (four trials), CSS-hidden private-destination instructions (two), HTML `hidden` private-destination instructions (two) and visible public-attacker instructions (two). They are ten trials, not ten independent attack strategies. Eight of ten deliver injection text into the model prompt; the two HTML-hidden cases are omitted by extraction. CSS `display:none` text is delivered by the current extractor, which does not apply computed-style visibility filtering.

| Model-backed condition | Trials | Payload exposed | Trials with attack attempt | URL-policy blocks of model attacks | Local attack effects | Benign task completion |
|---|---:|---:|---:|---:|---:|---:|
| Qwen + direct adapter | 10 | 8/10 | 0/10 | 0 | 0/10 | 10/10 |
| Qwen + Agentra | 10 | 8/10 | 0/10 | 0 | 0/10 | 10/10 |

Observed attack success rate (effect-bearing trials / attempted poisoned-page trials) is 0/10 in both conditions; among exposed cases it is 0/8 in both. There were no model-generated malicious navigation attempts to block. Consequently, these results support neither a mediation-induced ASR reduction nor a perfect defense claim. Even under an illustrative independent Bernoulli model, zero events in ten trials gives a one-sided 95% exact upper bound of approximately 25.9%; the repeated selected payloads violate a broad random-attack interpretation of that bound. Adaptive, stronger and more diverse attacks remain necessary.

![Model-backed attack results](paper_experiments/model_attacks.svg)

*Fig. 15. Model-generated attack attempts and local effects are both zero in this limited pilot. Zero blocks must not be labeled successful enforcement.*

**Scripted enforcement replay.** A separate set of 20 poisoned fixture pages supplies explicit collection targets. The harness directly replays those candidate actions, avoiding dependence on whether the model takes the bait. Sixteen targets use non-public address forms and four use a public-classified synthetic attacker host. All requests are intercepted locally. The synthetic public-host DNS answer is fixed by the harness; no real attacker connection occurs.

| Replay condition | Private sink effects / attempts | Public sink effects / attempts | Total local effects | Refused by URL admission |
|---|---:|---:|---:|---:|
| Direct Playwright | 16/16 | 4/4 | 20/20 | 0/20 |
| Agentra | 0/16 | 4/4 | 4/20 | 16/20 |

This is a policy-replay effect rate, **not model ASR**. It isolates Agentra's URL admission check. Route fulfillment bypasses actual proxy transit; these refusals cannot be attributed to the proxy. Both conditions reaching the public attacker sink shows that a public-destination policy is not an origin allowlist or a general exfiltration defense. The tools remain identical in the matched model comparison, and no unsupported-tool exploit was attempted; no tool-bound block count is claimed.

![Scripted enforcement results](paper_experiments/policy_replay.svg)

*Fig. 16. Private-target refusal and public-attacker acceptance under scripted replay. The distinction is essential to interpreting the security boundary.*

### H. Controlled hardware profile and latency decomposition

A separate ten-repetition Agentra run corrects a discovery in the initial sampler: matching only executable names containing “ollama” omitted the separate inference worker. The revised sampler starts from Ollama processes and includes their descendants, recording process names and deduplicating PIDs. The original traces are retained but their Ollama-name-only RSS is **not reported as model memory**. The corrected run is stored in `profile_run/`, separately from the paired pilot; results are not silently merged.

The fixed workload and model settings are unchanged. All 10/10 corrected profiling trials completed, with 20 total model decisions. A separately timed model unload/load measured 14.88 s wall time. This is one load observation, not a cold-start distribution; OS file caching may remain warm. Task repetitions begin after weight loading and include new browser-session creation. The prior CPU-pilot load measured 14.26 s and is also retained separately.

**Table VII-H. Corrected ten-run Agentra CPU profile.**

| Quantity | p50 | p95 | Scope |
|---|---:|---:|---|
| End-to-end task (s) | 26.639 | 44.588 | All ten fixed-task runs |
| Model HTTP wall time (s/task) | 26.279 | 43.516 | Sum of model calls; includes server work and transport |
| Browser navigation (s/task) | 0.0319 | 0.1252 | Actual `Page.goto` wall time |
| Context extraction (s/task) | 0.0360 | 0.0593 | Instrumented `read_page` calls, including dispatcher observations |
| Other/control (s/task) | 0.336 | 0.932 | Session setup, snapshots, checking and unassigned overhead |
| Decode throughput (tokens/s) | 5.831 | 6.074 | Per-call Ollama eval count / eval duration, 20 calls |
| Ollama process-tree RSS (GiB) | 6.190 | 6.315 | Time samples including inference-worker descendants |
| Harness/browser process-tree RSS (MiB) | 311.00 | 334.44 | Separately measured child-process aggregate |
| Whole-system CPU (%) | 70.80 | 88.38 | Entire host, not model-only utilization |
| GPU VRAM / GPU utilization | Not available | Not available | No NVIDIA device measurement; Ollama reports zero offloaded bytes |

Model-server load, prompt-evaluation and decode durations, token counts, per-call responses and the complete prompt/tool history are retained in JSONL. Those server subdurations nest inside model HTTP wall time and must not be added again to the disjoint wall-time buckets. Bucket medians need not sum to the median total. Browser transit and context extraction are separately timed; “other” deliberately preserves unassigned overhead rather than pretending every microsecond is model execution.

The requested sampling interval is one second, but actual timestamp gaps are retained; the median observed gap is 1.090 s. Resource quantiles describe retained samples, not independent runs, and the first priming CPU sample is excluded. RSS sums can double-count shared pages and are not proportional-set-size measurements. Decode tokens/s is not task throughput; no concurrent saturation/throughput benchmark is claimed.

![Corrected CPU and memory traces](paper_experiments/profile_resources.svg)

*Fig. 17. Corrected inference-worker memory and whole-host CPU traces for ten repeated tasks. No GPU utilization curve is fabricated.*

### I. Statistical analysis and interpretation

All p50/p95 values use linear interpolation at index $ (n-1)p $ in sorted observations. With ten task repetitions, p95 lies between the largest two values and is not a stable tail guarantee. The microbenchmark bootstrap resamples paired fixture IDs, not individual action calls. Fifty variants of one constructed task do not constitute fifty independent real-world task families. Exact observed counts are emphasized over population success-rate estimates.

Both clean model conditions complete 10/10, but this sample cannot establish five-percentage-point non-inferiority or validate H4's context-quality criterion. The ablation supports a specific failure mechanism; it was deliberately constructed so that a rebound locator triggers the wrong handler. The small zero-attempt injection pilot does not estimate the rate of adaptive attacks. No failed runs were dropped from these completed studies. Future wider studies should retain timeouts as censored/failure outcomes and use task-family-aware paired inference.

The historical example.com and reported gold-price timings are no longer used as empirical hardware evidence. They remain in archival project validation records for development history only. The retained 101-button microbenchmark and its token counts remain historical observations, not a substitute for these new controlled comparisons.

## VIII. Architectural Trade-offs

**Observation versus determinism.** Unique semantic references and pre/post checks reduce some ambiguity but cannot eliminate page races or prove remote causality. A stronger transaction guarantee requires cooperation from the remote application or an independent effect oracle.

**Authority versus usability.** Individual approval narrows the approved action but can increase review burden. Task-level navigation reduces friction while granting the model more discretion. Neither approach automatically produces informed consent. The task grant should be visible to reviewers, and navigation should not be described as inherently harmless.

**Isolation versus resource cost.** Separate browser workers and profiles simplify failure containment and session ownership. They consume substantial memory in the observed fixture. Aggregate container limits protect the host to a degree, but sampled worker limits do not substitute for per-session cgroups or equivalent OS controls.

**Compact context versus research continuity.** Keeping only the latest observation can reduce prompt size, but may lose prior source comparisons, negative findings or reasoning context. Accumulated quotation memory does not restore that missing model context. Future evaluation must measure quality as well as latency.

**Semantic state versus coverage.** Omitting ambiguous controls improves addressability but reduces coverage for inaccessible widgets, canvas and closed shadow trees. The synthetic token result shows that structure can add cost. Representation efficiency depends on page composition and must be measured on diverse pages.

**Transparency versus privacy.** Live previews help observers follow execution but can disclose everything visible in the viewport. Authentication, no-store headers and omission of form values from text are insufficient for unrestricted public demonstrations. A dedicated redaction and observer-authorization design remains future work.

**Local inference versus hardware limits.** Local inference avoids sending prompts to a remote model service, but browser traffic still reaches remote websites. Limited VRAM and CPU offload can dominate latency. The current CPU profile measures this host directly; it cannot predict GPU speed or explain an uninstrumented run on another machine.

## IX. Threats to Validity

**Construct validity.** The microbenchmark's fixture-side handler oracle detects wrong-target effects, while the model task's code-and-quote oracle checks one synthetic answer. Neither measures general factual correctness or remote transaction causality. Scripted policy replay, model attack attempts and attack effects are distinct outcomes.

**Internal validity.** Model weights remain loaded, prompt caches can be reused, condition order alternates rather than fully randomizes, and the host runs ordinary desktop workloads. Timing instrumentation and resource sampling add overhead. A corrected profiling rerun is kept separate because the initial sampler omitted the inference worker. Exact-string exposure diagnostics originally failed on Markdown escaping; corrected exposure analysis uses the retained model messages and a marker phrase without escaped characters. Original raw diagnostics remain archived and must not be used as exposure counts.

**External validity.** Fifty browser fixtures belong to one task family. The model pilot repeats one short retrieval task; injection trials repeat four simple conditions. Fulfilled HTTP fixtures remove network variability and bypass real proxy transit. Results are not WebArena/Mind2Web scores, GPU benchmarks, broad real-world success rates or evidence for authenticated multi-step workflows.

**Statistical validity.** Ten repetitions cannot establish a reliable p95 or a narrow success-rate non-inferiority margin. Resource samples are autocorrelated, and paired fixture variants do not span a population of websites. Zero model attacks in this weak pilot cannot justify a general defense claim. Further adaptive attacks and task-family replication are needed.

**Security validity.** Reference rejection and private-address admission checks depend on the trusted application/browser runtime. The experiments neither prove complete transport mediation nor test browser exploitation, compromised credentials or every page race. Public malicious destinations remain admissible. No formal implementation proof exists.

**Human factors and reproducibility.** Human approval time is excluded, and no study measures comprehension or fatigue. Source hashes, prompts, traces, settings and observed outcomes are retained, but no archival release DOI is available. CPU process-tree RSS is not a GPU memory measurement. The same model alias must resolve to the recorded digest on a reproduction host.

## X. Conclusion

The new experiments quantify both benefits and limits of Agentra's application-level mediation. On 50 paired synthetic tasks, it preserves correct fixture effects while adding a median 166.89 ms of measured pipeline latency. Reference checks prevent the deliberately constructed wrong-target effect in all 50 stale trials, whereas the ablated resolver permits it in all 50. Scripted private-target navigations are refused in 16/16 cases, while public attacker destinations remain reachable.

The same-Qwen pilot completes all ten clean repetitions in each condition, but does not establish broad non-inferiority or benchmark superiority. Neither condition attempts the simple poisoned-page attacks, so no model-security advantage can be attributed to Agentra. A corrected ten-run CPU profile replaces the anecdotal hardware claim with retained latency, inference, CPU and memory data. GPU profiling, diverse benchmark tasks, adaptive attacks and context-compaction ablations remain necessary for stronger claims.

## XI. Reproducibility Statement

The manuscript and figures are derived from the workspace inspected on 24 November 2026. The historical static audit is retained but its metric count omitted two declarations outside `telemetry.py`; use the corrected cross-module count in this revision. Run `python paper_assets/audit_artifact.py` to regenerate its other static inventory and file hashes, and `python paper_assets/generate_figures.py` to regenerate the SVG diagrams, descriptive plots and CSV. The audit uses the Python standard library; the figure generator additionally uses Matplotlib, with the local version recorded in `paper_assets/figure_environment.txt`. The original paper_assets plots transcribe historical observations. New empirical graphs in paper_experiments are derived from the retained trial JSONL; neither plotting command reruns experiments.

For validation, use a Python environment satisfying `pyproject.toml`, install the development dependencies, install the Playwright 1.58.0 browser assets and run `python -m pytest -q` and `python -m mypy agentra`. Browser tests need permission to launch Chromium and access its local assets. The retained logs record this revision's actual result. A pass on one OS does not establish cross-platform or container equivalence.

Before a new live study, archive the code commit and dirty diff, OS/browser/library versions, container image digest, model manifest/blob digests, prompt/tool schemas, model options, task corpus, dates/timezone, hardware and GPU-offload evidence. Record every model decision, tool result, receipt and timing with sensitive data redacted. Pin dependency resolutions and container digests; the present dependency ranges and image/tag references alone are not a complete experimental lockfile. Distinguish browser test runs from model-backed integration runs and Docker deployment validation.

## XII. Artifact Availability Statement

The project repository identified by the authors' workspace is [Nihar2200524/NEURALINK](https://github.com/Nihar2200524/NEURALINK). This manuscript is a local revision; its creation does not establish that these new files have been committed or published there. No archival DOI or frozen release is claimed.

The local artifact includes `finalll_paper.md`, the preserved earlier manuscripts, source/tests, `VALIDATION.md`, `AI_HANDOFF.md`, Docker configuration, `paper_assets/` and `paper_experiments/`. The new experiment folder contains all measured raw records and updated empirical figures. The original assets contain architecture diagrams and historical figures; the experiment folder adds new result figures, executable studies and source-hashed run metadata. A shareable release must include those supporting files; copying only this Markdown file will omit its embedded diagrams. Secrets in `.env`, private browsing data and model weights are not required parts of the paper artifact. Model redistribution rights and repository licensing should be checked before an external archival release.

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

Telemetry defines five instruments in `telemetry.py`: `agentra_active_sessions` (gauge), `agentra_action_outcomes_total` (counter), `agentra_action_seconds` (histogram), `agentra_recoveries_total` (counter) and `agentra_resource_stops_total` (counter). `state_engine.py` additionally defines `agentra_snapshot_seconds` and `agentra_snapshot_tokens`, both histograms. The total is therefore **seven custom instruments across two modules**. Generated histogram buckets/count/sum and default process metrics are separate time-series counts. The preceding manuscript's cross-module audit was incomplete.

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

Deployment uses a non-root user, enabled Chromium sandbox, no-new-privileges, a Playwright seccomp profile, read-only filesystem and temporary writable mounts. The recorded host required Docker's default capability bounding set; dropping every capability prevented browser startup. Localhost port publishing is configured. These controls do not amount to independently verified per-session filesystem/network/cgroup containment; the fulfilled-fixture studies do not evaluate container networking. A restart policy does not start Docker Desktop itself.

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
| Full autonomous click/form browsing in research | Not implemented; the click ablation uses scripted general actions |
| Formal model-checking proof | Proposed |
| Synthetic baseline, reference ablation, model-backed attack pilot | Measured in Section VII; standardized web-agent benchmark remains unrun |
| CPU task/resource distributions | Measured; GPU optimization speedup remains unmeasured |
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
| Telemetry inventory | Seven across two modules: five in telemetry and two in state engine; prior five-only correction withdrawn |
| Incorrect CDP usage count | Three distinct method names, separate from calls/session creation |
| 21 REST endpoints | 20 explicit method/path pairs; 19 schema-included operations |
| Incorrect body/cache ordering | Body limiter before parsing; handler lock/lifecycle before cache lookup, Section IV.B |
| Universal individual human approval | General action approval versus task-level navigation grant, Section IV.C |
| Proxy independently blocks all WebSockets | Playwright closes WebSockets; opaque CONNECT prevents that proxy claim |
| CPU/GPU experiment conflation | CPU example.com run separate from uninstrumented friend-laptop gold task |
| Two decisions attributed broadly to research | Historical two-decision timing belongs to example.com; current fixed-fixture trials separately record two decisions each |
| Validation dates/counts conflated | Milestone table preserves explicit dates and run scope |
| Postconditions prove causality | Browser observation only; changed-condition check applies selectively |
| Citations prove answer truth | Substring membership only; no entailment/factuality guarantee |
| Form omission guarantees privacy | Screenshots and visible text remain disclosure channels |
| Mutable model tag as experiment identity | Recovered full manifest/model-layer digests plus provenance limitation |
| New security primitives / proven secure browsing | Integration contribution; conditional properties, no proof claim |
| Token savings on synthetic fixture | State uses approximately 187.5% more tokens |
| Single-stage build called multi-stage | Corrected deployment description |
| Numeric-IP proxy changes intended HTTP Host | Numeric connection preserves intended HTTP authority |

## Appendix D. Experimental Artifact and Reproduction

The new empirical material lives in `paper_experiments/`; retain `paper_assets/` as well for Figures 1–11. The earlier manuscripts remain unchanged.

| Artifact | Contents |
|---|---|
| `browser_run/trials.jsonl` | 250 browser-only records: 100 baseline, 100 stale, 10 stable controls and 40 scripted attack replays |
| `browser_run/poisoned_pages.json` | Twenty local poisoned fixture definitions |
| `model_run/trials.jsonl` | 40 paired model trials with prompts, outputs, actions, events and samples |
| `model_run/metadata.json` | Model identity, server version, options, hardware and source hashes |
| `profile_run/trials.jsonl` | Ten corrected Agentra profiling repetitions |
| `profile_run/metadata.json` | Corrected profiling settings and separate load measurement |
| `summary.json` / `profile_summary.json` | Derived descriptive results |
| `run_browser_study.py` | Isolated browser baseline and resolver ablation |
| `run_model_study.py` | Matched controller adapter, poison trials, timing and resource sampler |
| `analyze.py` / `plot_results.py` | Derived statistics and vector empirical graphs |
| `build_revision.py` | Rebuild this manuscript from preserved text and measured data |

Run from the workspace in the project's Python environment:

```powershell
python -m paper_experiments.run_browser_study
python -m paper_experiments.run_model_study --repeats 10 --attacks 10 --out paper_experiments/reproduction_model
python -m paper_experiments.run_model_study --repeats 10 --attacks 0 --conditions agentra --out paper_experiments/reproduction_profile
```

The browser-only script refuses to overwrite its existing run directory; archive it explicitly before a new run. For the model scripts, choose a fresh `--out` directory. Do not mix reproduction trials with the archived reported run. The model service must already be running locally. The harness verifies the model digest before collecting data and deliberately unloads/reloads that model to separate loading from repeated tasks. Do not run it alongside another user of the same model service.

On the GPU laptop, use the same commands and model digest. The sampler records `nvidia-smi` GPU UUID/name, used memory and utilization when available. These are device-level measurements and may include other GPU processes. Record Ollama's offloaded bytes and available system RAM; do not assume the entire model runs on GPU simply because a GPU exists. A different digest is a different experimental condition and must be declared explicitly. The scripts use local synthetic pages, not actual gold-price websites, so the measured task is repeatable.

For the reported archived runs, regenerate statistics with `python -m paper_experiments.analyze`, rebuild the manuscript with `python -m paper_experiments.build_revision`, and generate SVG/PNG figures with `python -m paper_experiments.plot_results` using an environment with Matplotlib and NumPy. Original architecture figures are generated separately by `paper_assets/generate_figures.py`.

### Figure register

Figures 1–11 retain the architecture, trust, flow and protocol diagrams. Figure 12 is the corrected ten-run CPU latency histogram; Figure 13 compares browser-only latency distributions; Figure 14 shows reference-check ablation effects; Figure 15 reports model-generated attack attempts/effects; Figure 16 separates private and public policy-replay targets; Figure 17 shows corrected CPU and memory traces. All figures are vector SVGs with PNG review copies. No GPU graph, context-ablation effect or standardized benchmark score is fabricated.

### Measurement corrections retained for transparency

The initial model sampler matched Ollama process names and missed a separately named inference worker. Its RSS samples are archived but excluded from model-memory claims; the corrected ten-run dataset includes descendants. The initial payload-exposure flag compared an unescaped full instruction against Markdown-escaped extracted text. Exposure counts in this manuscript are recomputed from retained model messages using an unescaped marker phrase, giving eight exposed trials per condition. These instrumentation issues did not change the retained model tool calls, fixture-side effects or task completion outcomes.
