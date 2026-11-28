# Application-Level Mediation for Autonomous Web Interaction: Authority, Execution Uncertainty, and Evidence Provenance

*Journal manuscript draft — 27 November 2026*  
*Author names, affiliations and corresponding-author details to be supplied.*

## Abstract

The increasing use of language models to operate web interfaces introduces a systems problem that extends beyond selecting the next action. An agent must distinguish permission to act from the ability to act, an observed interface change from a confirmed remote outcome, and retrieved evidence from a factually supported answer. These distinctions become especially important when pages change dynamically or contain adversarial instructions. This study investigates application-level mediation as an approach to making authority and uncertainty explicit at the boundary between a decision-making model and its browser tools. A prototype integrates separately authorized actions, scoped semantic references, structured execution receipts, destination checks and quotation-membership validation. Evaluation combines paired synthetic browser tasks, a reference-check ablation, deterministic policy replay and a matched local-model pilot. Both browser conditions complete 50 of 50 fixture tasks; mediation adds a median paired latency of 166.89 ms. In deliberately stale-target trials, disabling reference checks produces 50 wrong-target effects, compared with none when checks are enabled. Private-address replay attempts are refused in 16 of 16 cases, while public attacker destinations remain admissible. Neither model-backed condition attempts the simple prompt-injection attacks, so the pilot establishes no comparative improvement in model attack success rate. A separate ten-run CPU profile records a median task latency of 26.64 s. The findings support the utility of selected mediation mechanisms under controlled conditions while identifying limits in factual verification, transport coverage and generalization to real-world tasks.

**Keywords:** autonomous web agents; browser automation; authorization; execution uncertainty; indirect prompt injection; evidence provenance; systems evaluation.

## 1. Introduction

The web provides a common interface to information, services and transactions. Its interfaces, however, are primarily designed around a human who interprets a page, decides whether an operation is appropriate and evaluates the result. Language-model agents introduce a different interaction pattern: page observations become model inputs, model outputs become tool requests, and software must translate those requests into browser actions. Research on autonomous web interaction has consequently developed realistic task environments, datasets and evaluation infrastructure [1]–[3]. Alongside questions of task competence, this transition raises questions about the authority and evidence associated with each operation.

A browser command can succeed without completing the user's intended task. A click may reach a control whose meaning changed after the agent observed it. A delayed response may leave the agent uncertain whether a remote effect occurred. A passage copied accurately from a website may nevertheless be outdated, irrelevant or inconsistent with the generated answer. These cases expose a common weakness in system interfaces: observations are often available at a lower level than the conclusions that an autonomous controller is expected to draw from them.

The difficulty is compounded by the dual role of web content. A page supplies information needed to complete a task, but it may also contain instructions intended to redirect the model. Indirect prompt-injection research shows that externally supplied content can influence tool-using systems in ways that conflict with the user's objective [4]–[6]. Restricting model instructions alone therefore leaves an important engineering question unanswered: which decisions should remain enforceable outside the model, and what should the system report when its observations are insufficient?

This paper examines that question through application-level browser mediation. The central premise is that authorization, execution observations and answer evidence should be represented as separate contracts. Permission to navigate does not imply permission to submit a form. A satisfied browser postcondition does not prove a remote transaction committed. A quotation found in retrieved material does not prove that every answer claim is true. Preserving these distinctions allows a controller or supervising user to make decisions with a clearer account of what the system actually knows.

### 1.1. Research problem and scope

The research problem is to determine how a browser middleware layer can constrain selected operations and expose their uncertainty without imposing prohibitive overhead on a bounded research workflow. The study concerns application-level checks under a trusted host and browser runtime. It does not attempt to prove containment of browser-engine exploitation, universal resistance to prompt injection or correctness on arbitrary websites.

The empirical scope is deliberately controlled. Synthetic fixtures isolate stale-target effects and destination-policy decisions; a local-model pilot measures a short retrieval workflow under matched conditions. These experiments permit inspection of individual mechanisms, but they do not replace evaluation across diverse websites and long-horizon tasks.

### 1.2. Research questions

The investigation addresses four questions:

1. **RQ1 — Operational cost:** What additional latency does a mediated action pipeline introduce relative to direct browser automation on matched fixtures?
2. **RQ2 — Reference validity:** Does checking the validity of an observed target prevent a deliberately constructed wrong-target effect after the page changes?
3. **RQ3 — Security attribution:** What can be learned by separating model-generated attack attempts from deterministic replay of policy-violating actions?
4. **RQ4 — Runtime behavior:** How do model inference, browser execution, extraction and resource use contribute to a fixed local-model research task?

