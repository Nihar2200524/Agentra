# Local validation

## Benchmark release, 30 November 2026

The installed benchmark worker passed `pip check`. Both example live task IDs resolved through the official Gymnasium registry. The rebuilt `mhp` Docker service passed its health, session creation, approval, HTTPS navigation and semantic snapshot checks. The local shared-browser test uses a synthetic task and the separate evaluator process. Official site and dataset trials require the operator's installations. See `BENCHMARK_SETUP.md` for the host-side CLI.

## Multi-tab and profiling continuation — 29 November 2026

Added opt-in tab enumeration/selection, selected-tab reads/screenshots/navigation, and target-tab post-action observations. A real Chromium popup test verifies that the popup is edited and read without changing the original form, and that closed tabs are rejected. Task metrics separate model, tool and approval wall time and retain Ollama timing/token counters without prompts, arguments or images.

Full regression suite: 62 passed in 107.98 seconds. Final metric/payload assertions and profiling tests: 3 passed; the two profiling tests passed again after adding tokens/second summary support. Strict mypy passed all 15 modules. One upstream TestClient deprecation warning remains. A restricted test invocation could not access the tokenizer cache/download; the same targeted tests passed in the normal runtime.

Rebuilt and started `mhp-agentra-1`. Deployed UI smoke passed real approval and verified receipts, live image display, pause/disconnect, 390px layout, and absence of JavaScript errors. Real research-only profiling through Docker and host Ollama completed with `ANSWER_READY`: 146.50 seconds client wall time, 145.78 seconds server task time, 142.93 seconds model time, 2.58 seconds tool time, zero approval wait, two model calls. Local evidence: `profile-local-check/report.json` and `hardware-1.jsonl` (excluded from Git). Ollama reported zero VRAM allocation and the installed Qwen digest beginning `6488c96fa5fa`; NVIDIA tooling was unavailable. This is one CPU functional validation, not a GPU benchmark or a latency distribution. The last profiler changes add explicit CPU sampling intervals, run-count metadata and derived throughput summaries; those additions were unit-tested, not used retroactively to alter this saved trial.

The user confirmed no WebArena/WorkArena environment is installed. The readiness document states the missing session/evaluator adapter and network isolation work explicitly. No official benchmark scores, autonomous approval policy, registry push or GPU measurements are claimed. The new transfer artifact is source-only and must be built on the receiving laptop; the old saved image archive is not refreshed.

## Visual interaction continuation — 29 November 2026

Scoped model tools to the active task instead of scanning the job registry. Added regression coverage for research-only tasks, interaction consent, screenshot consent and image payload forwarding. The full suite passed 59 tests in 86.50 seconds before the combined screenshot/state change. After that change, all six focused interaction tests passed in 33.69 seconds; strict mypy passed all 15 modules. One upstream TestClient deprecation warning remains.

The visual smoke initially exposed repeated separate image/state requests. Screenshots now return semantic state alongside the image. A second run exposed stale references after screenshot masking; state capture now happens after masking completes, and a real-browser regression resolves the returned reference successfully. These interrupted exploratory runs are not successful task trials or benchmark data. The final real-model outcome is recorded separately in `vision-interaction-result.json` when the run finishes.

Final real-Qwen visual smoke passed: `ANSWER_READY`, `completed=true`, expected and entered digits both `8965`, independent fixture output `Visual code accepted successfully`. Four model decisions (screenshot, type, click, finish), one image-bearing request, two approved actions. Elapsed time was 308.84 seconds on this CPU-only laptop. This is one controlled functional trial, not a latency distribution or evidence of broad visual reliability. The code existed as canvas pixels; the test reviewer approved numeric input shape without checking its correctness.

Rebuilt `agentra:local` in Compose project `mhp` with the final reference-ordering fix. The authenticated API smoke passed health, session creation, approval gating, real HTTPS navigation and semantic snapshot capture. No registry push, transfer ZIP refresh or standardized benchmark run was performed.

## Approved Qwen interactions — 28 November 2026

Added opt-in semantic action tools, screenshot consent, per-action task decisions and UI review controls. Final full suite: 58 passed in 65.85 s, including dropdown/checkbox/rejection and task-decision credential/ownership checks. Strict mypy passed 15 modules. UI script loading and 390px width were checked in Chromium.

The real local Qwen smoke (`python -m scripts.interaction_smoke`) reached ANSWER_READY with the independent fixture result `Submission received successfully for Demo User`. Qwen chose state/type/click/finish in four decisions, using fresh receipt state after the edit; a test-only reviewer approved only the allowlisted synthetic actions. External fixture requests were aborted. This establishes the narrow form workflow, not general autonomous form reliability or benchmark performance. Screenshot capture/consent is covered by regression tests; visual reasoning quality is not established by this text-based smoke. The existing paper experiments remain historical and unchanged.

Rebuilt and started `mhp-agentra-1` from final source. Verified six interaction/observation tool definitions and cancellation-receipt handling inside the image. Host Ollama was reachable from Docker (0.40.18). The authenticated container API smoke passed health, session creation, approval gate, real HTTPS navigation and semantic state capture after allowing service startup. This is a local build, not a registry push or refreshed transfer ZIP.

## Progress audit — 10 November 2026

Docker Desktop's engine was stopped at the start of the audit. Restored the `mhp` project and verified healthy status plus the authenticated live API navigation/snapshot smoke test. The existing 42-test suite passed in 45.11 seconds; the lifecycle suite then passed all five tests, including a new actual OS-level browser-process kill test (43 distinct tests now). Strict mypy passed all 14 modules. One upstream TestClient deprecation warning remains. Added `restart: unless-stopped`; this restarts the container when Docker runs, but cannot start Docker Desktop itself.