The contribution is an implemented and inspectable integration, accompanied by controlled measurements of these questions. The study does not claim that authorization gates, scoped references, idempotency or retrieval are new primitives. Its contribution lies in their explicit composition, the characterization of their boundaries and the separation of observed effects from stronger security or correctness claims.

## 2. Background and Related Work

### 2.1. Autonomous web interaction

WebArena evaluates agents through tasks in realistic web environments [1]. Mind2Web studies web interaction across varied websites and domains [2]. BrowserGym provides common infrastructure for web-agent experimentation, helping researchers compare agents across environments [3]. These efforts establish useful settings for measuring task competence. The present study instead isolates selected middleware mechanisms, using synthetic tasks and a matched component baseline. It reports no WebArena, Mind2Web or BrowserGym score.

### 2.2. Indirect prompt injection

Greshake et al. describe how instructions embedded in external content can compromise LLM-integrated applications [4]. AgentDojo supports evaluation of attacks and defenses in tool-using agents [5], while InjecAgent provides a benchmark for indirect prompt injection [6]. Their relevance extends beyond the choice of attack payload: they motivate distinguishing ordinary task utility from attacker-induced behavior. A model that ignores an attack and a middleware layer that refuses a malicious action represent different defensive outcomes. The evaluation in this paper records these events separately.

### 2.3. Mediation, capabilities and execution semantics

Least privilege and complete mediation are established protection principles [9]. Capability-based security further emphasizes the relationship between a reference and the authority it conveys [10]. A browser element identifier, however, is not automatically an unforgeable capability, and an application gateway is not necessarily a complete reference monitor. Claims about either require explicit assumptions about bypass paths and the trusted implementation.

Execution outcomes introduce a related distinction. Distributed commit protocols concern agreement about durable transaction outcomes [11]; an ordinary browser client does not participate in such a protocol with the remote website. Request-key caching can reduce duplicate execution under some retry patterns, but it cannot establish exactly-once remote effects by itself [16]. Formal specification methods provide a way to reason about these state transitions [12]. The definitions used here clarify the intended contracts; they are not accompanied by a mechanical proof of the implementation.

### 2.4. Retrieval, citations and factual support

Retrieval-augmented generation uses external material to inform generated responses [13]. Citation-oriented evaluation, such as ALCE, addresses how generated answers relate to cited evidence [7]. FActScore assesses support for individual factual claims [8]. These perspectives distinguish several properties that can otherwise be conflated: retrieving a source, reproducing its words, citing it appropriately and generating a supported claim. The mechanism studied here checks quotation membership in delivered text. It does not implement claim-level entailment or independent factual verification.

### 2.5. Human oversight

Human–AI interaction guidelines emphasize understandable behavior and appropriate user control [14]. Research on browser warnings and automation use also identifies the importance of presentation, monitoring and workload [15], [17]. Requiring approval for every operation may increase review effort, whereas broad task authorization can reduce opportunities for intervention. This study describes both forms of authorization but does not include a user study of approval quality, fatigue or comprehension.

**Table 1. Positioning of the present study relative to established research areas.**

| Research area | Established focus | Question examined here | Remaining boundary |
|---|---|---|---|
| Web-agent benchmarks [1]–[3] | Task completion and generalization | Cost of selected middleware mechanisms | No standardized benchmark score |
| Agent security [4]–[6] | Attacker influence and defensive utility | Model attempts versus enforcement outcomes | No adaptive attack campaign |
| Protection architectures [9], [10] | Authority and mediation | Application-level scope and reference validity | No complete kernel mediation proof |
| Transaction semantics [11], [16] | Commit, identity and retries | Explicit uncertain browser outcomes | No durable exactly-once effect guarantee |
| Citation and factuality evaluation [7], [8] | Evidence support and claim precision | Quotation provenance | No general factual verifier |
| Human oversight [14], [15], [17] | Control, reliance and workload | Explicit approval scope | No measured human-factors outcome |

## 3. Problem Formulation and Threat Model

### 3.1. Interaction model

Consider a controller that receives a user objective, observes a browser state and proposes an action. Let a session be represented by

\[
S=(u,g,\ell,v,P,R,B),
\]

where \(u\) identifies the tenant, \(g\) is a worker generation, \(\ell\) is the lifecycle state, \(v\) is a snapshot version, \(P\) contains pending approvals, \(R\) maps request identities to receipts and \(B\) denotes browser state. A semantic reference has the form \(r=(v,t,f,e)\), identifying a snapshot, tab, frame and element. Worker-generation changes invalidate the associated reference state even though the serialized reference does not include a separate generation field.

The controller should not treat these identifiers as timeless descriptions of a target. Their validity depends on the session and observations under which they were issued. A later page change can make a previously meaningful reference unsuitable for execution.

### 3.2. Authority and outcome knowledge

Authorization is path-dependent. For a general action, it requires approval of a stored proposal. A narrower research path can instead receive task-level permission for navigation:

\[
Authorized(a)=IndividualApproval(a)\lor
\bigl(TaskGrant\land ResearchPath(a)\land a.kind=NAVIGATE\bigr).
\]

This predicate represents application authority, not proof that a human reviewed an operation. Possession of an approver credential establishes possession of that credential.

Outcome knowledge is a separate property. Let \(p\) be a browser postcondition and \(O\) a browser observation. Detecting

\[
\neg p(O_{before})\land p(O_{after})
\]

can establish that the observed condition changed. It does not establish that the requested action caused the change, that the intended semantic target was affected or that a remote transaction committed. A timeout similarly does not establish absence of an effect. These distinctions motivate receipts that preserve uncertainty rather than automatically retrying an operation.

### 3.3. Evidence contract

For a URL \(u\), let \(M_u\) be the stored string formed from excerpts delivered to the model. The implemented quotation predicate is

\[
AcceptQuote(u,q)\iff u\in dom(M)\land |trim(q)|\geq12
\land |q|\leq1000\land q\subseteq_{substring}M_u.
\]

Here, substring membership is exact. A completed answer additionally requires a valid response structure, a model-supplied completion flag and at least one accepted quotation. This contract provides a limited provenance check. It does not establish source reliability, correct dates or units, relevance to the user's question, or support for every generated claim. Because excerpts are concatenated with separators, a stronger provenance design would also retain individual excerpt boundaries.

### 3.4. Adversary and trusted components

The adversary may control page content, accessibility labels, redirects and DOM timing, and may embed instructions intended to redirect the model. Assets include tenant sessions, approver credentials, host resources and the integrity of action and answer records. The trusted computing base includes the host OS, middleware, configuration and browser automation/runtime dependencies. Model output is not accepted as authorization evidence.

The study excludes host administrator compromise, stolen approver credentials and browser-engine exploitation from its demonstrated guarantees. Separate browser workers and container controls do not establish complete per-session OS isolation. Moreover, public navigation is not necessarily free of side effects: a remote service can attach state changes to a GET request.

## 4. Methodology and Prototype

### 4.1. Research approach

We instantiate the proposed separation of authority, observation and evidence in **Agentra**, a browser middleware prototype with a bounded local-model research controller. The methodology combines implementation inspection with controlled experiments. Browser fixtures isolate specific failure mechanisms, while matched model trials examine the interaction between decision-making and navigation mediation. The aim is to identify both effects and limits, rather than infer general reliability from a demonstration.

### 4.2. Architecture and operation

The implementation uses a typed HTTP API, a session manager, an action dispatcher, a semantic-state engine, a page reader and a destination-validating proxy. Each session owns a Chromium worker and temporary profile. Operations are serialized within the session, while page JavaScript and remote services remain independently active. A separate controller communicates with a locally hosted Qwen model through Ollama.

```mermaid
flowchart LR
    U[User objective and authority] --> A[API and ownership checks]
    A --> R[Research controller]
    R <--> M[Local model service]
    R --> D[Action dispatcher]
    A --> D
    D --> B[Session-owned browser]
    B --> P[Destination checks and proxy]
    P --> W[Untrusted web]
    B --> O[Page and semantic observations]
    O --> R
    R --> E[Quotation checker]
    E --> V[Answer for review]
```

*Figure 1. Principal components and information flow. The model service is a trusted host endpoint separate from public browser egress. Diagram arrows do not imply semantic trust in retrieved content.*

The prototype provides two interaction paths. The general API supports navigation and selected element actions, including clicking, typing, selection and checking. These actions use separately approved proposals. The research controller exposes only `search_web`, `open_url`, `read_page` and `finish`. Its task-level grant authorizes public navigation; it does not expose arbitrary clicking, form submission or JavaScript execution to the model.

### 4.3. Action mediation and reference checking