The new process-kill test checks the worker PID creation time before termination, verifies the other session remains usable, and verifies blank-session recovery. Production completion is still gated by per-session kernel-enforced resource/filesystem/network isolation and sustained adversarial testing; earlier successful smoke tests do not remove these requirements.

## Real-world reading fix

42 tests passed in 31.79 seconds; mypy passed 14 modules. A live Bing search for `gold rate Hyderabad today` returned results through Agentra after replacing snapshot-dependent document extraction with fresh read-only evaluation. Goodreturns' Hyderabad page was fetched and read with title/date 7 November 2026; it quoted 24K INR 14,357/g, 22K INR 13,160/g and 18K INR 10,768/g at the observation time. Prices are source-specific, time-sensitive observations, not fixed fixtures. Google's automation challenge was previously reproduced; new classification returns HUMAN_REQUIRED for its challenge URL/content. Continuous-mutation regression proves reads can complete while the DOM changes. Navigation and content availability are explicitly separate from task completion.

## Docker project mhp

Built and launched `mhp-agentra-1` through Docker Compose. The live API smoke test passed health, authenticated session creation, authorization gating, real HTTPS navigation to example.com, semantic state capture and cleanup. Chromium sandboxing is enabled. Playwright v1.58.0's official seccomp profile enables user namespaces; `no-new-privileges` is retained. Dropping every capability prevented Chromium startup on this host, so the service uses Docker's default capability bounding set while running as non-root. Read-only filesystem, temporary mounts, memory/PID limits and localhost-only publishing remain enabled. This validates the tested workflow, not perfection or all production security requirements.

## Hardening and retrieval phase

Windows, Python 3.13.3, pinned Playwright 1.58.0: 39 tests passed in 18.01 seconds. Strict mypy passed 13 source modules. The public HTTPS proxy smoke test successfully navigated to example.com and returned VERIFIED. Focused API tests passed after the health endpoint update. Tests requiring tokenizer/browser assets ran outside the restricted execution runner; its isolated cache cannot resolve/download the vocabulary.

Measured synthetic run (101 buttons; cumulative live workers):

| Workers | Capture seconds | Verified action seconds | HTML tokens | State tokens | Process-tree RSS bytes | Cumulative CPU seconds |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.372 | 0.491 | 847 | 2435 | 422297600 | 3.219 |
| 2 | 0.732 | 0.892 | 847 | 2435 | 754708480 | 5.578 |
| 3 | 0.639 | 0.850 | 847 | 2435 | 1088614400 | 8.094 |

Three concurrent captures completed in 0.859 seconds. These are single-run measurements, not throughput guarantees. This small fixture still uses more tokens in structured state than raw HTML; no token-saving claim is supported.

## Live browser mode

25 tests passed in 13.60 seconds; strict mypy passed eight source modules. The headed offline demo ran successfully with real Chromium: TYPE and CLICK returned VERIFIED, the expected confirmation appeared, and the worker closed cleanly. One upstream TestClient deprecation warning remains.

## Phase 2

Python 3.13.3, pinned Playwright 1.58.0, Windows: 21 tests passed in 26.38 seconds. Strict mypy passed all seven source modules. New real-browser tests cover separate workers, disconnect recovery, cancellation of pending approvals, historical idempotency, tenant ownership, stale references across recovery, cleanup and late events. One upstream httpx TestClient deprecation warning remains. OS-level process kills, cgroup limits and container execution have not been validated.

## Phase 1 baseline

Final regression tests: Python 3.13.3, Playwright 1.63.0, Windows. 16 passed in 13.12 seconds, including frame-specific AX capture. Strict mypy: all seven source modules passed using the project virtual environment (Playwright 1.58.0).

Pinned-environment verification: Playwright 1.58.0 and its Chromium also passed all 16 tests in 11.25 seconds. The test client emitted an upstream httpx deprecation warning.

Synthetic benchmark with 100 buttons, cumulative live sessions:

| Sessions | Snapshot seconds | HTML tokens | State tokens | Process-tree RSS bytes |
| --- | --- | --- | --- | --- |
| 1 | 1.365 | 824 | 2426 | 428302336 |
| 2 | 1.207 | 824 | 2426 | 525008896 |
| 3 | 0.634 | 824 | 2426 | 618684416 |

This fixture has little HTML overhead. Structured addressing increases token use here; no token savings demonstrated. These are individual local runs, not statistical performance guarantees. Docker has not been built or validated.

## Ollama research integration — 18 November 2026

- Full suite: 51 passed; strict mypy: 15 modules passed.
- Real local qwen3.5:latest, 4K context, thinking off, host Ollama from Docker:
  model selected open_url for example.com, browser returned content, model selected
  finish with an exact source quote, result ANSWER_READY. No manually chosen
  intermediate browser action was injected by the test.
- Live UI: task submission, progress, final answer/source, browser image,
  390px viewport without horizontal overflow, no JavaScript errors.
- CPU run: about 111 seconds for two decisions including model startup. GPU laptop
  timing and broad multi-site research success are not yet benchmarked.
- Completion is a model assessment with quote-membership validation, not an
  independent verification of every factual claim. Failure, cancellation, step
  limit, unsupported tools, cross-tenant access and missing approval are tested.

## Research context optimization — 19 November 2026
- Skip preamble before the first nonempty H1 on initial page reads; explicit offsets remain unchanged.
- Decode Bing result redirects, deduplicate and rank links; send at most eight compact links.
- Keep latest observation after a missing tool call; report model and tool elapsed seconds in task events.
- Nine focused research tests and strict mypy passed. No GPU speedup measured yet.