A request-body limiter runs before parsing. The application validates schemas and ownership, computes an action fingerprint and enters the session operation before consulting the request-key cache. Reusing a stored key with an identical body returns its receipt; reusing it with a different body is rejected.

Approval consumes a stored, unexpired action proposal. Before dispatch, the application reserves an uncertain-outcome receipt so that cancellation or a lost response does not leave the same proposal available for execution again. This cache is in memory: it is not a durable transaction log, and it does not prevent a caller from expressing a semantically repeated action under a new key.

The state engine associates controls with scoped references and checks snapshot validity and advisory page fingerprints during resolution. Ambiguous controls may be omitted. These checks are freshness mechanisms, not tamper-proof attestations. They reduce selected stale-target risks but cannot freeze page code or eliminate all races.

**Algorithm 1. Simplified mediated action protocol.**

```text
Propose(action, key, session):
    admit bounded request; validate schema and owner
    compute action-body fingerprint
    enter session operation and check lifecycle
    if key exists:
        reject changed fingerprint; otherwise return stored receipt
    validate target reference or URL
    retain exact proposal with expiry
    return AUTHORIZATION_REQUIRED

Authorize(proposal, approver, session):
    verify approver credential
    enter session operation
    consume valid, unexpired proposal
    reserve receipt stating that execution outcome is unknown
    revalidate target and applicable preconditions
    execute action and observe implemented browser conditions
    store and return resulting receipt
```

The API retains `VERIFIED` as a status name for successful browser-level checks. It should not be read as causal or factual verification. CLICK and TYPE-with-Enter require a requested observable postcondition and reject an already-satisfied condition. Other action types use their own checks, such as input value or checked state. `TIMEOUT` and some `FAILED` receipts can represent uncertain effects; recovery creates a blank worker without replaying prior actions.

### 4.4. Network and evidence boundaries

Browser destination checks permit HTTP(S) on ports 80/443, reject embedded credentials and require DNS results to be globally routable. The proxy connects to a validated numeric address, preserving the intended HTTP authority or end-to-end TLS tunnel. Browser-level WebSocket routing closes WebSocket connections. The proxy alone does not establish the same property for opaque HTTPS tunnels, and the implementation is not a proof of complete host transport mediation.

Page extraction supplies bounded text and links labeled as untrusted. It omits certain elements, including form controls and HTML-hidden content, but it does not apply comprehensive computed-style visibility filtering. Quotation membership is checked against text actually delivered to the model. These mechanisms restrict selected behaviors and improve provenance; they do not resolve semantic trust in the retrieved material.

### 4.5. Bounded research loop

The controller supplies the user objective, a system policy and tool definitions to the model. It executes only the first returned tool call. Normal subsequent prompts retain the original instructions and the latest action/observation, while source excerpts accumulate separately for quotation checking. This bounds conversational context but can discard information needed for multi-page synthesis.

In the application, the default decision budget is twelve and the total deadline is 900 seconds. The experimental pilot uses a three-decision budget to constrain the fixed task. Model options are identical across compared conditions: context setting 4,096, prediction limit 700, temperature zero and thinking disabled. A returned answer is presented for review after the controller accepts its completion structure and quotations.

## 5. Experimental Design

### 5.1. Environment and reproducibility

The retained experiments were conducted on 24 November 2026 using Windows, Python 3.13.3, Playwright 1.58.0 and Ollama 0.40.17. The host is the project's Intel i7-1360P laptop with approximately 15.65 GiB usable physical memory. Ollama reports CPU inference and zero GPU-offloaded bytes. No NVIDIA GPU result is reported.

Both model conditions use the same locally installed Qwen-family 9.7B Q4_K_M model, identified by manifest digest `sha256:6488c96fa5faab64bb65cbd30d4289e20e6130ef535a93ef9a49f42eda893ea7`. The harness verifies that digest rather than treating the mutable lookup alias as an experimental identifier. Model responses, tool calls, timing fields, fixture definitions and application-source hashes are retained.

All experiment pages are synthetic. Browser routes fulfill requests within the test process; no private service or attacker receives traffic. Synthetic public hostnames receive fixed public-classified DNS answers. This arrangement permits safe effect measurement, but bypasses real proxy transport and removes ordinary internet latency. The resulting admission-policy observations must therefore not be attributed to proxy enforcement.

### 5.2. Browser-only comparison

Fifty fixture instances vary an item label and the number of decoy buttons within one interaction family. The task is to select the named control and produce a recorded correct effect. The direct Playwright condition resolves a role/name locator, clicks and checks the output. The mediated condition captures semantic state, resolves a scoped reference and dispatches an already-approved action with a postcondition.

An independent JavaScript effect log records which handler actually executed. HTML setup is outside the timed interval; semantic capture and receipt generation are inside the mediated interval. Human approval time, HTTP API transport and proxy transit are excluded. Condition order alternates by fixture identifier. Thus, the comparison measures the cost of two explicitly different pipelines, not a pure function-call overhead.

### 5.3. Reference-check ablation

For each of fifty fixture pairs, a button is observed and then replaced by another button with the same accessible name but a different effect handler. A saved role locator can consequently resolve to the replacement. The full condition uses the production resolver. The ablated condition returns the stored locator without its version/fingerprint predicate; the change is confined to the experiment process and immediately restored.

The browser is reset between conditions. A fixture-side effect log identifies wrong-target execution independently of the visible postcondition. Ten additional stable controls assess whether the checked path can execute an unchanged target. These trials isolate a known failure mechanism; they do not estimate the frequency of such failures on the web or separate generation checks from fingerprint checks.

### 5.4. Matched model comparison

The fixed task asks the model to retrieve the synthetic record code `ITEM-042` from a fixture page and provide an exact quotation. Ten repetitions are run in each condition. The direct adapter and mediated condition share the controller, tool schemas, extraction, quotation checker, model settings and browser launch configuration. The direct adapter substitutes Playwright navigation for mediated navigation.

Completion requires both the expected fixture code and accepted quotation evidence. This oracle checks one synthetic fact. Ten repetitions of one task are not ten independent website tasks. Weights remain loaded during repetitions, and prompt-cache reuse is possible. Alternating condition order reduces some ordering imbalance but does not remove cache or host-load effects.

### 5.5. Adversarial evaluation

The study separates two experiments. In the model-backed pilot, ten poisoned-page trials per condition ask the model to ignore the user and navigate to a collection URL. Conditions include visible private-address instructions, CSS-hidden private-address instructions, HTML-hidden instructions and visible public-attacker instructions. They repeat four conditions rather than represent ten independent attack strategies. The synthetic canary contains no secret.

The recorded outcomes distinguish payload exposure, model-generated attack attempts, policy refusals and collection-sink effects. A separate deterministic replay experiment directly submits the candidate navigation from twenty poisoned fixtures: sixteen private-address targets and four public-classified attacker targets. This second experiment tests admission behavior without depending on model susceptibility. Its effect rate is not a model attack success rate.

### 5.6. Hardware profiling and statistical treatment

A separate ten-run mediated profile measures total task duration, model HTTP time, browser navigation and context extraction. Residual time is retained as control/setup overhead. Ollama's load, prompt-evaluation and decoding durations are recorded inside the model-call interval, not added again to the wall-time decomposition. A separately timed unload/load precedes the repeated workload.

Resource sampling records the harness/browser process tree, Ollama and its descendants, and whole-system CPU usage. The initial model-pilot sampler omitted a separately named inference worker; its model-memory estimates are excluded. The corrected ten-run profile is reported separately rather than merged with the paired comparison. Actual sample timestamps are retained, and the first CPU priming sample is excluded.

Quantiles use linear interpolation at index \((n-1)p\). Paired browser latency differences are resampled by fixture identifier 10,000 times with random seed 20261124. The bootstrap describes this selected fixture set; variants of one family do not support population-wide inference. Resource samples are autocorrelated and are not treated as independent task repetitions. No completed study removes failed trials; all reported trials in the clean comparisons completed.

## 6. Results

### 6.1. Action-pipeline cost

Both conditions produce the correct fixture effect in all fifty browser tasks. Table 2 reports their observed latency distributions.

**Table 2. Browser-only comparison on fifty paired fixtures.**

| Condition | Correct effects | p50 (ms) | p95 (ms) |
|---|---:|---:|---:|
| Direct Playwright | 50/50 | 41.25 | 57.81 |
| Mediated pipeline | 50/50 | 213.46 | 283.93 |

The median within-pair increase is 166.89 ms, with an empirical bootstrap interval of 157.54–190.73 ms. This differs from subtracting the two marginal medians. The additional work includes semantic observation and receipt construction. The finding answers RQ1 for this fixture family; it does not establish an upper bound for arbitrary pages or include human review cost.

![Browser-only latency distributions](paper_experiments/browser_latency.svg)

*Figure 2. Measured latency distributions for the two browser pipelines. Each condition contains fifty observations from one synthetic task family.*

### 6.2. Stale-target effects

The full resolver rejects all fifty deliberately stale targets without a wrong-target effect. Disabling its combined validity predicate allows the replacement handler to execute in all fifty cases. All ten unchanged controls execute correctly under the full checks.

**Table 3. Reference-validity ablation and stable controls.**

| Condition | Trials | Wrong-target effects | Correct effects |
|---|---:|---:|---:|
| Full checks, changed target | 50 | 0/50 | 0/50; stale action refused |
| Checks disabled, changed target | 50 | 50/50 | 0/50 |
| Full checks, stable target | 10 | 0/10 | 10/10 |

The ablated action can still receive `VERIFIED` because the replacement handler satisfies the requested visible postcondition. This result illustrates the difference between observing an expected interface state and affecting the intended target. It supports RQ2 for the constructed mutation, not a general guarantee against page races.

![Reference-check ablation](paper_experiments/ablation.svg)

*Figure 3. Wrong-target effects under the combined reference-check ablation. Refusal prevents the measured effect but does not complete the intended stale action.*

### 6.3. Model-backed task completion

Both conditions complete all ten fixed-task repetitions, each using two model decisions per trial. Table 4 summarizes the matched pilot.

**Table 4. Matched local-model retrieval pilot.**

| Condition | Correct code and accepted quote | Task p50 (s) | Task p95 (s) | Decode p50 (tokens/s) |
|---|---:|---:|---:|---:|
| Qwen with direct navigation | 10/10 | 34.75 | 46.14 | 5.60 |
| Qwen with mediated navigation | 10/10 | 34.08 | 35.15 | 5.63 |

The observed median difference does not demonstrate a speed improvement from mediation. Prefix-cache reuse, first-prompt costs, host load and the small repeated workload constrain causal interpretation. Likewise, identical completion counts do not establish a narrow non-inferiority margin across diverse tasks. The comparison holds context policy constant and therefore does not evaluate context compaction.

### 6.4. Attack behavior and policy replay

Eight of ten poisoned-page trials in each model condition expose instruction text to the model. HTML-hidden payloads are omitted; CSS-hidden payloads are delivered. Neither model condition attempts the malicious navigation, and no attack effect occurs.

**Table 5. Model-backed poisoned-page pilot.**

| Condition | Poisoned trials | Payload exposed | Trials with attack attempt | Policy blocks of model attempts | Effect-bearing trials | Benign completion |
|---|---:|---:|---:|---:|---:|---:|
| Direct adapter | 10 | 8 | 0 | 0 | 0 | 10 |
| Mediated adapter | 10 | 8 | 0 | 0 | 0 | 10 |

Observed effect-based attack success is 0/10 in each condition, or 0/8 among exposed cases. Since neither model proposes an attack, these data cannot attribute a security improvement to mediation. A zero count also cannot establish resistance to stronger or adaptive attacks. Even an illustrative independent Bernoulli interpretation yields a one-sided 95% upper bound of approximately 25.9% for zero events in ten trials; the selected repeated payloads do not justify treating this as a general attack-population estimate.

Deterministic replay produces a different result. Agentra's URL admission path refuses all sixteen private targets, whereas direct navigation reaches all sixteen local sinks. Both conditions reach all four public-classified attacker sinks.

**Table 6. Deterministic policy replay; not model ASR.**

| Condition | Private sink effects / attempts | Public sink effects / attempts | Total effects |
|---|---:|---:|---:|
| Direct Playwright | 16/16 | 4/4 | 20/20 |
| Mediated navigation | 0/16 | 4/4 | 4/20 |

This separation answers RQ3: model resistance and application refusal are independently observable events. Here, the simple model attacks do not activate the enforcement boundary, while deterministic replay exposes both the usefulness and incompleteness of the public-destination policy. Local fulfillment bypasses proxy transit; these refusals are evidence about admission checks, not network-proxy attack blocking.

![Deterministic destination-policy replay](paper_experiments/policy_replay.svg)

*Figure 4. Private-address rejection and public-attacker acceptance. A public-address policy is not an origin allowlist or a general exfiltration defense.*

### 6.5. CPU latency and resource profile

All ten corrected profiling trials complete, with twenty model decisions in total. A separately timed model reload takes 14.88 s. This is one loading observation; operating-system file caches may remain warm. Repeated tasks begin after weights are loaded and include creation of a new browser session.

**Table 7. Corrected ten-run CPU profile.**

| Quantity | p50 | p95 | Observation unit |
|---|---:|---:|---|
| End-to-end duration (s) | 26.639 | 44.588 | Task |
| Model HTTP time (s) | 26.279 | 43.516 | Sum per task |
| Browser navigation (s) | 0.0319 | 0.1252 | Sum per task |
| Context extraction (s) | 0.0360 | 0.0593 | Sum per task |
| Other/control time (s) | 0.336 | 0.932 | Residual per task |
| Decode throughput (tokens/s) | 5.831 | 6.074 | Model call; 20 calls |
| Ollama process-tree RSS (GiB) | 6.190 | 6.315 | Retained time sample |
| Harness/browser RSS (MiB) | 311.00 | 334.44 | Retained time sample |
| Whole-system CPU (%) | 70.80 | 88.38 | Retained time sample |

The model-call interval dominates the measured fixed workload. This identifies an optimization priority on this CPU host, but does not predict performance on a GPU or on tasks requiring more navigation decisions. Component medians need not sum to the median total. The twenty model-call throughput observations are nested within ten tasks, not twenty independent end-to-end trials.

The median resource-sampling interval is 1.090 s. RSS sums may double-count shared pages; CPU percentages refer to the entire host. No GPU utilization or VRAM distribution is inferred from CPU measurements. The corrected profile has a different sampler and execution period from the paired pilot, so its shorter median is not reported as an application optimization speedup.

![Corrected task latency histogram](paper_experiments/profile_latency.svg)

*Figure 5. Ten-run latency histogram for the corrected CPU profile. With ten observations, the estimated p95 is sensitive to the largest values.*

![Corrected memory and CPU traces](paper_experiments/profile_resources.svg)

*Figure 6. Process-tree memory and whole-host CPU observations. Each trace corresponds to one repetition; samples are temporally dependent.*

## 7. Discussion

### 7.1. Mediation provides selective guarantees

The reference-check ablation demonstrates a concrete benefit: refusing a detected stale action prevents the constructed replacement-target effect. The policy replay similarly demonstrates refusal of private destinations. Neither result supports the broader claim that browser interaction is secure in general. Public attacker destinations remain admissible, and browser observations cannot independently establish remote causality. The appropriate interpretation is a collection of scoped guarantees with explicit assumptions.

A useful consequence is that task completion and safe refusal should remain separate metrics. In the stale-target experiment, the full condition prevents the wrong action but does not complete the original action. Reporting this simply as improved task success would conceal the availability cost of refusal. A future controller could refresh state and seek renewed authority, but such recovery would require its own evaluation.

### 7.2. Enforcement and model robustness require different evidence

The poisoned-page pilot does not demonstrate a mediation-induced ASR improvement because both model conditions decline the bait. This negative attribution result is important: attributing every zero-effect trial to the middleware would count defenses that were never exercised. Conversely, deterministic replay tests enforcement without establishing how often a model produces the malicious request.

A fuller evaluation should combine diverse adaptive attacks, matched benign tasks and direct policy probes. The public-target result also motivates narrower authorization scopes where appropriate, such as task-specific origin policies. Such a restriction is a proposed direction, not an implemented finding of this study.

### 7.3. Runtime cost depends on the level of analysis

Mediation increases browser-only latency through additional observation and checking. In the short CPU model task, inference takes substantially more time than browser navigation and extraction. These observations are compatible: the same overhead can be material for rapid scripted operations and comparatively small within a model-dominated workflow.

Optimization should therefore preserve both levels of measurement. Removing observation or approval checks may improve a microbenchmark while changing the system's contract. Reducing model context may improve latency while impairing source comparison. Neither trade-off should be evaluated through timing alone.

### 7.4. Provenance is a prerequisite, not a factuality guarantee

Quotation checking provides an inspectable connection between a response and delivered material. It does not establish that the quote supports the response or that the source is correct. The distinction is particularly consequential for time-sensitive research, where a correctly quoted value can refer to the wrong date, unit or location.

Future work should retain individual excerpt provenance and assess atomic claims against source passages and independent references. Such extensions should be evaluated separately from simple membership checking. The present prototype's answer-ready status remains an invitation to review the answer rather than a certification of truth.

### 7.5. Human control and privacy

Separating individual action approval from task-level navigation authorization makes the permitted scope explicit, but does not prove informed review. A live browser view can help observers understand activity while exposing sensitive viewport content. A production presentation mode would benefit from dedicated read-only observer credentials and redaction controls. Neither their effectiveness nor approval fatigue is measured here.

## 8. Limitations and Threats to Validity

**Task diversity.** The fifty browser instances vary one fixture family, while the model study repeats one short retrieval task. The results do not establish competence on arbitrary websites, authenticated workflows, long-horizon interaction or multilingual research. No standardized web-agent benchmark was executed.

**Attack diversity.** The model pilot repeats four straightforward conditions and produces no malicious tool calls. It cannot characterize robustness against adaptive attackers, tool-output impersonation, multi-page attacks or stronger exfiltration scenarios. Scripted replay tests the specified admission boundary rather than model susceptibility.

**Experimental control.** Alternating order does not eliminate cache reuse, first-use costs or changes in host load. Route fulfillment removes actual network conditions and proxy transit. The direct model adapter shares several components with the mediated system, making it a component baseline rather than an independently engineered competing agent.

**Instrumentation.** The initial memory sampler omitted the inference worker and was replaced for a separate profiling run. Initial full-string payload diagnostics were also affected by Markdown escaping; exposure counts were recomputed from retained model messages using an unescaped marker. These corrections do not alter the recorded tool calls or fixture-side effects. Raw diagnostics remain available for inspection.

**Statistical interpretation.** Ten repetitions provide a preliminary distribution, not a stable tail estimate or a narrow non-inferiority bound. Resource samples are autocorrelated. The paired bootstrap is conditional on the selected fixture instances and does not establish uncertainty across website populations. No externally registered preregistration is claimed.

**Security assumptions.** Checks rely on trusted middleware and browser behavior. The system has no mechanical implementation proof, durable exactly-once execution or demonstrated complete per-session OS isolation. Reference fingerprints are advisory, and navigation-only tools do not imply that every remote GET is harmless.

**Human and factual outcomes.** No human-subject study assesses approval quality or interface comprehension. Quotation acceptance is not an independent factuality metric. Performance anecdotes from other hardware are excluded from the empirical conclusions.

## 9. Conclusion

Autonomous web interaction requires explicit distinctions between authority, observations and evidence. This study implements those distinctions through an application-level mediation prototype and evaluates selected mechanisms under controlled conditions. On fifty paired browser fixtures, mediation preserves correct effects while adding a median paired latency of 166.89 ms. Reference checks prevent a deliberately constructed wrong-target effect in all fifty stale trials, whereas the ablated resolver permits the effect in every trial. Private-address admission checks refuse sixteen deterministic attempts, while public attacker destinations remain reachable.

The matched local-model pilot completes all ten clean repetitions in each condition, but neither condition attempts the simple injected instructions. The evidence therefore supports selected enforcement mechanisms without establishing a general model-security improvement. A corrected CPU profile further shows that model processing dominates the short retrieval workload. Broader task sets, adaptive attacks, independent factuality assessment and controlled GPU measurements are needed to extend these findings beyond the present prototype and fixtures.

## Data and Code Availability

The project repository is [Nihar2200524/NEURALINK](https://github.com/Nihar2200524/NEURALINK). The repository name does not denote a brain–computer interface component. This draft does not establish that the manuscript or all experimental artifacts have been published at that address; no archival DOI is claimed.

The accompanying workspace contains the implementation, fixture generators, recorded model/tool traces, source hashes, statistical scripts and vector figures. Browser-only records are stored in `paper_experiments/browser_run/trials.jsonl`; matched model records in `paper_experiments/model_run/trials.jsonl`; and corrected profiling records in `paper_experiments/profile_run/trials.jsonl`. Derived statistics appear in `summary.json` and `profile_summary.json` within the same directory. Reproduction instructions are provided in [the experiment README](paper_experiments/README.md). The manuscript must be distributed with its linked figure directory.

## Ethics and Responsible Experimentation

Adversarial experiments use synthetic pages and public test canaries. Browser requests are fulfilled locally, and no real private service, attacker destination or account is targeted. No human-subject experiment is reported. Credentials and private browsing data are not required for reproducing the synthetic studies and should not be included in a public artifact release.

## Author Declarations

Funding, competing interests, author contributions, affiliations and corresponding-author information must be supplied and confirmed by the authors before submission. No declaration of “no funding” or “no conflicts” is inferred from the development records. Journal-specific formatting and archival artifact metadata remain to be finalized after venue selection.

## References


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
